# Competitive gap check & MCPize platform facts (checked 2026-12-19 KST)

Scope: what already exists on MCPize (the marketplace), what MCPize requires technically and
commercially, and why `korea-finance-toolkit` is the chosen gap. Sources are public pages fetched
2026-12-19.

## 1. Existing Korean-focused servers on MCPize

Found through `mcpize.com/marketplace?q=korea` and web search of `mcpize.com/mcp/*` pages.

| Server (MCPize) | Owner | Price | What it covers | Overlap with this server? |
| --- | --- | --- | --- | --- |
| `korean-biz-toolkit` (7 tools) | SungHo.You | Freemium | Public holidays + 대체공휴일 (2021-08~2035), 영업일 계산, 일금…원정 amount wording, 사업자등록번호/법인등록번호 checksum, 평·근·되 unit conversion, VAT split | **Adjacent only.** Has generic public holidays/business days, but no KRX market-specific closures (근로자의날, 연말휴장일, 선거일/임시공휴일 handling as market closures), no settlement, no derivatives expiry, no banking data. This server avoids those 7 tools. |
| `kr-business-mcp` (4 tools) | Onilab | Free | 사업자등록번호 checksum + KSIC, NTS/DART status lookup, 법정의무인증 catalogue | No overlap (no bank/account, no calendar). |
| `korea-data-mcp` (7 tools) | hyungseok2051 | Freemium | Apple Music Korea charts, K-Startup/기업마당 grants, apartment sale prices, English tourism data | No overlap. |
| `korean-public-data` (6 tools) | Song Tae-Eun | Free (self-hosted, SSE) | 사업자 상태, 부동산 실거래가, 날씨, 대기질, 한국은행 통계 | No overlap. |
| `kr-recall-mcp` (4 tools) | wnsrb003 | Freemium | 식품/화장품 리콜, 해외직구 차단 (MFDS/data.go.kr) | No overlap. |
| `kr-customs-check-mcp` (4 tools) | — | Freemium | $150/$200 de minimis, CIF duty/VAT/liquor tax, 목록통관, KC radio certification, 관세청 weekly FX | No overlap. |
| `kr-apt-fee-mcp` (5 tools) | — | Freemium | Apartment management fees (K-apt), 장기수선충당금 | No overlap. |
| `real-estate-korea` (3 tools) | — | Freemium | 아파트/오피스텔 실거래가 | No overlap. |
| `DART — Korea FSS Disclosure` (3 tools) | kyb8801 | Free | OpenDART disclosures, company profile, financials | No overlap. |
| `Korean Romanize` (1 tool) | — | Free | Revised Romanization | No overlap. |
| `deolil-margin-mcp` (4 tools) | Deolil | Freemium | Marketplace margin/landed-cost calculators (Naver/Coupang/Amazon), receivables | No overlap. |
| Others (NTIS, KOLAS, gulim-fonts, korean-news-hub, Webin `kr_corporate_public_signals`) | — | Free/Freemium | R&D search, lab accreditation, fonts, news, KRX/DART company signals | No bank/account validation; no KRX trading calendar. |

**Absent from the MCPize marketplace (checked 2026-12-19):**

- Any Korean **bank code / bank account-number format validator / bank identifier / SWIFT-BIC**
  resolver. (Comparable servers exist for other countries on MCPize: `JP Business Data` has
  "bank-account checks" for Japan; `SweKit` has Swedish bankgiro/plusgiro/IBAN; `IBAN Validator`;
  `MCP LatAm Business Suite` has CLABE/CBU/PIX. Korean equivalent: none.)
- Any **KRX trading calendar / settlement date / derivatives expiry** server (`marketplace?q=krx`
  → "No servers found").

Outside MCPize, Korean holiday/payroll calculators are crowding (korea-holiday-mcp,
korea-business-day library, kkuldogu, beezbook, oiyo, PAROS, K-Labor) — which is another reason
not to build a generic "Korean holiday/payroll" server. The RapidAPI research
(`work/rapidapi/market-research.md`, 2026-12-19) independently found "korean bank" = empty and
"KRX calendar" = empty on RapidAPI, and that country-specific account validators sell there.

## 2. Chosen server: `korea-finance-toolkit`

Two non-overlapping pillars, both 100% self-contained / public reference data, zero API keys:

1. **Korean bank & payment rails** (reuses the verified engine/data built for RapidAPI API 1호,
   `work/rapidapi/api-01`, data_as_of 2026-12-19): 47 institutions, 26 bank codes with account
   structures, validation, identification, SWIFT/BIC.
