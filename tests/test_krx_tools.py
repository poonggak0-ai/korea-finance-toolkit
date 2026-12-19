"""Tests for KRX trading calendar, settlement and derivatives expiry tools."""

from __future__ import annotations

from datetime import date
from typing import ClassVar

import pytest

from korea_finance_toolkit import tools as T
from korea_finance_toolkit.krx_calendar import is_trading_day
from korea_finance_toolkit.krx_data import (
    KRX_DATA_AS_OF,
    KRX_HOLIDAYS,
    KRX_SUPPORTED_YEARS,
)

# Published 2026 month-by-month KRX trading-day counts (mobum.org/calendar, 2026-12-19)
TRADING_DAYS_2026 = {
    1: 21, 2: 17, 3: 21, 4: 22, 5: 18, 6: 21,
    7: 22, 8: 20, 9: 20, 10: 20, 11: 21, 12: 21,
}


class TestHolidays:
    @pytest.mark.parametrize(
        "year,count",
        [(2024, 17), (2025, 19), (2026, 17), (2027, 16)],
    )
    def test_year_closure_counts(self, year, count):
        r = T.get_krx_holidays(year)
        assert r["ok"] is True
        assert r["year"] == year
        assert r["weekday_closure_count"] == count
        assert len(r["holidays"]) == count
        assert r["data_as_of"] == KRX_DATA_AS_OF
        # every entry is a weekday inside the year and has bilingual names
        for h in r["holidays"]:
            d = date.fromisoformat(h["date"])
            assert d.year == year
            assert d.weekday() < 5
            assert h["name_en"] and h["name_ko"] and h["kind"] and h["kind_label"]

    def test_2026_full_list_matches_published_calendar(self):
        r = T.get_krx_holidays(2026)
        got = {h["date"]: h["name_ko"] for h in r["holidays"]}
        expected_dates = {
            "2026-01-01", "2026-02-16", "2026-02-17", "2026-02-18", "2026-03-02",
            "2026-05-01", "2026-05-05", "2026-05-25", "2026-06-03", "2026-07-17",
            "2026-08-17", "2026-09-24", "2026-09-25", "2026-10-05", "2026-10-09",
            "2026-12-25", "2026-12-31",
        }
        assert set(got) == expected_dates
        assert "성탄절" in got["2026-12-25"]
        assert "연말" in got["2026-12-31"]
        assert "제헌절" in got["2026-07-17"]
        assert "지방선거" in got["2026-06-03"]
        assert "노동절" in got["2026-05-01"] or "근로자의 날" in got["2026-05-01"]

    def test_2027_list_matches_published_calendar(self):
        r = T.get_krx_holidays(2027)
        got = {h["date"] for h in r["holidays"]}
        expected = {
            "2027-01-01", "2027-02-08", "2027-02-09", "2027-03-01", "2027-05-03",
            "2027-05-05", "2027-05-13", "2027-07-19", "2027-08-16", "2027-09-14",
            "2027-09-15", "2027-09-16", "2027-10-04", "2027-10-11", "2027-12-27",
            "2027-12-31",
        }
        assert got == expected

    def test_2025_temporary_holidays_included(self):
        r = T.get_krx_holidays(2025)
        by_date = {h["date"]: h for h in r["holidays"]}
        assert by_date["2025-01-27"]["kind"] == "temporary_holiday"
        assert by_date["2025-06-03"]["kind"] == "election_day"
        assert by_date["2025-05-01"]["kind"] == "labor_day"
        assert by_date["2025-12-31"]["kind"] == "year_end_closure"

    def test_2024_election_and_labor_day(self):
        r = T.get_krx_holidays(2024)
        by_date = {h["date"]: h for h in r["holidays"]}
        assert by_date["2024-04-10"]["kind"] == "election_day"
        assert by_date["2024-05-01"]["kind"] == "labor_day"
        assert by_date["2024-05-06"]["kind"] == "substitute_holiday"
        assert by_date["2024-02-12"]["kind"] == "substitute_holiday"

    def test_counts_by_kind(self):
        r = T.get_krx_holidays(2026)
        kinds = r["counts_by_kind"]
        assert kinds["substitute_holiday"] == 4  # 3/2, 5/25, 8/17, 10/5
        assert kinds["labor_day"] == 1
        assert kinds["year_end_closure"] == 1
        assert kinds["election_day"] == 1

    @pytest.mark.parametrize("year", [2023, 2028, 1999, 0])
    def test_unsupported_year(self, year):
        r = T.get_krx_holidays(year)
        assert r["ok"] is False
        assert r["error"]["code"] == "year_out_of_range"
        assert r["error"]["details"]["supported_years"] == [2024, 2025, 2026, 2027]
        assert "hint" in r

    def test_invalid_year_type(self):
        r = T.get_krx_holidays("abc")  # type: ignore[arg-type]
        assert r["ok"] is False
        assert r["error"]["code"] == "invalid_year"


