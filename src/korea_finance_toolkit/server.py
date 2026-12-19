"""MCP server entry point for korea-finance-toolkit (MCPize Python template pattern)."""

from __future__ import annotations

import contextlib
import json
import logging
import signal
import time
from os import getenv

from fastmcp import FastMCP
from fastmcp.server.middleware import Middleware, MiddlewareContext
from rich.console import Console
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import __version__
from .bank_engine import list_banks
from .data_banks import DATA_AS_OF
from .krx_calendar import check_trading_day, get_holidays, get_trading_calendar
from .krx_data import KRX_DATA_AS_OF, KRX_SUPPORTED_YEARS
from .tools import TOOLS

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=getenv("LOG_LEVEL", "INFO"),
)

# ============================================================================
# Dev Logging Middleware (auto-disabled in production)
# ============================================================================

console = Console()
IS_DEV = getenv("ENV", "development") != "production"


def truncate(s: str, max_len: int = 60) -> str:
    """Truncate string with ellipsis."""
    return s if len(s) <= max_len else s[: max_len - 3] + "..."


def format_latency(ms: float) -> str:
    """Color-code latency: green <100ms, yellow 100-500ms, red >500ms."""
    if ms < 100:
        return f"[green]{ms:.0f}ms[/green]"
    if ms < 500:
        return f"[yellow]{ms:.0f}ms[/yellow]"
    return f"[red]{ms:.0f}ms[/red]"


def timestamp() -> str:
    """Get current time as HH:MM:SS."""
    return time.strftime("%H:%M:%S")


class DevLoggingMiddleware(Middleware):
    """Colorized dev logging middleware for MCP requests/responses."""

    async def on_message(self, context: MiddlewareContext, call_next):
        """Log all MCP messages with timing."""
        if not IS_DEV:
            return await call_next(context)

        method = context.method
        message = context.message

        # Skip noisy notifications
        if method == "notifications/initialized":
            return await call_next(context)

        # Log request
        if method == "tools/call" and message:
            tool_name = getattr(message, "name", "unknown")
            tool_args = getattr(message, "arguments", {})
            args_str = truncate(json.dumps(tool_args, default=str)) if tool_args else ""
            console.print(
                f"[dim][{timestamp()}][/dim] [cyan]→[/cyan] tools/call [bold]{tool_name}[/bold]"
                + (f" [dim]{args_str}[/dim]" if args_str else "")
            )
        else:
            params_str = ""
            if message:
                with contextlib.suppress(Exception):
                    params_str = f" [dim]{truncate(json.dumps(message, default=str))}[/dim]"
            console.print(f"[dim][{timestamp()}][/dim] [cyan]→[/cyan] {method}{params_str}")

        # Execute and time
        start = time.time()
        result = await call_next(context)
        latency_ms = (time.time() - start) * 1000

        # Log response
        latency = format_latency(latency_ms)

        if hasattr(result, "isError") and result.isError:
            error_msg = truncate(str(result))
            console.print(
                f"[dim][{timestamp()}][/dim] [red]✖[/red] {method} [red]{error_msg}[/red] ({latency})"
            )
        elif method == "tools/call":
            try:
                content = getattr(result, "content", [])
                if content and hasattr(content[0], "text"):
                    result_text = truncate(content[0].text)
                    console.print(f"[dim][{timestamp()}][/dim] [green]←[/green] {result_text} ({latency})")
                else:
                    console.print(f"[dim][{timestamp()}][/dim] [green]✓[/green] tools/call ({latency})")
            except Exception:  # noqa: BLE001
                console.print(f"[dim][{timestamp()}][/dim] [green]✓[/green] tools/call ({latency})")
        else:
            console.print(f"[dim][{timestamp()}][/dim] [green]✓[/green] {method} ({latency})")

        return result


# ============================================================================
# MCP Server Setup
# ============================================================================

mcp = FastMCP("korea-finance-toolkit")

# Add dev logging middleware
mcp.add_middleware(DevLoggingMiddleware())