2. **KRX market calendar 2024–2027** (new): trading-day check, closures with reasons, 12-month /
   monthly calendar, trading-day count/add, T+2 settlement, derivatives expiry
   (index/bond/currency/gold).

Rejected alternatives: generic Korean public-holiday or payroll calculators (crowded, incl. free
servers), business-number/KYB lookup (covered by `kr-business-mcp` + `korean-biz-toolkit`, needs
public API keys), Korean address/romanization (covered by free servers, needs address data),
customs (covered by `kr-customs-check-mcp`), recalls (covered by `kr-recall-mcp`).

## 3. MCPize platform facts verified 2026-12-19

| Item | Fact | Source |
| --- | --- | --- |
| Runtimes | TypeScript and Python (3.10+); STDIO servers auto-bridged to HTTP | mcpize.com/faq, /hosting |
| Config | `mcpize.yaml` (runtime, entry, build, startCommand, secrets, credentials, configSchema, optional `pricing` for x402) | mcpize.com/case/mcpize-yaml; mcpize-skills repo |
| Python template | `fastmcp>=2.13,<3`, `rich>=14`, `uv sync --frozen --no-dev`, `.venv/bin/python -m <pkg>.server`, Streamable HTTP on `$PORT` (default 8080), `/health` custom route, `configSchema: source: code` | github.com/mcpize/mcpize-skills (python-patterns.md, mcpize-yaml-reference.md) |
| Transport | Streamable HTTP (`startCommand.type: http`) is recommended; gateway handles API keys/OAuth 2.1 | FAQ, mcpize-skills |
| Revenue share | Author keeps **80%**, MCPize 20% (covers Stripe, tax, hosting) | mcpize.com/pricing |
| Subscriptions | Author sets plans in **Dashboard → Payments**; minimum **$5/month** | FAQ, /docs/monetization |
| x402 pay-per-call | USDC on Base per tool call ($0.01–$100/call, up to 6 decimals); configured via `pricing:` in `mcpize.yaml` + wallet in Payments tab | /docs/monetization |
| Payouts | Stripe Connect for US/CA/UK/CH/NO/EU; **other countries incl. Korea via PayPal** if the account can receive payments; paid out when balance reaches **$50** | FAQ |
| Hosting plans | Free $0 (1 vCPU/512MB, 20 compute hrs, 250K req/mo, **1 hosted server**, 1 secret, 7-day logs); Starter $9; Pro $29; Team $79; Scale $179 | mcpize.com/pricing, FAQ |
| Marketplace slots | Free plan: up to 3 servers in marketplace (5 total servers, +3 new/day); above slots needs an A grade & usefulness review | mcpize.com/pricing |
| Buyer side | Free account gets 25,000 gateway requests/month; paid subscription lifts cap | /pricing |
| Scale | 1,450+ servers, 650+ developers (2026-12-19) | mcpize.com |

## 4. Data verification notes (KRX)

- 2026 weekday closures = **17**, trading days = **244**; monthly trading days
  (Jan…Dec) = 21, 17, 21, 22, 18, 21, 22, 20, 20, 20, 21, 21 — cross-checked against
  mobum.org/calendar (2026-12-19) and Toss Securities 2026 holiday notice (2026-05-22).
- 2027 = 16 weekday closures, 245 trading days (261 weekdays − 16); list cross-checked against
  multiple 2027 previews (economybloc 2026-12-16, tickward 2026-12-10, roldstock 2026-12-01) and
  the 2027 월력요항 (우주항공청, 2026-06-29). KRX's final 2027 notice may add dates.
- 2025 = 19 weekday closures (includes 2025-01-27 and 2025-06-03 temporary holidays — KRX notices
  2025-01-16 and 2025-05-20). 2024 = 17 closures (incl. 2024-04-10 election).
- Derivatives expiry rule: nominal day in the payment month; if holiday → **previous** trading day
  (KRX 파생상품시장 세칙). 2026 expiry dates (index: 2nd Thursday; currency: 3rd Monday; gold: 3rd
  Wednesday; bond: 3rd Tuesday of Mar/Jun/Sep/Dec) were cross-checked against mobum.org/calendar's
  2026 table; 2027-05 index expiry shifts 05-13 → 05-12 (Buddha's Birthday).
- Settlement: KRX equities T+2 is current as of 2026-12-19; the T+1 roadmap (한국거래소 등 4개 기관,
  2026-11-02) targets 2028 at the earliest and is not yet in force.