class TestCheckTradingDay:
    @pytest.mark.parametrize(
        "d,is_open,day_type",
        [
            ("2026-12-24", True, "trading_day"),
            ("2026-12-25", False, "krx_holiday"),
            ("2026-12-26", False, "weekend"),
            ("2026-12-27", False, "weekend"),
            ("2026-12-28", True, "trading_day"),
            ("2026-12-30", True, "trading_day"),
            ("2026-12-31", False, "krx_holiday"),
            ("2026-01-01", False, "krx_holiday"),
            ("2026-03-02", False, "krx_holiday"),
            ("2026-05-01", False, "krx_holiday"),
            ("2026-06-03", False, "krx_holiday"),
            ("2026-07-17", False, "krx_holiday"),
            ("2026-10-09", False, "krx_holiday"),
            ("2027-01-01", False, "krx_holiday"),
            ("2027-01-04", True, "trading_day"),
            ("2027-05-12", True, "trading_day"),
            ("2027-05-13", False, "krx_holiday"),
            ("2027-12-30", True, "trading_day"),
            ("2027-12-31", False, "krx_holiday"),
            ("2024-04-10", False, "krx_holiday"),
            ("2025-01-27", False, "krx_holiday"),
            ("2025-06-03", False, "krx_holiday"),
            ("2025-10-08", False, "krx_holiday"),
            ("2025-10-09", False, "krx_holiday"),
            ("2025-10-10", True, "trading_day"),
        ],
    )
    def test_status(self, d, is_open, day_type):
        r = T.check_krx_trading_day(d)
        assert r["ok"] is True
        assert r["date"] == d
        assert r["is_trading_day"] is is_open
        assert r["day_type"] == day_type
        assert r["data_as_of"] == KRX_DATA_AS_OF
        assert r["supported_years"] == list(KRX_SUPPORTED_YEARS)
        assert r["regular_session"]["regular_session"] == "09:00-15:30"
        if not is_open:
            assert r["reason_en"]
            assert r["reason_ko"]

    def test_holiday_payload(self):
        r = T.check_krx_trading_day("2026-12-25")
        assert r["holiday"]["name_ko"] == "성탄절"
        assert r["holiday"]["kind"] == "public_holiday"
        assert r["previous_trading_day"] == "2026-12-24"
        assert r["next_trading_day"] == "2026-12-28"

    def test_special_session_note_2027_first_day(self):
        r = T.check_krx_trading_day("2027-01-04")
        assert r["special_session"] is not None
        assert "10:00" in r["special_session"]["note_en"]

    def test_special_session_absent_on_normal_day(self):
        r = T.check_krx_trading_day("2026-12-24")
        assert r["special_session"] is None

    def test_year_boundary_has_no_next_day(self):
        r = T.check_krx_trading_day("2027-12-31")
        assert r["is_trading_day"] is False
        assert r["next_trading_day"] is None  # 2028 is outside the snapshot

    def test_defaults_to_today(self):
        r = T.check_krx_trading_day()
        assert r["ok"] is True
        assert len(r["date"]) == 10

    @pytest.mark.parametrize("fmt", ["2026-12-24", "20261224", "2026.12.24", "2026/12/24"])
    def test_date_formats(self, fmt):
        r = T.check_krx_trading_day(fmt)
        assert r["ok"] is True
        assert r["date"] == "2026-12-24"

    @pytest.mark.parametrize("bad", ["2026-13-01", "2026-02-30", "2026-12", "24/12/2026", "abc", "2026"])
    def test_invalid_dates(self, bad):
        r = T.check_krx_trading_day(bad)
        assert r["ok"] is False
        assert r["error"]["code"] in ("invalid_date", "missing_month_day")
        assert "hint" in r

    @pytest.mark.parametrize("d", ["2023-12-29", "2028-01-03"])
    def test_out_of_range_date(self, d):
        r = T.check_krx_trading_day(d)
        assert r["ok"] is False
        assert r["error"]["code"] == "year_out_of_range"


