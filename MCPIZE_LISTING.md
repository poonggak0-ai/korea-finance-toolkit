# MCPize listing pack — `korea-finance-toolkit`

Copy-paste material for the MCPize developer dashboard (Marketplace listing, pricing, publish
checklist). Nothing in this file has been submitted: MCPize sign-up, PayPal connection and
`mcpize deploy` are the account owner's steps (see “Publish checklist” at the bottom).

- Server slug (suggested): `korea-finance-toolkit`
- Endpoint after deploy: `https://korea-finance-toolkit.mcpize.run/mcp`
- Suggested category: **Finance** (secondary: Data & Analytics / Business)
- Suggested tags: `korea`, `korean`, `bank`, `bank-code`, `account-validation`, `swift`, `bic`,
  `krx`, `trading-calendar`, `holidays`, `settlement`, `derivatives`

---

## 1. Title & short summary (English)

**Title**
`Korea Finance Toolkit — Korean Bank Codes, Account Validation & KRX Trading Calendar`

**Short summary (105 chars, ≤130)**
`Korean bank codes, account-number validation, SWIFT lookup, and KRX trading calendar with T+2 settlement.`

**Short summary (alternative, 91 chars)**
`Validate Korean bank accounts, resolve KRX holidays, T+2 settlement and derivatives expiry.`

---

## 2. Full description (English — paste into the listing)

### Korea Finance Toolkit — Korean payments reference and KRX market calendar for AI agents

Agents get Korean payments and Korean market-calendar questions wrong for concrete reasons:
Korean bank account numbers follow a different structure at each bank (7–14 digits, account-type
“subject” codes in different positions), bank payment codes and SWIFT/BIC codes are easy to mix
up, and KRX market holidays are **not** the same as Korean public holidays (Labor Day on May 1,
the year-end closure on Dec 31, temporary election holidays and substitute holidays all close the
market). This server gives your agent verified, deterministic answers — offline, with no API keys
and no network calls.

**Built for**

- Global commerce, PG and fintech teams that accept or pay out to Korean bank accounts and need
  to catch typos before a transfer fails.
- Operations and finance agents that reconcile Korean invoices, parse payment notes or verify a
  counterparty's bank details.
- Trading, IR and reporting agents that work with the Korean market calendar: KRX holidays,
  trading-day counts, T+2 settlement dates and derivatives expiry days.

### What you get (14 tools)

**Korean banks & payment validation**

| Tool | What it answers |
| --- | --- |
| `list_korean_banks` | List 47 Korean financial institutions with 3-digit payment codes, Korean/English names, aliases, legacy codes, SWIFT/BIC and type. |
| `resolve_korean_bank` | Resolve a bank from a code, legacy code, Korean/English name, alias or SWIFT/BIC (ranked candidates if partial). |
| `get_korean_bank_account_formats` | The published account-number structures of a bank: lengths, hyphen groups, subject-code positions and product meaning. |
| `validate_korean_account` | Validate an account number’s FORMAT for a bank and interpret the product type (보통예금, 저축예금, 가상계좌, 적금, ISA …), returning the normalised number. |
| `identify_korean_bank` | Rank the likely issuing bank(s) from an account number alone. |
| `lookup_korean_swift` | Validate an 8/11-character SWIFT/BIC and resolve it to a Korean institution. |

**KRX trading calendar, settlement & derivatives expiry (2024–2027)**

| Tool | What it answers |
| --- | --- |
| `check_krx_trading_day` | Is a date a KRX trading day? If closed, why (weekend, public holiday, substitute holiday, temporary/election holiday, Labor Day, year-end closure)? Plus previous/next trading day and session hours. |
| `get_krx_holidays` | Every KRX weekday market closure in a year, with English and Korean names and kind. |
| `get_krx_trading_calendar` | 12-month trading-day summary or a day-by-day month calendar. |
| `count_krx_trading_days` | Number of KRX trading days between two dates (inclusive). |
| `add_krx_trading_days` | Add or subtract N trading days (skips weekends and KRX holidays). |
| `get_krx_settlement_date` | Korean stock settlement date: trade day + 2 trading days (T+2), skipping weekends and market holidays. |
| `get_krx_derivatives_expiry` | Final trading days (만기일) for KOSPI 200 / KOSDAQ 150 index futures & options (monthly, 2nd Thursday, shifted earlier on holidays), bond futures (quarterly), currency futures and gold futures. |

