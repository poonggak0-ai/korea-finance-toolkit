"""MCP tool functions for the Korea Finance Toolkit.

Each public function is a pure, deterministic Python function that is also
registered as an MCP tool in `server.py`. Functions never raise: every failure
is returned as `{"ok": false, "error": {...}, "hint": "..."}` so MCP clients
always get structured JSON.
"""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field

from . import __version__
from . import bank_engine as be
from . import krx_calendar as kc
from .account_rules import rules_for
from .bank_sources import DATA_SOURCES
from .data_banks import BANK_TYPES, BANKS, BANKS_BY_CODE, DATA_AS_OF
from .krx_data import KRX_DATA_AS_OF, KRX_HOLIDAYS, KRX_SUPPORTED_YEARS

_HINTS = {
    "unknown_bank": (
        "Use a 3-digit bank code (e.g. 004), a Korean/English name (KB, 국민은행, Shinhan) "
        "or a SWIFT/BIC (CZNBKRSE). Call list_korean_banks to see every supported code."
    ),
    "ambiguous_bank": "Use a 3-digit bank code or a fuller institution name.",
    "invalid_bank_type": "Call list_korean_banks without a filter (or check bank_types in the error details).",
    "invalid_characters": "Account numbers may contain digits, hyphens and spaces only.",
    "empty_account": "Pass the account number, e.g. '110-123-456789'.",
    "empty_bank": "Pass a bank code (004), name (KB) or SWIFT/BIC (CZNBKRSE).",
    "empty_bic": "Pass an 8- or 11-character SWIFT/BIC code, e.g. CZNBKRSE or CZNBKRSEXXX.",
    "invalid_bic_format": "SWIFT/BIC must be 8 or 11 characters: 4 letters bank + 2 letters country (KR) + 2 alphanumerics location + optional 3 branch.",
    "invalid_date": "Use YYYY-MM-DD, e.g. 2026-12-24. Other accepted forms: 20261224, 2026.12.24.",
    "missing_date": "Pass a date in YYYY-MM-DD (e.g. 2026-12-24).",
    "missing_month_day": "Pass a full date with month and day in YYYY-MM-DD format (e.g. 2026-12-24).",
    "year_out_of_range": "The KRX calendar snapshot covers 2024-2027 only (data_as_of 2026-12-19).",
    "invalid_year": "Pass a 4-digit year inside the snapshot: 2024, 2025, 2026 or 2027.",
    "invalid_month": "Pass a month from 1 to 12.",
    "invalid_period": "Pass year (2024-2027) and month (1-12) as integers.",
    "not_a_trading_day": "Pass a KRX trading day as trade_date; the error details include the next trading day.",
    "start_after_end": "start_date must be on or before end_date.",
    "invalid_count": "trading_days must be an integer between -1500 and 1500.",
    "count_too_large": "Request at most 1500 trading days in one call.",
    "range_exceeded": "The result would fall outside the 2024-2027 KRX calendar snapshot; pick a date closer to the supported range.",
    "invalid_settlement_days": "settlement_days must be an integer from 0 to 10 (default 2 for T+2).",
    "range_too_long": "Query a narrower date range inside 2024-2027.",
    "unknown_rule": "This expiry rule is not supported by the server.",
}


def _error(code: str, message: str, details: Any = None, hint: str | None = None) -> dict:
    err: dict[str, Any] = {"ok": False, "error": {"code": code, "message": message}}
    if details is not None:
        err["error"]["details"] = details
    h = hint or _HINTS.get(code)
    if h:
        err["hint"] = h
    return err


def _run(fn, *args: Any, **kwargs: Any) -> dict:
    try:
        res = fn(*args, **kwargs)
    except be.EngineError as e:
        return _error(e.code, e.message, e.details)
    except kc.KrxError as e:
        return _error(e.code, e.message, e.details)
    except Exception as e:  # noqa: BLE001  # pragma: no cover - defensive: tools must never raise
        return _error("internal_error", f"{type(e).__name__}: {e}")
    if isinstance(res, dict):
        return {"ok": True, **res}
    return {"ok": True, "result": res}


# ============================================================================
# Korean banks, account numbers, SWIFT/BIC
# ============================================================================