class TestTradingCalendar:
    def test_2026_annual_summary_matches_published_counts(self):
        r = T.get_krx_trading_calendar(2026)
        assert r["ok"] is True
        assert r["year"] == 2026
        assert r["total_trading_days"] == 244
        assert r["weekday_closure_count"] == 17
        months = {m["month"]: m for m in r["months"]}
        assert set(months) == set(range(1, 13))
        for m, count in TRADING_DAYS_2026.items():
            assert months[m]["trading_days"] == count, f"month {m}"
        assert sum(m["trading_days"] for m in r["months"]) == 244
        # holiday list per month
        dec = months[12]
        assert {h["date"] for h in dec["holidays"]} == {"2026-12-25", "2026-12-31"}

    def test_2027_annual_summary(self):
        cal = T.get_krx_trading_calendar(2027)
        assert cal["ok"] is True
        assert cal["weekday_closure_count"] == 16
        # 2027 has 261 weekdays (365 days starting on a Friday) - 16 closures = 245 trading days
        assert cal["total_trading_days"] == 245
        assert sum(m["trading_days"] for m in cal["months"]) == 245
        months = {m["month"]: m for m in cal["months"]}
        assert months[5]["trading_days"] == 18  # May: 3 closures (5/3, 5/5, 5/13)
        assert months[9]["trading_days"] == 19  # Sep: 3 Chuseok closures (9/14-16)

    def test_month_calendar_day_by_day(self):
        r = T.get_krx_trading_calendar(2026, 12)
        assert r["ok"] is True
        assert r["month"] == 12
        assert r["trading_days"] == 21
        assert r["closed_weekdays"] == 2
        assert len(r["days"]) == 31
        by_date = {d["date"]: d for d in r["days"]}
        assert by_date["2026-12-25"]["is_trading_day"] is False
        assert by_date["2026-12-25"]["holiday_name_ko"] == "성탄절"
        assert by_date["2026-12-31"]["holiday_kind"] == "year_end_closure"
        assert by_date["2026-12-24"]["is_trading_day"] is True
        assert by_date["2026-12-19"]["day_type"] == "weekend"

    def test_february_2026_has_17_trading_days(self):
        r = T.get_krx_trading_calendar(2026, 2)
        assert r["trading_days"] == 17
        assert r["closed_weekdays"] == 3  # 2/16, 2/17, 2/18
        assert len(r["days"]) == 28

    def test_all_2026_months_consistent_with_is_trading_day(self):
        cal = T.get_krx_trading_calendar(2026)
        for m in cal["months"]:
            month_cal = T.get_krx_trading_calendar(2026, m["month"])
            assert month_cal["trading_days"] == m["trading_days"]

    @pytest.mark.parametrize("bad_month", [0, 13, -1, "x"])
    def test_invalid_month(self, bad_month):
        r = T.get_krx_trading_calendar(2026, bad_month)  # type: ignore[arg-type]
        assert r["ok"] is False
        assert r["error"]["code"] == "invalid_month"

    def test_unsupported_year(self):
        r = T.get_krx_trading_calendar(2030)
        assert r["ok"] is False
        assert r["error"]["code"] == "year_out_of_range"


