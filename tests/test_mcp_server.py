"""MCP protocol tests: in-memory FastMCP client for every tool + a real Streamable HTTP run."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time

import httpx
import pytest
from fastmcp import Client

from korea_finance_toolkit.server import mcp
from korea_finance_toolkit.tools import TOOLS

SAMPLE_ARGS = {
    "get_korea_finance_toolkit_info": {},
    "list_korean_banks": {"bank_type": "commercial"},
    "resolve_korean_bank": {"query": "국민은행"},
    "get_korean_bank_account_formats": {"bank": "카카오뱅크"},
    "validate_korean_account": {"bank": "신한", "account": "110-123-456789"},
    "identify_korean_bank": {"account": "3333-01-1234567"},
    "lookup_korean_swift": {"bic": "CZNBKRSE"},
    "check_krx_trading_day": {"date": "2026-12-25"},
    "get_krx_holidays": {"year": 2026},
    "get_krx_trading_calendar": {"year": 2026, "month": 12},
    "count_krx_trading_days": {"start_date": "2026-12-24", "end_date": "2026-12-28"},
    "add_krx_trading_days": {"date": "2026-12-24", "trading_days": 2},
    "get_krx_settlement_date": {"trade_date": "2026-12-24"},
    "get_krx_derivatives_expiry": {"year": 2026, "month": 12},
}


@pytest.mark.asyncio
async def test_tools_list_exposes_all_tools_with_schemas():
    async with Client(mcp) as client:
        tools = await client.list_tools()
    names = [t.name for t in tools]
    assert sorted(names) == sorted(fn.__name__ for fn in TOOLS)
    assert len(names) == 14
    for t in tools:
        assert t.description and len(t.description) > 40, t.name
        assert t.inputSchema["type"] == "object"
        if t.name in ("list_korean_banks", "check_krx_trading_day"):
            # optional params keep defaults null-able
            assert t.inputSchema.get("required", []) == []
        props = t.inputSchema.get("properties", {})
        # every property has a description for the LLM
        for pname, p in props.items():
            assert p.get("description"), f"{t.name}.{pname} missing description"


@pytest.mark.asyncio
@pytest.mark.parametrize("tool_name", list(SAMPLE_ARGS))
async def test_every_tool_call_over_mcp_returns_ok(tool_name):
    async with Client(mcp) as client:
        result = await client.call_tool(tool_name, SAMPLE_ARGS[tool_name])
    assert not result.is_error, result
    payload = json.loads(result.content[0].text)
    assert payload["ok"] is True, payload
    assert "data_as_of" in payload or tool_name == "get_korea_finance_toolkit_info"


@pytest.mark.asyncio
async def test_invalid_tool_arguments_return_structured_error_not_protocol_error():
    async with Client(mcp) as client:
        result = await client.call_tool("validate_korean_account", {"bank": "신한", "account": "110-abc"})
        assert not result.is_error
        payload = json.loads(result.content[0].text)
        assert payload["ok"] is False
        assert payload["error"]["code"] == "invalid_characters"

        result2 = await client.call_tool("get_krx_holidays", {"year": 2031})
        payload2 = json.loads(result2.content[0].text)
        assert payload2["ok"] is False
        assert payload2["error"]["code"] == "year_out_of_range"


@pytest.mark.asyncio
async def test_resources_are_exposed_and_readable():
    async with Client(mcp) as client:
        static = await client.list_resources()
        assert any(str(r.uri) == "korea-bank://institutions" for r in static)
        templates = await client.list_resource_templates()
        tmpl = {t.uriTemplate for t in templates}
        assert "krx://holidays/{year}" in tmpl
        assert "krx://calendar/{year}/{month}" in tmpl
        assert "krx://day/{date}" in tmpl

        content = await client.read_resource("krx://holidays/2026")
        payload = json.loads(content[0].text)
        assert payload["ok"] is True
        assert payload["weekday_closure_count"] == 17

        content = await client.read_resource("korea-bank://institutions")
        banks = json.loads(content[0].text)
        assert banks["ok"] is True and banks["count"] >= 40


# ---------------------------------------------------------------------------
# End-to-end Streamable HTTP test (the transport MCPize deploys)
# ---------------------------------------------------------------------------


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _rpc_json(resp: httpx.Response) -> dict:
    ct = resp.headers.get("content-type", "")
    if "text/event-stream" in ct:
        for line in resp.text.splitlines():
            if line.startswith("data:"):
                data = line[5:].strip()
                if data:
                    return json.loads(data)
        raise AssertionError(f"No data event in SSE body: {resp.text!r}")
    return resp.json()


@pytest.fixture(scope="module")
def running_server():
    port = _free_port()
    env = dict(os.environ, PORT=str(port), ENV="production", LOG_LEVEL="WARNING")
    proc = subprocess.Popen(
        [sys.executable, "-m", "korea_finance_toolkit.server"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 30
    last_err = None
    while time.time() < deadline:
        if proc.poll() is not None:
            out = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"server exited early ({proc.returncode}): {out[-2000:]}")
        try:
            r = httpx.get(f"{base}/health", timeout=1.0)
            if r.status_code == 200:
                break
        except Exception as e:  # noqa: BLE001
            last_err = e
        time.sleep(0.25)
    else:
        proc.terminate()
        raise RuntimeError(f"server did not become healthy: {last_err}")
    try:
        yield base
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_http_health_and_index(running_server):
    base = running_server
    h = httpx.get(f"{base}/health", timeout=5).json()
    assert h["status"] == "healthy"
    assert h["service"] == "korea-finance-toolkit"
    assert h["data_as_of"]["krx_calendar"] == "2026-12-19"
    idx = httpx.get(f"{base}/", timeout=5).json()
    assert idx["mcp_endpoint"] == "/mcp"
    assert len(idx["tools"]) == 14


def test_http_streamable_mcp_initialize_list_call(running_server):
    base = running_server
    url = f"{base}/mcp"
    headers = {
        "content-type": "application/json",
        "accept": "application/json, text/event-stream",
    }
    with httpx.Client(timeout=15) as client:
        init = client.post(
            url,
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest-mcp-client", "version": "1.0"},
                },
            },
        )
        assert init.status_code == 200, init.text
        session_id = init.headers.get("mcp-session-id")
        assert session_id, "initialize must return Mcp-Session-Id"
        init_msg = _rpc_json(init)
        assert init_msg["jsonrpc"] == "2.0"
        result = init_msg["result"]
        protocol_version = result["protocolVersion"]
        assert result["serverInfo"]["name"] == "korea-finance-toolkit"
        assert "tools" in result["capabilities"]

        session_headers = dict(headers)
        session_headers["mcp-session-id"] = session_id
        session_headers["mcp-protocol-version"] = protocol_version

        note = client.post(
            url, headers=session_headers, json={"jsonrpc": "2.0", "method": "notifications/initialized"}
        )
        assert note.status_code in (200, 202, 204), note.text

        listed = client.post(url, headers=session_headers, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert listed.status_code == 200, listed.text
        tools = _rpc_json(listed)["result"]["tools"]
        names = {t["name"] for t in tools}
        assert len(tools) == 14
        assert {"validate_korean_account", "check_krx_trading_day", "get_krx_derivatives_expiry"} <= names
        for t in tools:
            assert t.get("description") and t.get("inputSchema", {}).get("type") == "object"

        call = client.post(
            url,
            headers=session_headers,
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "check_krx_trading_day", "arguments": {"date": "2026-12-25"}},
            },
        )
        assert call.status_code == 200, call.text
        call_msg = _rpc_json(call)
        assert "result" in call_msg, call_msg
        content = call_msg["result"]["content"]
        payload = json.loads(content[0]["text"])
        assert payload["ok"] is True
        assert payload["is_trading_day"] is False
        assert payload["holiday"]["name_ko"] == "성탄절"
        assert call_msg["result"].get("isError") is False

        call2 = client.post(
            url,
            headers=session_headers,
            json={
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "get_krx_settlement_date", "arguments": {"trade_date": "2026-12-24"}},
            },
        )
        payload2 = json.loads(_rpc_json(call2)["result"]["content"][0]["text"])
        assert payload2["ok"] is True
        assert payload2["settlement_date"] == "2026-12-29"

        resources = client.post(url, headers=session_headers, json={"jsonrpc": "2.0", "id": 5, "method": "resources/list"})
        res_names = {r["uri"] for r in _rpc_json(resources)["result"]["resources"]}
        assert "korea-bank://institutions" in res_names