def list_korean_banks(
    bank_type: Annotated[
        str | None,
        Field(
            description=(
                "Optional institution type filter: central, policy, commercial, regional, internet, coop, "
                "savings, foreign, special, government, clearing. Omit to list every active institution."
            )
        ),
    ] = None,
    query: Annotated[
        str | None,
        Field(
            description=(
                "Optional free-text filter matched against code, Korean/English name, short name, aliases, "
                "legacy codes and SWIFT/BIC (e.g. '국민', 'KB', '신한', 'securities')."
            )
        ),
    ] = None,
    include_inactive: Annotated[
        bool,
        Field(description="Include merged or retired institutions kept for legacy lookups (default false)."),
    ] = False,
) -> dict:
    """List Korean financial institutions with bank codes, names, SWIFT/BIC and status.

    Use this when you need a Korean bank's 3-digit payment code (e.g. KB Kookmin Bank = 004),
    its English/Korean name, legacy codes, or its head-office SWIFT/BIC code. Static embedded
    reference data (47 institutions, snapshot 2026-12-19); no network call, no API key.

    Args:
        bank_type: Optional institution type filter (central, policy, commercial, regional, internet,
            coop, savings, foreign, special, government, clearing).
        query: Optional free-text filter over code, names, aliases, legacy codes and SWIFT/BIC.
        include_inactive: Include merged/retired institutions (default false).

    Returns:
        ok, count, banks (list of code, name_en, name_ko, short_name, swift_bic, type, legacy_codes,
        active), bank_types, data_as_of, disclaimer.
    """
    try:
        banks = be.list_banks(bank_type=bank_type, q=query, include_inactive=include_inactive)
    except be.EngineError as e:
        return _error(e.code, e.message, e.details)
    except Exception as e:  # noqa: BLE001  # pragma: no cover
        return _error("internal_error", f"{type(e).__name__}: {e}")
    return {
        "ok": True,
        "count": len(banks),
        "banks": banks,
        "bank_types": BANK_TYPES,
        "data_as_of": DATA_AS_OF,
        "note": "Static reference snapshot; payment providers occasionally add or retire codes. Codes 012 (NH local) and 030 (Suhyup) share structures with 011 and 007.",
    }


def resolve_korean_bank(
    query: Annotated[
        str,
        Field(
            description=(
                "Bank identifier: 3-digit code ('004'), legacy code, Korean name ('국민은행'), English name "
                "('KB Kookmin Bank'), alias ('KB', '신한'), or SWIFT/BIC ('CZNBKRSE' / 'CZNBKRSEXXX')."
            )
        ),
    ],
) -> dict:
    """Resolve a Korean bank from a code, name (Korean/English), alias or SWIFT/BIC.

    Use this before validating an account number or looking up a bank's SWIFT code when you
    have a name or code rather than the canonical 3-digit code. Returns a unique resolution
    when possible, or ranked candidates for partial names such as '은행'.

    Args:
        query: Bank code, legacy code, Korean/English name, alias, or SWIFT/BIC.

    Returns:
        ok, query, resolved (bool), unique (bool), match_type, bank (canonical record) or null,
        candidates (ranked), data_as_of.
    """
    return _run(lambda: {**be.resolve_response(query), "data_as_of": DATA_AS_OF})


def get_korean_bank_account_formats(
    bank: Annotated[
        str,
        Field(description="Bank code ('004'), name ('KB', '국민은행'), alias, or SWIFT/BIC ('CZNBKRSE')."),
    ],
) -> dict:
    """Get the published account-number structures (lengths, hyphen groups, subject codes) of a Korean bank.

    Use this to explain what a Korean bank's account numbers look like, which lengths are
    expected, where the account-type (subject) code sits and what product each code means.
    Covers 24 institution codes with bank-specific rules (26 bank codes with shared NH/Suhyup
    structures); other institutions only have the general KFTC 7-14 digit range.

    Args:
        bank: Bank code, name (Korean/English), alias or SWIFT/BIC.

    Returns:
        ok, bank, bank_specific_rules (bool), count, formats (id, label, label_ko, status,
        pattern, lengths, hyphen_groups, confidence, note), disclaimer, data_as_of.
    """
    return _run(be.bank_formats, bank)


def validate_korean_account(
    bank: Annotated[
        str,
        Field(description="Bank code ('004'), name ('KB', '국민은행'), alias or SWIFT/BIC ('CZNBKRSE')."),
    ],
    account: Annotated[
        str,
        Field(description="Korean bank account number; digits with optional hyphens or spaces, e.g. '110-123-456789'."),
    ],
) -> dict:
    """Validate the FORMAT of a Korean bank account number against a bank's published structure.

    Checks digit length, hyphen normalisation and the account-type (subject) code, and returns
    the normalised number plus the interpreted product (checking, savings, virtual account, ISA,
    installment, etc.). Format validation only: it does NOT confirm the account exists, is open,
    belongs to a holder, or passes bank check digits. Works offline on embedded reference data.

    Args:
        bank: Bank code, name (Korean/English), alias or SWIFT/BIC.
        account: Account number with optional hyphens/spaces.

    Returns:
        ok, valid_format (bool), confidence, matched_format, subject_code, product (en/ko),
        normalized, checks, warnings/reasons, supported_formats (on failure), disclaimer, data_as_of.
    """
    return _run(be.validate_account, bank, account)