Plus `get_korea_finance_toolkit_info` (coverage, snapshot dates, sources, limitations) and
read-only MCP resources: `krx://holidays/{year}`, `krx://calendar/{year}/{month}`,
`krx://day/{date}`, `korea-bank://institutions`.

### Try asking

- “Which Korean bank has code 004 and what is its SWIFT code?”
- “Validate this Korean account number for Shinhan Bank: 110-123-456789. What type of account is it?”
- “Which Korean bank issued account 3333-01-1234567?”
- “Is 2026-12-25 a trading day on the Korean stock market? When is the next trading day?”
- “List all KRX market holidays in 2027 with their names.”
- “How many Korean trading days are there between 2026-12-24 and 2027-01-10?”
- “I sold Korean stocks on 2026-12-24. What is the settlement date?”
- “When do KOSPI 200 options expire in May 2027?”

### Why it is reliable

- Static, cross-checked reference data (snapshot **2026-12-19**): bank codes from NICEPAY, Hecto
  Financial, Toss Payments and the KFTC CMS participant code table; account structures from KFTC
  CMS tables; SWIFT/BIC from BizWiki, PDinfo and Woori Bank lists; KRX closures from KRX rules and
  notices plus the 2027 calendar (우주항공청 공고 제2026-0078호).
- Deterministic: same input → same JSON output, typically under 5 ms. No network calls, no API
  keys, no personal data stored or requested.
- Every response says `data_as_of`, so the agent knows which snapshot it used.

### Honest limitations

- Account validation is **format-level only**. It checks the number against published Korean
  account structures; it does not verify that the account exists, is open, belongs to a holder,
  or passes bank check digits. Real-name / 1-won verification needs a licensed provider.
- Bank identification from an account number is a ranked heuristic — confirm with the holder or bank.
- SWIFT/BIC lookup validates format and matches the embedded Korean bank table; it does not query
  the live SWIFT registry.
- KRX calendar is a static snapshot for 2024–2027. KRX can add closures during the year (temporary
  holidays, emergency closures); check KRX notices for late changes. Weekly options (결제주 옵션)
  and volatility-index futures expiry are not covered.
- Reference data only — not legal, tax, investment or financial advice.

### Korean description (국문 — 대시보드에 국문란/보조 설명이 있을 때 사용)

**한국 금융·증시 실무 툴킷 (Korea Finance Toolkit)** — AI 에이전트가 한국 은행 코드, 계좌번호
형식, SWIFT/BIC, 그리고 한국거래소(KRX) 거래일·휴장일·결제일·파생상품 만기일을 정확하게
답하게 해 주는 MCP 서버입니다.

- **은행·계좌**: 47개 금융기관 코드·국·영문 명칭·별칭·구코드·SWIFT/BIC, 은행별 계좌번호 체계
  (자릿수·하이픈·과목코드), 계좌번호 형식 검증 및 상품 유형 해석, 계좌번호만으로 발급 은행 추정,
  SWIFT/BIC 조회.
- **KRX 캘린더**: 2024~2027년 KRX 평일 휴장일(공휴일·대체공휴일·임시공휴일/선거일·근로자의 날·
  연말 휴장일), 거래일 여부 확인, 영업일 계산, 월별 거래일 캘린더, 주식 T+2 결제일, 지수·국채·
  통화·금 선물옵션 만기일.
- 외부 API 키·네트워크 호출 없이 내장 정적 데이터(기준일 2026-12-19)로 동작하며, 모든 응답에
  `data_as_of`를 포함합니다.
- 계좌 검증은 **형식 검증**입니다(계좌 실존·예금주 일치·체크디짓 확인 아님). KRX 휴장일은 스냅샷
  기준이므로 연중 추가 휴장(임시공휴일 등)은 KRX 공지를 확인해야 합니다. 법률·세무·투자 자문이
  아닙니다.

---

## 3. Pricing tiers (proposal — set in MCPize Dashboard → Payments)

MCPize lets the author define plans (name, price, included usage, overage rate, features). Minimum
paid price is **$5/month**; authors keep **80%** (MCPize 20% covers Stripe fees, tax, hosting).