class TestCountTradingDays:
    def test_full_year_2026(self):
        r = T.count_krx_trading_days("2026-01-01", "2026-12-31")
        assert r["ok"] is True
        assert r["trading_days"] == 244
        assert r["calendar_days"] == 365
        assert r["closed_weekdays"] == 17
        assert r["weekend_days"] == 104
        assert r["inclusive"] is True

    def test_four_day_window_across_christmas(self):
        # 12/24 Thu (open), 12/25 Fri (holiday), 12/26 Sat, 12/27 Sun, 12/28 Mon (open)
        r = T.count_krx_trading_days("2026-12-24", "2026-12-28")
        assert r["trading_days"] == 2
        assert r["calendar_days"] == 5
        assert r["closed_weekdays"] == 1
        assert r["weekend_days"] == 2

    def test_single_day(self):
        assert T.count_krx_trading_days("2026-12-24", "2026-12-24")["trading_days"] == 1
        assert T.count_krx_trading_days("2026-12-25", "2026-12-25")["trading_days"] == 0

    def test_single_week(self):
        # Mon 2026-12-28 .. Fri 2026-12-31 -> 3 trading days (31st closed)
        r = T.count_krx_trading_days("2026-12-28", "2026-12-31")
        assert r["trading_days"] == 3

    def test_year_boundary_range(self):
        # 2026-12-30 (Wed, open), 12-31 closed, 2027-01-01 closed, 01-02 Sat, 01-03 Sun, 01-04 Mon open
        r = T.count_krx_trading_days("2026-12-30", "2027-01-04")
        assert r["ok"] is True
        assert r["trading_days"] == 2

    def test_start_after_end(self):
        r = T.count_krx_trading_days("2026-12-31", "2026-12-24")
        assert r["ok"] is False
        assert r["error"]["code"] == "start_after_end"
        assert "hint" in r

    def test_out_of_range(self):
        r = T.count_krx_trading_days("2023-12-01", "2024-01-10")
        assert r["ok"] is False
        assert r["error"]["code"] == "year_out_of_range"

    def test_invalid_date(self):
        r = T.count_krx_trading_days("2026-12-24", "tomorrow")
        assert r["ok"] is False
        assert r["error"]["code"] == "invalid_date"


class TestAddTradingDays:
    @pytest.mark.parametrize(
        "start,n,expected",
        [
            ("2026-12-24", 0, "2026-12-24"),
            ("2026-12-24", 1, "2026-12-28"),  # 25 holiday, 26-27 weekend
            ("2026-12-24", 2, "2026-12-29"),
            ("2026-12-24", 3, "2026-12-30"),
            ("2026-12-24", 4, "2027-01-04"),  # 12/31, 1/1 holiday, 1/2-3 weekend
            ("2026-12-28", -1, "2026-12-24"),
            ("2027-01-04", -1, "2026-12-30"),
            ("2027-05-12", 1, "2027-05-14"),  # 5/13 Buddha's Birthday
            ("2027-05-14", -1, "2027-05-12"),
            # start on a non-trading day: counting starts from the next trading day
            ("2026-12-25", 1, "2026-12-28"),
            ("2026-12-26", 1, "2026-12-28"),
            ("2026-12-31", -1, "2026-12-30"),
            ("2026-01-01", 1, "2026-01-02"),
        ],
    )
    def test_add(self, start, n, expected):
        r = T.add_krx_trading_days(start, n)
        assert r["ok"] is True, r
        assert r["result_date"] == expected
        assert r["start_date"] == start
        assert r["trading_days"] == n
        assert r["data_as_of"] == KRX_DATA_AS_OF

    def test_result_is_always_a_trading_day(self):
        for n in range(30):
            r = T.add_krx_trading_days("2026-12-01", n)
            assert r["ok"] is True
            assert is_trading_day(date.fromisoformat(r["result_date"]))

    def test_forward_and_back_are_inverse(self):
        f = T.add_krx_trading_days("2026-06-01", 25)
        b = T.add_krx_trading_days(f["result_date"], -25)
        assert b["result_date"] == "2026-06-01"

    def test_range_exceeded_forward(self):
        r = T.add_krx_trading_days("2027-12-30", 5)
        assert r["ok"] is False
        assert r["error"]["code"] == "range_exceeded"

    def test_range_exceeded_backward(self):
        r = T.add_krx_trading_days("2024-01-02", -5)
        assert r["ok"] is False
        assert r["error"]["code"] == "range_exceeded"

    def test_count_limit(self):
        r = T.add_krx_trading_days("2026-06-01", 5000)
        assert r["ok"] is False
        assert r["error"]["code"] == "count_too_large"

    def test_invalid_date(self):
        r = T.add_krx_trading_days("not-a-date", 1)
        assert r["ok"] is False
        assert r["error"]["code"] == "invalid_date"