def identify_korean_bank(
    account: Annotated[
        str,
        Field(description="Korean account number (digits with optional hyphens/spaces) whose issuing bank may be unknown."),
    ],
) -> dict:
    """Guess which Korean bank issued an account number, ranked by published account structures.

    Use this when only the account number is known and the bank must be inferred (e.g. parsing an
    invoice or payment note). Matching is heuristic: legacy formats and coincidental subject codes
    can produce several candidates. Returns `confident=true` with `best_guess` only when one bank
    clearly leads; otherwise review the ranked `candidates`.

    Args:
        account: Account number with optional hyphens/spaces.

    Returns:
        ok, confident (bool), best_guess (bank or null), candidates (bank, confidence, level,
        matched_format, subject_code, product, normalized_if_this_bank), message, disclaimer, data_as_of.
    """
    return _run(be.identify_account, account)


def lookup_korean_swift(
    bic: Annotated[
        str,
        Field(description="SWIFT/BIC code, 8 or 11 characters, e.g. 'CZNBKRSE' or 'CZNBKRSEXXX'."),
    ],
) -> dict:
    """Validate a SWIFT/BIC code and resolve it to a Korean financial institution.

    Checks the ISO 9362 BIC format (4-letter institution, 2-letter country, 2-character location,
    optional 3-character branch), reports whether the country is KR, and matches the 8-character
    head-office BIC against the embedded Korean bank table. Does not check that the code is
    currently active in the SWIFT registry.

    Args:
        bic: 8- or 11-character SWIFT/BIC code.

    Returns:
        ok, bic, valid_format, length, country_code, is_korea, known_institution, match_type
        (head_office, head_office_with_branch_code, unknown_institution, non_korean), bank or null,
        data_as_of, note.
    """
    return _run(be.swift_lookup, bic)


# ============================================================================
# KRX trading calendar, settlement and derivatives expiry
# ============================================================================


def check_krx_trading_day(
    date: Annotated[
        str | None,
        Field(description="Date in YYYY-MM-DD (also YYYYMMDD, YYYY.MM.DD, YYYY/MM/DD). Omit for today (Asia/Seoul)."),
    ] = None,
) -> dict:
    """Check whether a date is a KRX trading day (KOSPI/KOSDAQ open) and why it is closed if not.

    Use this for Korean stock-market day questions: holidays, 대체공휴일, 임시공휴일, Labor Day
    (May 1), the year-end closure (Dec 31) and weekends. Returns the previous and next trading
    day, the KRX regular session hours (09:00-15:30 KST) and any known late-opening note (first
    trading day of a year, CSAT/수능 day). Covers years 2024-2027 (data_as_of 2026-12-19).

    Args:
        date: Date to check in YYYY-MM-DD (or YYYYMMDD / YYYY.MM.DD / YYYY/MM/DD). Defaults to today (Asia/Seoul).

    Returns:
        ok, date, weekday, weekday_ko, is_trading_day (bool), day_type (trading_day|weekend|krx_holiday),
        reason_en, reason_ko, holiday (name_en, name_ko, kind, note) or null, previous_trading_day,
        next_trading_day, regular_session, special_session, data_as_of, supported_years, note.
    """
    return _run(lambda: kc.check_trading_day(date))


def get_krx_holidays(
    year: Annotated[int, Field(description="4-digit year inside the snapshot: 2024, 2025, 2026 or 2027.")],
) -> dict:
    """List all KRX (Korea Exchange) weekday market closures in a year, with reasons.

    Each entry is a weekday on which KOSPI/KOSDAQ are closed: Korean public holidays, substitute
    holidays (대체공휴일), temporary/election holidays (임시공휴일, 선거일), Labor Day (May 1) and
    the year-end closure (연말 휴장일, Dec 31 or the preceding trading day). Weekends are always
    closed and are not listed. Snapshot years: 2024-2027; KRX may add closure days during the year.

    Args:
        year: 4-digit year (2024-2027).

    Returns:
        ok, year, weekday_closure_count, holidays (date, name_en, name_ko, kind, kind_label, note),
        counts_by_kind, data_as_of, note.
    """
    return _run(kc.get_holidays, year)


