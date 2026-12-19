"""KRX (Korea Exchange) trading-day, holiday, settlement and expiry logic.

Pure functions over the static snapshot in `krx_data.py`. No network calls.
All dates are interpreted as calendar dates in Korea (Asia/Seoul); time-of-day
is never needed for trading-day arithmetic.
"""

from __future__ import annotations

import calendar
import re
from datetime import date, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from .krx_data import (
    DERIVATIVE_RULES,
    HOLIDAY_BY_DATE,
    KRX_DATA_AS_OF,
    KRX_HOLIDAYS,
    KRX_SUPPORTED_YEARS,
    SPECIAL_SESSION_DAYS,
    STANDARD_SESSION,
)

KST = ZoneInfo("Asia/Seoul")
_WEEKDAY_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]
_DATE_FORMATS = ("%Y-%m-%d", "%Y%m%d", "%Y.%m.%d", "%Y/%m/%d")


class KrxError(Exception):
    def __init__(self, code: str, message: str, details: Any = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details


def today_kst() -> date:
    """Current date in Korea (Asia/Seoul)."""
    from datetime import datetime

    return datetime.now(KST).date()


def parse_date(value: Any, field: str = "date") -> date:
    """Parse YYYY-MM-DD / YYYYMMDD / YYYY.MM.DD / YYYY/MM/DD into a date."""
    if isinstance(value, date):
        return value
    if value is None:
        raise KrxError("missing_date", f"'{field}' is required (format YYYY-MM-DD).")
    raw = str(value).strip()
    if not raw:
        raise KrxError("missing_date", f"'{field}' is empty (format YYYY-MM-DD).")
    if re.fullmatch(r"\d{4}", raw):
        raise KrxError(
            "missing_month_day",
            f"'{field}' must include month and day (YYYY-MM-DD); got '{value}'.",
        )
    for fmt in _DATE_FORMATS:
        try:
            from datetime import datetime

            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    raise KrxError(
        "invalid_date",
        f"'{field}' is not a valid date: '{value}'. Use YYYY-MM-DD (e.g. 2026-12-24).",
    )


def _require_supported(d: date, field: str = "date") -> None:
    if d.year not in KRX_SUPPORTED_YEARS:
        lo, hi = min(KRX_SUPPORTED_YEARS), max(KRX_SUPPORTED_YEARS)
        raise KrxError(
            "year_out_of_range",
            f"{field} {d.isoformat()} is outside the calendar snapshot (supported years: {lo}-{hi}).",
            {"date": d.isoformat(), "supported_years": list(KRX_SUPPORTED_YEARS), "data_as_of": KRX_DATA_AS_OF},
        )


def holiday_of(d: date) -> dict | None:
    return HOLIDAY_BY_DATE.get(d.isoformat())


def is_trading_day(d: date) -> bool:
    """True if KRX securities markets (KOSPI/KOSDAQ) trade on this date."""
    if d.weekday() >= 5:
        return False
    return d.isoformat() not in HOLIDAY_BY_DATE


def day_status(d: date) -> dict:
    """Classification of a single date (assumes supported year)."""
    holiday = holiday_of(d)
    if d.weekday() >= 5:
        day_type = "weekend"
        reason_en = f"Weekend ({_WEEKDAY_EN[d.weekday()]}); KRX is closed on Saturdays and Sundays."
        reason_ko = f"주말({_WEEKDAY_KO[d.weekday()]}요일) — KRX 휴장."
        return {
            "is_trading_day": False,
            "day_type": day_type,
            "reason_en": reason_en,
            "reason_ko": reason_ko,
            "holiday": None,
        }
    if holiday:
        return {
            "is_trading_day": False,
            "day_type": "krx_holiday",
            "reason_en": f"KRX closed: {holiday['name_en']} ({holiday['name_ko']}) [{holiday['kind']}].",
            "reason_ko": f"KRX 휴장: {holiday['name_ko']} ({holiday['kind_label']}).",
            "holiday": holiday,
        }
    return {
        "is_trading_day": True,
        "day_type": "trading_day",
        "reason_en": "Regular KRX trading day (KOSPI/KOSDAQ open).",
        "reason_ko": "정상 매매거래일 (코스피·코스닥 개장).",
        "holiday": None,
    }


def _step_trading_day(d: date, direction: int) -> date | None:
    """Move to the next (direction=1) or previous (direction=-1) trading day.

    Returns None when the step would leave the supported calendar years.
    """
    cur = d
    for _ in range(90):
        cur = cur + timedelta(days=direction)
        if cur.year not in KRX_SUPPORTED_YEARS:
            return None
        if is_trading_day(cur):
            return cur
    return None


def check_trading_day(date_str: str | None = None) -> dict:
    d = today_kst() if date_str is None else parse_date(date_str, "date")
    _require_supported(d)
    st = day_status(d)
    prev_d = _step_trading_day(d, -1)
    next_d = _step_trading_day(d, 1)
    out: dict[str, Any] = {
        "ok": True,
        "date": d.isoformat(),
        "weekday": _WEEKDAY_EN[d.weekday()],
        "weekday_ko": _WEEKDAY_KO[d.weekday()],
        **st,
        "previous_trading_day": prev_d.isoformat() if prev_d else None,
        "next_trading_day": next_d.isoformat() if next_d else None,
        "regular_session": STANDARD_SESSION,
        "special_session": SPECIAL_SESSION_DAYS.get(d.isoformat()),
        "data_as_of": KRX_DATA_AS_OF,
        "supported_years": list(KRX_SUPPORTED_YEARS),
        "note": (
            "Static KRX holiday snapshot. KRX can add closure days during the year "
            "(e.g. temporary public holidays or emergency closures); check KRX notices for late changes."
        ),
    }
    return out


def get_holidays(year: int) -> dict:
    try:
        y = int(year)
    except (TypeError, ValueError):
        raise KrxError("invalid_year", f"'year' must be a 4-digit year; got '{year}'.")
    if y not in KRX_HOLIDAYS:
        lo, hi = min(KRX_SUPPORTED_YEARS), max(KRX_SUPPORTED_YEARS)
        raise KrxError(
            "year_out_of_range",
            f"No KRX holiday snapshot for {y}. Supported years: {lo}-{hi}.",
            {"year": y, "supported_years": list(KRX_SUPPORTED_YEARS), "data_as_of": KRX_DATA_AS_OF},
        )
    holidays = KRX_HOLIDAYS[y]
    by_kind: dict[str, int] = {}
    for h in holidays:
        by_kind[h["kind"]] = by_kind.get(h["kind"], 0) + 1
    return {
        "ok": True,
        "year": y,
        "weekday_closure_count": len(holidays),
        "holidays": holidays,
        "counts_by_kind": by_kind,
        "data_as_of": KRX_DATA_AS_OF,
        "note": (
            f"{y} KRX securities-market closures on weekdays (weekends are always closed and not listed). "
            "Includes public holidays, substitute holidays, temporary/election holidays, Labor Day (May 1) "
            "and the year-end closure day. KRX may add closure days during the year."
        ),
    }


def get_trading_calendar(year: int, month: int | None = None) -> dict:
    try:
        y = int(year)
    except (TypeError, ValueError):
        raise KrxError("invalid_year", f"'year' must be a 4-digit year; got '{year}'.")
    if y not in KRX_HOLIDAYS:
        lo, hi = min(KRX_SUPPORTED_YEARS), max(KRX_SUPPORTED_YEARS)
        raise KrxError(
            "year_out_of_range",
            f"No KRX calendar snapshot for {y}. Supported years: {lo}-{hi}.",
            {"year": y, "supported_years": list(KRX_SUPPORTED_YEARS), "data_as_of": KRX_DATA_AS_OF},
        )
    if month is not None:
        try:
            m = int(month)
        except (TypeError, ValueError):
            raise KrxError("invalid_month", f"'month' must be 1-12; got '{month}'.")
        if not 1 <= m <= 12:
            raise KrxError("invalid_month", f"'month' must be 1-12; got '{month}'.")
        days_in_month = calendar.monthrange(y, m)[1]
        days: list[dict] = []
        trading = 0
        for day in range(1, days_in_month + 1):
            d = date(y, m, day)
            st = day_status(d)
            if st["is_trading_day"]:
                trading += 1
            entry = {
                "date": d.isoformat(),
                "weekday": _WEEKDAY_EN[d.weekday()],
                "weekday_ko": _WEEKDAY_KO[d.weekday()],
                "is_trading_day": st["is_trading_day"],
                "day_type": st["day_type"],
            }
            if st["holiday"]:
                entry["holiday_name_en"] = st["holiday"]["name_en"]
                entry["holiday_name_ko"] = st["holiday"]["name_ko"]
                entry["holiday_kind"] = st["holiday"]["kind"]
            days.append(entry)
        return {
            "ok": True,
            "year": y,
            "month": m,
            "trading_days": trading,
            "closed_weekdays": sum(1 for x in days if x["day_type"] == "krx_holiday"),
            "days": days,
            "data_as_of": KRX_DATA_AS_OF,
        }

    months: list[dict] = []
    total = 0
    for m in range(1, 13):
        days_in_month = calendar.monthrange(y, m)[1]
        tcount = sum(1 for day in range(1, days_in_month + 1) if is_trading_day(date(y, m, day)))
        m_holidays = [h for h in KRX_HOLIDAYS[y] if h["date"].startswith(f"{y:04d}-{m:02d}-")]
        total += tcount
        months.append(
            {
                "month": m,
                "trading_days": tcount,
                "holidays": [{"date": h["date"], "name_en": h["name_en"], "name_ko": h["name_ko"]} for h in m_holidays],
            }
        )
    return {
        "ok": True,
        "year": y,
        "total_trading_days": total,
        "weekday_closure_count": len(KRX_HOLIDAYS[y]),
        "months": months,
        "data_as_of": KRX_DATA_AS_OF,
    }


def count_trading_days(start_date: str, end_date: str) -> dict:
    start = parse_date(start_date, "start_date")
    end = parse_date(end_date, "end_date")
    _require_supported(start, "start_date")
    _require_supported(end, "end_date")
    if start > end:
        raise KrxError(
            "start_after_end",
            f"start_date {start.isoformat()} is after end_date {end.isoformat()}. Swap them or use add_krx_trading_days with a negative count.",
        )
    calendar_days = (end - start).days + 1
    if calendar_days > 366 * len(KRX_SUPPORTED_YEARS) + 10:
        raise KrxError("range_too_long", "Date range is longer than the supported calendar snapshot.")
    cur = start
    trading = 0
    closed_weekdays = 0
    weekend_days = 0
    while cur <= end:
        if is_trading_day(cur):
            trading += 1
        elif cur.weekday() >= 5:
            weekend_days += 1
        else:
            closed_weekdays += 1
        cur += timedelta(days=1)
    return {
        "ok": True,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "inclusive": True,
        "trading_days": trading,
        "calendar_days": calendar_days,
        "closed_weekdays": closed_weekdays,
        "weekend_days": weekend_days,
        "data_as_of": KRX_DATA_AS_OF,
        "note": "Both endpoints are included, like Excel NETWORKDAYS: a trading day on start_date or end_date counts.",
    }


def add_trading_days(date_str: str, trading_days: int) -> dict:
    start = parse_date(date_str, "date")
    _require_supported(start)
    try:
        n = int(trading_days)
    except (TypeError, ValueError):
        raise KrxError("invalid_count", f"'trading_days' must be an integer; got '{trading_days}'.")
    if abs(n) > 1500:
        raise KrxError("count_too_large", "'trading_days' must be between -1500 and 1500.")

    cur = start
    if n > 0:
        remaining = n
        while remaining > 0:
            nxt = _step_trading_day(cur, 1)
            if nxt is None:
                raise KrxError(
                    "range_exceeded",
                    f"Counting {n} trading days from {start.isoformat()} runs past the supported calendar "
                    f"({min(KRX_SUPPORTED_YEARS)}-{max(KRX_SUPPORTED_YEARS)}).",
                    {"supported_years": list(KRX_SUPPORTED_YEARS)},
                )
            cur = nxt
            remaining -= 1
    elif n < 0:
        remaining = -n
        while remaining > 0:
            prv = _step_trading_day(cur, -1)
            if prv is None:
                raise KrxError(
                    "range_exceeded",
                    f"Counting {n} trading days from {start.isoformat()} runs before the supported calendar "
                    f"({min(KRX_SUPPORTED_YEARS)}-{max(KRX_SUPPORTED_YEARS)}).",
                    {"supported_years": list(KRX_SUPPORTED_YEARS)},
                )
            cur = prv
            remaining -= 1

    return {
        "ok": True,
        "start_date": start.isoformat(),
        "start_is_trading_day": is_trading_day(start),
        "trading_days": n,
        "result_date": cur.isoformat(),
        "result_weekday": _WEEKDAY_EN[cur.weekday()],
        "result_weekday_ko": _WEEKDAY_KO[cur.weekday()],
        "data_as_of": KRX_DATA_AS_OF,
        "note": (
            "The start date itself is not counted. For a positive count, counting begins with the next day; "
            "for a negative count, with the previous day. If start_date is not a trading day, the first "
            "trading day in that direction becomes step 1."
        ),
    }


def get_settlement_date(trade_date: str, settlement_days: int = 2) -> dict:
    """KRX stock settlement date: trade day + N trading days (T+2 currently)."""
    t = parse_date(trade_date, "trade_date")
    _require_supported(t, "trade_date")
    try:
        offset = int(settlement_days)
    except (TypeError, ValueError):
        raise KrxError("invalid_settlement_days", f"'settlement_days' must be an integer; got '{settlement_days}'.")
    if not 0 <= offset <= 10:
        raise KrxError("invalid_settlement_days", "'settlement_days' must be between 0 and 10.")
    if not is_trading_day(t):
        st = day_status(t)
        nxt = _step_trading_day(t, 1)
        raise KrxError(
            "not_a_trading_day",
            f"{t.isoformat()} is not a KRX trading day ({st['reason_en']}) "
            f"(next trading day: {nxt.isoformat() if nxt else 'n/a'}).",
            {"trade_date": t.isoformat(), "day_type": st["day_type"], "next_trading_day": nxt.isoformat() if nxt else None},
        )
    res = add_trading_days(t.isoformat(), offset)
    return {
        "ok": True,
        "trade_date": t.isoformat(),
        "settlement_days": offset,
        "settlement_date": res["result_date"],
        "settlement_weekday": res["result_weekday"],
        "settlement_weekday_ko": res["result_weekday_ko"],
        "calendar_days_elapsed": (parse_date(res["result_date"]) - t).days,
        "rule": (
            "KRX securities (stocks, ETFs, ETNs, ELWs) settle T+2 trading days: the settlement date is the "
            "2nd trading day after the trade date, skipping weekends and KRX holidays. As of 2026-12-19 this "
            "is the current rule; a move to T+1 is targeted for 2028 at the earliest (roadmap 2026-11-02). "
            "Bonds and derivatives settle on different schedules."
        ),
        "data_as_of": KRX_DATA_AS_OF,
    }


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """n-th weekday (Monday=0) of a month."""
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + 7 * (n - 1))