class TestSettlementDate:
    @pytest.mark.parametrize(
        "trade,settle",
        [
            ("2026-12-18", "2026-12-22"),  # Fri -> Tue (T+2)
            ("2026-12-21", "2026-12-23"),  # Mon -> Wed
            ("2026-12-24", "2026-12-29"),  # Thu -> Tue (25 holiday, 26-27 weekend)
            ("2026-12-30", "2027-01-05"),  # Wed -> Tue (31, 1/1 holidays, 1/2-3 weekend, 1/4=1, 1/5=2)
            ("2027-05-11", "2027-05-14"),  # Tue -> Fri (5/12=1, 5/13 holiday, 5/14=2)
            ("2026-01-02", "2026-01-06"),  # Fri -> Tue (no closure between)
        ],
    )
    def test_t_plus_2(self, trade, settle):
        r = T.get_krx_settlement_date(trade)
        assert r["ok"] is True, r
        assert r["trade_date"] == trade
        assert r["settlement_days"] == 2
        assert r["settlement_date"] == settle
        assert "T+2" in r["rule"]
        assert r["data_as_of"] == KRX_DATA_AS_OF

    def test_custom_offset(self):
        r = T.get_krx_settlement_date("2026-12-24", 1)
        assert r["ok"] is True
        assert r["settlement_date"] == "2026-12-28"
        r0 = T.get_krx_settlement_date("2026-12-24", 0)
        assert r0["settlement_date"] == "2026-12-24"

    def test_non_trading_trade_date_gives_next_day_hint(self):
        r = T.get_krx_settlement_date("2026-12-31")
        assert r["ok"] is False
        assert r["error"]["code"] == "not_a_trading_day"
        assert r["error"]["details"]["next_trading_day"] == "2027-01-04"
        assert "hint" in r

    def test_weekend_trade_date_rejected(self):
        r = T.get_krx_settlement_date("2026-12-19")
        assert r["ok"] is False
        assert r["error"]["code"] == "not_a_trading_day"
        assert r["error"]["details"]["day_type"] == "weekend"

    @pytest.mark.parametrize("offset", [-1, 11, "x"])
    def test_invalid_offset(self, offset):
        r = T.get_krx_settlement_date("2026-12-24", offset)  # type: ignore[arg-type]
        assert r["ok"] is False
        assert r["error"]["code"] == "invalid_settlement_days"