def get_krx_trading_calendar(
    year: Annotated[int, Field(description="4-digit year inside the snapshot: 2024, 2025, 2026 or 2027.")],
    month: Annotated[
        int | None,
        Field(description="Optional month 1-12 for a day-by-day calendar; omit for a 12-month summary with trading-day counts."),
    ] = None,
) -> dict:
    """Get the KRX trading calendar: a yearly month-by-month trading-day summary or one month day by day.

    Omit `month` for the 12-month summary (trading days per month, holidays, annual total — e.g.
    2026 has 244 trading days). Pass `month` for every date of that month with is_trading_day,
    day_type and the holiday name so an agent can list trading days or plan around closures.
    Covers years 2024-2027 (data_as_of 2026-12-19).

    Args:
        year: 4-digit year (2024-2027).
        month: Optional month 1-12; omit for the annual summary.

    Returns:
        With month: ok, year, month, trading_days, closed_weekdays, days (date, weekday,
        weekday_ko, is_trading_day, day_type, holiday_name_en/ko/kind), data_as_of.
        Without month: ok, year, total_trading_days, weekday_closure_count, months (month,
        trading_days, holidays), data_as_of.
    """
    return _run(kc.get_trading_calendar, year, month)


def count_krx_trading_days(
    start_date: Annotated[str, Field(description="Start date, YYYY-MM-DD (inclusive).")],
    end_date: Annotated[str, Field(description="End date, YYYY-MM-DD (inclusive). Must be on or after start_date.")],
) -> dict:
    """Count KRX trading days between two dates, inclusive of both endpoints (like Excel NETWORKDAYS).

    Weekends and all KRX weekday closures (public holidays, substitute holidays, temporary
    holidays, Labor Day, year-end closure) are excluded. Use this for 'how many trading days
    until X' or 'how many market days in Q1' questions. Both dates must be inside 2024-2027.

    Args:
        start_date: Start date, YYYY-MM-DD (included in the count).
        end_date: End date, YYYY-MM-DD (included in the count).

    Returns:
        ok, start_date, end_date, inclusive (true), trading_days, calendar_days, closed_weekdays,
        weekend_days, data_as_of, note.
    """
    return _run(kc.count_trading_days, start_date, end_date)


def add_krx_trading_days(
    date: Annotated[str, Field(description="Starting date, YYYY-MM-DD. The date itself is not counted.")],
    trading_days: Annotated[
        int,
        Field(description="Number of KRX trading days to add. Positive = forward, negative = backward, 0 = unchanged."),
    ],
) -> dict:
    """Add (or subtract) N KRX trading days to a date, skipping weekends and KRX holidays.

    Answers 'what date is 7 trading days after 2026-12-24?' or '3 trading days before year-end'.
    The start date itself is not counted; if it is a non-trading day, counting starts with the
    next trading day in the chosen direction. Use `get_krx_settlement_date` for T+2 stock
    settlement and `get_krx_derivatives_expiry` for option/futures expiry dates.

    Args:
        date: Starting date (YYYY-MM-DD). Not counted itself.
        trading_days: Number of trading days to add; may be negative.

    Returns:
        ok, start_date, start_is_trading_day, trading_days, result_date, result_weekday,
        result_weekday_ko, data_as_of, note.
    """
    return _run(kc.add_trading_days, date, trading_days)


def get_krx_settlement_date(
    trade_date: Annotated[str, Field(description="KRX trade date (must be a trading day), YYYY-MM-DD.")],
    settlement_days: Annotated[
        int,
        Field(description="T+N trading days after the trade date; KRX equities currently settle T+2 (default 2)."),
    ] = 2,
) -> dict:
    """Compute the Korean stock-market settlement date (T+2 trading days) for a KRX trade date.

    Korean securities (stocks, ETFs, ETNs, ELWs) settle on the 2nd KRX trading day after the
    trade date, skipping weekends and market holidays (so a Friday trade settles on Tuesday,
    or Wednesday after a Monday holiday). Current rule as of 2026-12-19 — T+2 remains in force;
    a T+1 move is only targeted for 2028 at the earliest. Bonds and derivatives settle differently.

    Args:
        trade_date: Trade date in YYYY-MM-DD; must be a KRX trading day.
        settlement_days: Trading days after trade (default 2 = T+2 equity settlement).

    Returns:
        ok, trade_date, settlement_days, settlement_date, settlement_weekday, settlement_weekday_ko,
        calendar_days_elapsed, rule, data_as_of. On a non-trading trade_date: ok=false with the
        next trading day in error.details.
    """
    return _run(kc.get_settlement_date, trade_date, settlement_days)


