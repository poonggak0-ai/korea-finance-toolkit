# korea-finance-toolkit

**Korean bank reference + KRX market calendar MCP server.** 14 read-only tools for AI agents
(Claude, Cursor, VS Code, ChatGPT, any MCP client) that answer Korean payments and Korean
market-calendar questions without guessing:

- **Korean banks & accounts** — 47 institutions (3-digit codes, Korean/English names, aliases,
  legacy codes, SWIFT/BIC), published account-number structures for 26 bank codes, account-number
  format validation with product interpretation (보통예금·가상계좌·적금·ISA …), bank identification
  from an account number, and SWIFT/BIC lookup.
- **KRX trading calendar** — KRX weekday market closures for 2024–2027 (public holidays,
  substitute holidays 대체공휴일, temporary/election holidays 임시공휴일·선거일, Labor Day May 1,
  year-end closure Dec 31), trading-day checks, trading-day arithmetic, monthly calendars,
  stock settlement dates (T+2), and derivatives expiry dates (index / bond / currency / gold).

Static embedded reference data · **no external API keys · no network calls · deterministic ·
< 5 ms per call**. Every response carries `data_as_of`.

Built for [MCPize](https://mcpize.com) (hosting + marketplace). Python 3.11+, FastMCP 2.x,
Streamable HTTP transport.

---

## Why this server (and what it does not overlap)

Holiday and "Korean business facts" MCP servers already exist (e.g. `korean-biz-toolkit` covers
public holidays, business-day arithmetic, 사업자등록번호 checksum, VAT split and Korean amount
wording). This server deliberately does **not** repeat those. It fills the two Korean gaps that
are absent from the MCPize marketplace as of 2026-12-19:

| Gap | What this server provides | Status on MCPize (2026-12-19) |
| --- | --- | --- |
| Korean payment-rail reference | Bank codes, per-bank account-number structures, account format validation, bank identification, SWIFT/BIC | No Korean bank/account validator on the marketplace |
| Korean market calendar | KRX trading days, closures (incl. 근로자의날·연말휴장일·임시공휴일), T+2 settlement, derivatives expiry | No KRX calendar on the marketplace |

Korean is one of the most requested "non-English" data locales for agents, while bank account
schemas differ per Korean bank (7–14 digits, subject codes at different positions) and KRX
holidays differ from generic Korean public holidays (Labor Day, year-end closure, temporary
election holidays).

---

## Tools

### Korean bank reference & payment validation

| Tool | What it does | Example question |
| --- | --- | --- |
| `list_korean_banks` | List institutions (code, KO/EN name, SWIFT, type, legacy codes); filter by type or text | "Which Korean bank has code 004?" |
| `resolve_korean_bank` | Resolve a bank from code, legacy code, KO/EN name, alias or SWIFT/BIC (ranked candidates if partial) | "Resolve 국민은행 / KB / CZNBKRSE" |
| `get_korean_bank_account_formats` | Published account-number structures of a bank (lengths, hyphen groups, subject codes) | "What does a KakaoBank account look like?" |
| `validate_korean_account` | Validate account-number FORMAT for a bank; returns product (checking, savings, virtual account…) and normalised number | "Is 110-123-456789 a valid Shinhan account?" |
| `identify_korean_bank` | Rank candidate banks from an account number alone | "Which bank issued 3333-01-1234567?" |
| `lookup_korean_swift` | Validate a SWIFT/BIC and resolve it to a Korean bank | "Is CZNBKRSE a Korean bank SWIFT?" |

### KRX trading calendar, settlement & expiry

| Tool | What it does | Example question |
| --- | --- | --- |
| `check_krx_trading_day` | Is the date a KRX trading day? Why closed? Previous/next trading day, session hours | "Is 2026-12-25 a trading day in Korea?" |
| `get_krx_holidays` | All KRX weekday closures of a year with EN/KO names and kinds | "List 2027 Korean stock-market holidays" |
| `get_krx_trading_calendar` | 12-month summary (trading days per month) or day-by-day month calendar | "How many trading days in 2026? Show May 2026" |
| `count_krx_trading_days` | Count trading days between two dates (inclusive) | "Trading days from 2026-12-24 to 2027-01-10?" |
| `add_krx_trading_days` | Add/subtract N trading days to a date | "7 trading days after 2026-12-24?" |
| `get_krx_settlement_date` | T+2 settlement date for a KRX trade date | "I sold on 2026-12-24 — settlement date?" |
| `get_krx_derivatives_expiry` | Index / bond / currency / gold futures & options expiry (만기일) for a month | "When do KOSPI 200 options expire in May 2027?" |

### Info

| Tool | What it does |
| --- | --- |
| `get_korea_finance_toolkit_info` | Coverage, snapshot dates, sources, limitations |

**Resources** (read-only JSON): `krx://holidays/{year}`, `krx://calendar/{year}/{month}`,
`krx://day/{date}`, `korea-bank://institutions`.
**Health endpoint** for MCPize Cloud: `GET /health` · MCP endpoint: `/mcp`.

---

## Quick start (local)

```bash
cd work/mcpize/mcp-01
uv sync                     # or: pip install -r requirements.txt && pip install -e .
.venv/bin/python -m korea_finance_toolkit.server
# → http://localhost:8080/health  and  http://localhost:8080/mcp
```

MCP client config (Claude Desktop / Cursor / VS Code) for the local stdio-free HTTP server:

```json
{
  "mcpServers": {
    "korea-finance-toolkit": {
      "type": "http",
      "url": "http://localhost:8080/mcp"
    }
  }
}
```

After MCPize deploy, the endpoint is `https://korea-finance-toolkit.mcpize.run/mcp`.

---

## Project layout

```
mcp-01/
├── mcpize.yaml                        # MCPize deployment config (Python, Streamable HTTP)
├── pyproject.toml / uv.lock           # dependencies (fastmcp 2.x, rich)
├── requirements.txt                   # pip fallback
├── README.md                          # this file
├── RESEARCH-COMPETITIVE.md            # gap analysis vs. existing Korean MCP servers + MCPize facts
├── MCPIZE_LISTING.md                  # English/Korean listing copy, pricing tiers, publish checklist
├── src/korea_finance_toolkit/
│   ├── server.py                      # FastMCP setup, middleware, /health, resources, entry point
│   ├── tools.py                       # 14 MCP tool functions (never raise; ok/error JSON)
│   ├── bank_engine.py                 # bank resolution, account validation/identification, SWIFT lookup
│   ├── data_banks.py                  # 47 Korean institutions (codes, names, aliases, SWIFT/BIC, legacy codes)
│   ├── account_rules.py               # per-bank account-number structures (26 bank codes)
│   ├── bank_sources.py                # provenance of bank reference data
│   ├── krx_data.py                    # KRX closures 2024–2027, session hours, expiry rules
│   └── krx_calendar.py                # KRX trading-day / settlement / expiry logic
└── tests/
    ├── test_bank_tools.py             # bank tools + edge cases
    ├── test_krx_tools.py              # KRX calendar / settlement / expiry + edge cases
    └── test_mcp_server.py             # MCP protocol (in-memory client + real HTTP JSON-RPC)
```

## Tests

```bash
.venv/bin/python -m pytest          # unit + MCP in-memory + live HTTP protocol tests
```

The suite covers every tool, error paths (unknown bank, ambiguous name, bad account characters,
non-trading settlement date, out-of-range year, start after end, unknown month) and validates the
KRX 2026 snapshot against known trading-day counts (244 trading days, 17 weekday closures) and
the published 2026 derivatives expiry dates.

## Data & snapshot

| Dataset | Snapshot | Sources |
| --- | --- | --- |
| Korean bank codes, names, SWIFT/BIC | 2026-12-19 | NICEPAY / Hecto Financial / Toss Payments bank-code tables; KFTC CMS participant codes (2026-12-07); BizWiki / PDinfo / Woori Bank SWIFT lists |
| Account-number structures | 2026-12-19 | KFTC CMS "참가기관별 계좌번호체계" tables; Namu Wiki "계좌번호" (CC BY-NC-SA 2.0 KR, structure as of 2024-12-31) as cross-check |
| KRX market closures 2024–2027 | 2026-12-19 | KRX 유가증권시장 업무규정 제5조 · KRX notices (2024 election/Labor Day, 2025 temporary holidays, 2026 local election & Constitution Day, 2026-12-17 year-end announcement) · 2027 월력요항 (우주항공청 공고 제2026-0078호, 2026-06-29) |
| Derivatives expiry rules | 2026-12-19 | KRX 파생상품시장 업무규정·세칙; 2026 dates cross-checked against public KRX calendars |

## Limitations (stated in every relevant tool response)

- Account validation is **format-level only**: it does not verify that an account exists, is open,
  belongs to a holder, or passes bank check digits. Real-name/1-won verification needs a
  licensed provider.
- Bank identification from an account number is heuristic; confirm with the holder or bank.
- SWIFT/BIC lookup checks format and the embedded Korean bank table — not the live SWIFT registry.
- KRX calendar is a static snapshot (2024–2027). KRX can add closure days during the year
  (temporary holidays, emergency closures); confirm late changes with KRX notices.
- Not legal, tax, investment or financial advice.

## Updating the data

1. Bank codes / SWIFT: edit `src/korea_finance_toolkit/data_banks.py` and bump `DATA_AS_OF`.
2. Account structures: edit `src/korea_finance_toolkit/account_rules.py` and run pytest.
3. KRX holidays: edit `_RAW` in `src/korea_finance_toolkit/krx_data.py`, extend
   `KRX_SUPPORTED_YEARS`, bump `KRX_DATA_AS_OF`, run pytest.
4. Redeploy: `mcpize deploy` (requires MCPize login), or push to the connected GitHub repo.

## License / disclaimer

Reference data compiled from public sources; see `bank_sources.py` for URLs. This server is a
reference tool, not legal, tax, investment or financial advice.