@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    """Health endpoint — required for MCPize Cloud."""
    return JSONResponse(
        {
            "status": "healthy",
            "service": "korea-finance-toolkit",
            "version": __version__,
            "data_as_of": {"bank_reference": DATA_AS_OF, "krx_calendar": KRX_DATA_AS_OF},
        }
    )


@mcp.custom_route("/", methods=["GET"])
async def service_index(request: Request) -> JSONResponse:
    """Small JSON index for people who open the server URL in a browser."""
    return JSONResponse(
        {
            "service": "korea-finance-toolkit",
            "version": __version__,
            "mcp_endpoint": "/mcp",
            "health": "/health",
            "tools": [t.__name__ for t in TOOLS],
            "krx_supported_years": list(KRX_SUPPORTED_YEARS),
            "data_as_of": {"bank_reference": DATA_AS_OF, "krx_calendar": KRX_DATA_AS_OF},
        }
    )


# Register tools
for _tool in TOOLS:
    mcp.tool()(_tool)


# ============================================================================
# Resources (read-only JSON snapshots for MCP clients that prefer resources)
# ============================================================================


@mcp.resource("krx://holidays/{year}", mime_type="application/json")
def krx_holidays_resource(year: str) -> str:
    """KRX weekday market closures of a year (2024-2027) as JSON."""
    try:
        return json.dumps(get_holidays(int(year)), ensure_ascii=False)
    except Exception as e:  # noqa: BLE001  # pragma: no cover - defensive
        return json.dumps({"ok": False, "error": {"code": "invalid_year", "message": str(e)}}, ensure_ascii=False)


@mcp.resource("krx://calendar/{year}/{month}", mime_type="application/json")
def krx_calendar_resource(year: str, month: str) -> str:
    """KRX month calendar (day-by-day trading status) as JSON."""
    try:
        return json.dumps(get_trading_calendar(int(year), int(month)), ensure_ascii=False)
    except Exception as e:  # noqa: BLE001  # pragma: no cover - defensive
        return json.dumps({"ok": False, "error": {"code": "invalid_period", "message": str(e)}}, ensure_ascii=False)


@mcp.resource("korea-bank://institutions", mime_type="application/json")
def korean_banks_resource() -> str:
    """Korean financial institutions reference (codes, names, SWIFT/BIC) as JSON."""
    try:
        return json.dumps(
            {
                "ok": True,
                "count": len(list_banks(include_inactive=True)),
                "banks": list_banks(include_inactive=True),
                "data_as_of": DATA_AS_OF,
            },
            ensure_ascii=False,
        )
    except Exception as e:  # noqa: BLE001  # pragma: no cover - defensive
        return json.dumps({"ok": False, "error": {"code": "internal_error", "message": str(e)}}, ensure_ascii=False)


@mcp.resource("krx://day/{date}", mime_type="application/json")
def krx_day_resource(date: str) -> str:
    """Trading-day status of one date (YYYY-MM-DD) as JSON."""
    try:
        return json.dumps(check_trading_day(date), ensure_ascii=False)
    except Exception as e:  # noqa: BLE001  # pragma: no cover - defensive
        return json.dumps({"ok": False, "error": {"code": "invalid_date", "message": str(e)}}, ensure_ascii=False)


def main() -> None:
    """Run the MCP server with graceful shutdown."""
    port = int(getenv("PORT", "8080"))

    console.print()
    console.print("[bold]MCP Server running on[/bold]", f"[cyan]http://localhost:{port}[/cyan]")
    console.print(f"  [dim]Health:[/dim] http://localhost:{port}/health")
    console.print(f"  [dim]MCP:[/dim]    http://localhost:{port}/mcp")

    if IS_DEV:
        console.print()
        console.print("[dim]" + "─" * 50 + "[/dim]")
        console.print()

    def handle_sigterm(*_):
        console.print("[dim]Received SIGTERM, shutting down...[/dim]")
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, handle_sigterm)

    # Run with Streamable HTTP transport — the modern standard
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=port,
    )


if __name__ == "__main__":
    main()