class TestDerivativesExpiry:
    INDEX_2026: ClassVar[dict[int, str]] = {
        1: "2026-01-08", 2: "2026-02-12", 3: "2026-03-12", 4: "2026-04-09",
        5: "2026-05-14", 6: "2026-06-11", 7: "2026-07-09", 8: "2026-08-13",
        9: "2026-09-10", 10: "2026-10-08", 11: "2026-11-12", 12: "2026-12-10",
    }
    CURRENCY_2026: ClassVar[dict[int, str]] = {
        1: "2026-01-19", 2: "2026-02-13", 3: "2026-03-16", 4: "2026-04-20",
        5: "2026-05-18", 6: "2026-06-15", 7: "2026-07-20", 8: "2026-08-14",
        9: "2026-09-21", 10: "2026-10-19", 11: "2026-11-16", 12: "2026-12-21",
    }
    GOLD_2026: ClassVar[dict[int, str]] = {
        1: "2026-01-21", 2: "2026-02-13", 3: "2026-03-18", 4: "2026-04-15",
        5: "2026-05-20", 6: "2026-06-17", 7: "2026-07-15", 8: "2026-08-19",
        9: "2026-09-16", 10: "2026-10-21", 11: "2026-11-18", 12: "2026-12-16",
    }
    BOND_2026: ClassVar[dict[int, str]] = {3: "2026-03-17", 6: "2026-06-16", 9: "2026-09-15", 12: "2026-12-15"}

    def test_2026_index_expiry_matches_published_dates(self):
        for month, expected in self.INDEX_2026.items():
            r = T.get_krx_derivatives_expiry(2026, month)
            assert r["ok"] is True
            p = r["products"]["index_futures_options"]
            assert p["applicable_this_month"] is True
            assert p["expiry_date"] == expected, f"month {month}"
            assert p["expiry_weekday"] == "Thursday"
            assert p["shifted_earlier"] is False
            assert p["is_quarterly_contract"] is (month in (3, 6, 9, 12))

    def test_2026_currency_expiry_with_holiday_shift(self):
        for month, expected in self.CURRENCY_2026.items():
            p = T.get_krx_derivatives_expiry(2026, month)["products"]["currency_futures"]
            assert p["expiry_date"] == expected, f"month {month}"
        # February: nominal 3rd Monday 2026-02-16 is a holiday (Seollal) -> previous trading day 02-13
        feb = T.get_krx_derivatives_expiry(2026, 2)["products"]["currency_futures"]
        assert feb["nominal_date"] == "2026-02-16"
        assert feb["shifted_earlier"] is True
        # August: nominal 2026-08-17 (Liberation Day substitute) -> 08-14
        aug = T.get_krx_derivatives_expiry(2026, 8)["products"]["currency_futures"]
        assert aug["nominal_date"] == "2026-08-17"
        assert aug["shifted_earlier"] is True

    def test_2026_gold_expiry(self):
        for month, expected in self.GOLD_2026.items():
            p = T.get_krx_derivatives_expiry(2026, month)["products"]["gold_futures"]
            assert p["expiry_date"] == expected, f"month {month}"
        feb = T.get_krx_derivatives_expiry(2026, 2)["products"]["gold_futures"]
        assert feb["nominal_date"] == "2026-02-18"
        assert feb["expiry_date"] == "2026-02-13"
        assert feb["shifted_earlier"] is True

    def test_2026_bond_expiry_quarterly_only(self):
        for month in range(1, 13):
            p = T.get_krx_derivatives_expiry(2026, month)["products"]["bond_futures"]
            if month in self.BOND_2026:
                assert p["applicable_this_month"] is True
                assert p["expiry_date"] == self.BOND_2026[month]
                assert p["expiry_weekday"] == "Tuesday"
            else:
                assert p["applicable_this_month"] is False
                assert "reason" in p

    def test_2027_may_index_expiry_shifts_earlier_from_holiday(self):
        # 2nd Thursday of May 2027 is 2027-05-13, Buddha's Birthday -> 2027-05-12 (Wednesday)
        p = T.get_krx_derivatives_expiry(2027, 5)["products"]["index_futures_options"]
        assert p["nominal_date"] == "2027-05-13"
        assert p["expiry_date"] == "2027-05-12"
        assert p["shifted_earlier"] is True
        assert p["expiry_weekday"] == "Wednesday"

    def test_2027_august_currency_shift(self):
        # 3rd Monday of Aug 2027 = 2027-08-16, Liberation Day substitute -> previous trading day 08-13
        p = T.get_krx_derivatives_expiry(2027, 8)["products"]["currency_futures"]
        assert p["nominal_date"] == "2027-08-16"
        assert p["expiry_date"] == "2027-08-13"
        assert p["shifted_earlier"] is True

    def test_2027_january_index(self):
        p = T.get_krx_derivatives_expiry(2027, 1)["products"]["index_futures_options"]
        assert p["expiry_date"] == "2027-01-14"  # 2nd Thursday

    def test_2024_first_month_index(self):
        p = T.get_krx_derivatives_expiry(2024, 1)["products"]["index_futures_options"]
        assert p["expiry_date"] == "2024-01-11"  # 2nd Thursday

    def test_unsupported_year_and_bad_month(self):
        assert T.get_krx_derivatives_expiry(2023, 1)["error"]["code"] == "year_out_of_range"
        assert T.get_krx_derivatives_expiry(2026, 13)["error"]["code"] == "invalid_month"
        assert T.get_krx_derivatives_expiry("x", 1)["error"]["code"] == "invalid_period"  # type: ignore[arg-type]

    def test_result_has_rules_and_snapshot(self):
        r = T.get_krx_derivatives_expiry(2026, 12)
        assert r["ok"] is True
        assert r["data_as_of"] == KRX_DATA_AS_OF
        assert set(r["products"]) == {
            "index_futures_options", "bond_futures", "currency_futures", "gold_futures",
        }
        assert "휴장일" in r["products"]["index_futures_options"]["rule_ko"]
        assert "결제주" in r["note"]


def test_holiday_data_has_no_duplicates():
    for year, rows in KRX_HOLIDAYS.items():
        dates = [h["date"] for h in rows]
        assert len(dates) == len(set(dates)), year
        assert dates == sorted(dates), year