| Plan | Price | Included | Overage / notes |
| --- | --- | --- | --- |
| **Free** | $0 | 50 tool calls / month | Evaluation tier. Full tool set (no artificial locking), rate-limited. |
| **Pro** | $9 / month | 2,500 tool calls / month | Overage $0.01 / call (or hard cap — set in dashboard). Best for individual analysts, small SaaS. |
| **Team** | $29 / month | 15,000 tool calls / month | Overage $0.008 / call; priority support; for fintech/commerce teams and multi-seat workflows. |

Optional pay-per-call (x402, USDC on Base): set `$0.01` per tool call for agents that do not want
a subscription. This needs a Base wallet address in the Payments tab and a `pricing:` block in
`mcpize.yaml` — **do not add it until the wallet is decided**:

```yaml
# Example only — add after a Base wallet address is set in Dashboard → Payments
pricing:
  protocol: x402
  network: base            # base-sepolia while testing
  recipient: "0xYOUR_BASE_WALLET_ADDRESS"
  asset: usdc
  tools:
    - name: validate_korean_account
      price: "0.01"
      description: Validate a Korean bank account number's format
    - name: check_krx_trading_day
      price: "0.01"
      description: Check KRX trading day / holiday status
    - name: get_krx_settlement_date
      price: "0.01"
      description: Korean stock T+2 settlement date
```

Revenue expectations (honest): the MCPize paid market is young (≈1,450 servers, 650+ developers as
of 2026-12-19). A reasonable early target for this server is 0–5 subscribers in the first 1–3
months; 10 Pro subscribers = $90 gross → **$72** to the author per month. The server is built as
one of a portfolio of Korean-specific MCP servers.

### Payout notes (Korea)

- MCPize pays via **Stripe Connect** for US, Canada, UK, Switzerland, Norway and EU bank accounts.
- Other countries — **including Korea** — are paid through **PayPal**, as long as the PayPal
  account can receive payments (MCPize FAQ). A Payoneer route is not documented.
- Balance is paid out when it reaches **$50**. MCPize handles invoicing/tax compliance via Stripe.
- Action for the owner: create/verify a PayPal account that can receive business payments and
  connect it in Dashboard → Payouts. (Not done in this task.)

---

## 4. Publish checklist (owner steps — not performed here)

1. `npm install -g mcpize` (or `npx mcpize`) and `mcpize login` — Google sign-in as the developer.
2. From `work/mcpize/mcp-01/`: `mcpize deploy` (uses `mcpize.yaml`: Python runtime,
   `uv sync --frozen --no-dev`, `.venv/bin/python -m korea_finance_toolkit.server`, Streamable
   HTTP on `$PORT`, `/health`). Typical deploy ≈ 2–3 minutes → `https://korea-finance-toolkit.mcpize.run`.
3. Check `https://korea-finance-toolkit.mcpize.run/health` and call one tool from the dashboard
   or an MCP client (`tools/list` → 14 tools; `tools/call check_krx_trading_day {"date":"2026-12-25"}`
   → `is_trading_day:false`).
4. Dashboard → server settings: paste the **Title**, **Short summary** and **Description** above,
   pick category Finance, add tags, upload a logo (suggested: ledger/calendar icon, dark navy +
   gold).
5. Dashboard → **Payments**: create the Free / Pro / Team plans above. Prices live in the dashboard,
   not in `mcpize.yaml` (subscriptions). Add x402 only if a wallet is configured.
6. Set visibility to **Public** so the server is listed on the marketplace.
7. Dashboard → **Payouts**: connect PayPal (Korea) and complete the tax/payout details. Payout
   threshold $50.
8. After publishing, connect the server in one real client (Claude Desktop or Cursor) using the
   MCPize gateway snippet and verify a tool call end-to-end.

### Data freshness (maintenance reminder)

- KRX publishes the next-year market calendar each December — add 2028 holidays to
  `krx_data.py` before year-end and bump `KRX_DATA_AS_OF`, then `mcpize deploy`.
- Re-check bank codes/SWIFT and account rules every few months; bump `DATA_AS_OF` in `data_banks.py`.
- Run `.venv/bin/python -m pytest` (196 tests) and `.venv/bin/ruff check src tests` before deploying.