def _expiry_nominal(year: int, month: int, nominal: str) -> date:
    if nominal == "second_thursday":
        return _nth_weekday(year, month, 3, 2)
    if nominal == "third_monday":
        return _nth_weekday(year, month, 0, 3)
    if nominal == "third_tuesday":
        return _nth_weekday(year, month, 1, 3)
    if nominal == "third_wednesday":
        return _nth_weekday(year, month, 2, 3)
    raise KrxError("unknown_rule", f"Unsupported expiry rule '{nominal}'.")


def get_derivatives_expiry(year: int, month: int) -> dict:
    try:
        y, m = int(year), int(month)
    except (TypeError, ValueError):
        raise KrxError("invalid_period", "'year' and 'month' must be integers.")
    if y not in KRX_SUPPORTED_YEARS:
        raise KrxError(
            "year_out_of_range",
            f"Supported years: {min(KRX_SUPPORTED_YEARS)}-{max(KRX_SUPPORTED_YEARS)}; got {y}.",
            {"supported_years": list(KRX_SUPPORTED_YEARS)},
        )
    if not 1 <= m <= 12:
        raise KrxError("invalid_month", "'month' must be 1-12.")

    products: dict[str, dict] = {}
    for key, rule in DERIVATIVE_RULES.items():
        quarterly = rule["frequency"] == "quarterly"
        if quarterly and m not in rule["quarterly_months"]:
            products[key] = {
                "name_en": rule["name_en"],
                "name_ko": rule["name_ko"],
                "applicable_this_month": False,
                "reason": f"Quarterly contract — delivery months are {rule['quarterly_months']}.",
                "rule_en": rule["rule_en"],
            }
            continue
        nominal_date = _expiry_nominal(y, m, rule["nominal"])
        shifted = False
        expiry = nominal_date
        # Shift to the previous trading day while the nominal date is not a trading day.
        for _ in range(15):
            if is_trading_day(expiry):
                break
            expiry = expiry - timedelta(days=1)
            shifted = True
        if expiry.year not in KRX_SUPPORTED_YEARS:
            raise KrxError("range_exceeded", "Expiry date falls outside the supported calendar snapshot.")
        entry: dict[str, Any] = {
            "name_en": rule["name_en"],
            "name_ko": rule["name_ko"],
            "applicable_this_month": True,
            "nominal_date": nominal_date.isoformat(),
            "expiry_date": expiry.isoformat(),
            "expiry_weekday": _WEEKDAY_EN[expiry.weekday()],
            "shifted_earlier": shifted,
            "rule_en": rule["rule_en"],
            "rule_ko": rule["rule_ko"],
        }
        if key == "index_futures_options":
            entry["is_quarterly_contract"] = m in rule["quarterly_months"]
        products[key] = entry

    return {
        "ok": True,
        "year": y,
        "month": m,
        "products": products,
        "data_as_of": KRX_DATA_AS_OF,
        "note": (
            "KRX derivatives final trading days. If the nominal day is a KRX holiday, expiry moves to the "
            "previous trading day. Weekly options (결제주 옵션) and volatility index futures follow separate rules "
            "and are not included. Confirm with KRX notices for late changes."
        ),
    }