def get_krx_derivatives_expiry(
    year: Annotated[int, Field(description="4-digit year inside the snapshot: 2024-2027.")],
    month: Annotated[int, Field(description="Delivery month 1-12.")],
) -> dict:
    """Get KRX derivatives final trading days (만기일) for a month: index, bond, currency and gold futures.

    Applies the KRX rule that a nominal expiry day falling on a KRX holiday moves EARLIER to the
    previous trading day:
      - index futures/options (KOSPI 200 etc.): 2nd Thursday every month; quarterly contract in Mar/Jun/Sep/Dec
      - bond futures (3Y/5Y/10Y): 3rd Tuesday in Mar/Jun/Sep/Dec
      - currency futures (USD etc.): 3rd Monday every month
      - gold futures: 3rd Wednesday every month
    Weekly options (결제주 옵션) and volatility index futures are not covered.

    Args:
        year: 4-digit year (2024-2027).
        month: Delivery month 1-12.

    Returns:
        ok, year, month, products (per product: applicable_this_month, nominal_date, expiry_date,
        expiry_weekday, shifted_earlier, rule_en/ko, is_quarterly_contract for index futures),
        data_as_of, note.
    """
    return _run(kc.get_derivatives_expiry, year, month)


# ============================================================================
# Info / provenance
# ============================================================================


def get_korea_finance_toolkit_info() -> dict:
    """Describe this server: coverage, snapshot dates, data sources and limitations.

    Call this first if unsure what data is covered: bank reference (47 Korean institutions,
    24 with account-number structure rules) and the KRX trading calendar (2024-2027). All tools
    are read-only, deterministic, keyless and make no network calls.

    Returns:
        ok, name, version, description, tool_groups, coverage, data_as_of (per dataset),
        sources, limitations.
    """
    return {
        "ok": True,
        "name": "korea-finance-toolkit",
        "version": __version__,
        "description": (
            "Korean bank codes, bank account-number format validation, bank identification, SWIFT/BIC "
            "resolution, KRX trading calendar, settlement dates (T+2) and derivatives expiry."
        ),
        "tool_groups": {
            "korean_bank_reference": [
                "list_korean_banks",
                "resolve_korean_bank",
                "get_korean_bank_account_formats",
                "validate_korean_account",
                "identify_korean_bank",
                "lookup_korean_swift",
            ],
            "krx_market_calendar": [
                "check_krx_trading_day",
                "get_krx_holidays",
                "get_krx_trading_calendar",
                "count_krx_trading_days",
                "add_krx_trading_days",
                "get_krx_settlement_date",
                "get_krx_derivatives_expiry",
            ],
        },
        "coverage": {
            "banks": len(BANKS),
            "banks_with_account_rules": sum(1 for c in BANKS_BY_CODE if rules_for(c)),
            "krx_years": list(KRX_SUPPORTED_YEARS),
            "krx_weekday_closures": {str(y): len(rows) for y, rows in KRX_HOLIDAYS.items()},
        },
        "data_as_of": {"bank_reference": DATA_AS_OF, "krx_calendar": KRX_DATA_AS_OF},
        "sources": DATA_SOURCES,
        "limitations": [
            be.DISCLAIMER_FORMAT,
            be.DISCLAIMER_IDENTIFY,
            "SWIFT/BIC lookup checks format and the embedded Korean bank table; it does not query the live SWIFT registry.",
            "KRX calendar is a static snapshot for 2024-2027. KRX can add closure days during the year (temporary holidays, emergency closures); confirm late changes with KRX notices.",
            "This is reference data, not legal, tax, investment or financial advice.",
        ],
    }


# Registry used by server.py. Keeping the order here makes tools/list deterministic.
TOOLS = [
    get_korea_finance_toolkit_info,
    list_korean_banks,
    resolve_korean_bank,
    get_korean_bank_account_formats,
    validate_korean_account,
    identify_korean_bank,
    lookup_korean_swift,
    check_krx_trading_day,
    get_krx_holidays,
    get_krx_trading_calendar,
    count_krx_trading_days,
    add_krx_trading_days,
    get_krx_settlement_date,
    get_krx_derivatives_expiry,
]
