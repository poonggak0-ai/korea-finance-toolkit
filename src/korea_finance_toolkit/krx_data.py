"""KRX (Korea Exchange) trading calendar reference data.

Verified 2026-12-19 (KST). Every date below is a weekday (Mon-Fri) on which the
KRX securities market (KOSPI, KOSDAQ, KONEX, ETF/ETN/ELW, bonds) is closed.
Weekends are closed by rule and are not listed here.

Basis and sources
-----------------
- KRX market closure rules: 유가증권시장 업무규정 제5조 / 코스닥시장 업무규정 제5조 —
  Saturdays, Sundays, Korean public holidays (관공서의 공휴일), 근로자의 날 (May 1),
  the year-end closure day (Dec 31; if Dec 31 is a weekend or holiday, the last
  trading day before it is closed), and any day KRX designates (e.g. 임시공휴일).
- 2024: KRX notices (incl. 2024-04-10 National Assembly election, 2024-05-01 Labor Day,
  year-end closure 2024-12-31).
- 2025: KRX notices (inc. 2025-01-27 temporary holiday, 2025-06-03 presidential election
  temporary holiday, 2025-12-31 year-end closure).
- 2026: KRX notices + KRX press release (2026-05-20: 6/3 local election day, 7/17
  Constitution Day) + tossinvest 2026 holiday notice (2026-05-22); 17 weekday closures.
- 2027: KRX market closure rule + 2027 월력요항 (우주항공청 공고 제2026-0078호, 2026-06-29);
  press coverage 2026-12-16/17 (2027-12-31 year-end closure, last trading day 2027-12-30).
  KRX's final official 2027 calendar notice should be checked for any added date.
- Derivatives expiry rules: KRX 파생상품시장 업무규정/세칙 as summarized by public
  KRX calendars (2026 dates cross-checked against mobum.org/calendar 2026-12-19).

This table is a static snapshot. KRX can add closure days during the year
(temporary public holidays, emergency closures); every tool response says
`data_as_of` so callers know which snapshot was used.
"""

from __future__ import annotations

KRX_DATA_AS_OF = "2026-12-19"
KRX_SUPPORTED_YEARS: tuple[int, ...] = (2024, 2025, 2026, 2027)

# kind values
PUBLIC_HOLIDAY = "public_holiday"       # 관공서 공휴일 / 법정 공휴일
SUBSTITUTE = "substitute_holiday"       # 대체공휴일
TEMPORARY = "temporary_holiday"         # 임시공휴일 (KRX closure by designation)
ELECTION = "election_day"               # 선거일 (임시공휴일 / 법정 선거일)
LABOR_DAY = "labor_day"                 # 근로자의 날 / 노동절 (KRX closed every year)
YEAR_END = "year_end_closure"           # 연말 휴장일 (Dec 31 or preceding trading day)

KIND_LABELS = {
    PUBLIC_HOLIDAY: "Public holiday (관공서 공휴일)",
    SUBSTITUTE: "Substitute holiday (대체공휴일)",
    TEMPORARY: "Temporary public holiday (임시공휴일)",
    ELECTION: "Election day (선거일)",
    LABOR_DAY: "Labor Day (근로자의 날 / 노동절)",
    YEAR_END: "Year-end market closure (연말 휴장일)",
}

# Each entry: (ISO date, name_en, name_ko, kind, note)
_RAW: dict[int, list[tuple[str, str, str, str, str]]] = {
    2024: [
        ("2024-01-01", "New Year's Day", "신정", PUBLIC_HOLIDAY, ""),
        ("2024-02-09", "Seollal holiday", "설날 연휴", PUBLIC_HOLIDAY, ""),
        ("2024-02-12", "Seollal substitute holiday", "설날 대체공휴일", SUBSTITUTE, "Substitute for Seollal holiday on Sunday 2024-02-11."),
        ("2024-03-01", "Independence Movement Day", "삼일절", PUBLIC_HOLIDAY, ""),
        ("2024-04-10", "22nd National Assembly election day", "제22대 국회의원선거일", ELECTION, "Public holiday under the Public Official Election Act; markets closed."),
        ("2024-05-01", "Labor Day", "근로자의 날", LABOR_DAY, ""),
        ("2024-05-06", "Children's Day substitute holiday", "어린이날 대체공휴일", SUBSTITUTE, "Substitute for Children's Day (2024-05-05, Sunday)."),
        ("2024-05-15", "Buddha's Birthday", "부처님오신날", PUBLIC_HOLIDAY, ""),
        ("2024-06-06", "Memorial Day", "현충일", PUBLIC_HOLIDAY, ""),
        ("2024-08-15", "National Liberation Day", "광복절", PUBLIC_HOLIDAY, ""),
        ("2024-09-16", "Chuseok holiday", "추석 연휴", PUBLIC_HOLIDAY, ""),
        ("2024-09-17", "Chuseok", "추석", PUBLIC_HOLIDAY, ""),
        ("2024-09-18", "Chuseok holiday", "추석 연휴", PUBLIC_HOLIDAY, ""),
        ("2024-10-03", "National Foundation Day", "개천절", PUBLIC_HOLIDAY, ""),
        ("2024-10-09", "Hangeul Day", "한글날", PUBLIC_HOLIDAY, ""),
        ("2024-12-25", "Christmas Day", "성탄절", PUBLIC_HOLIDAY, ""),
        ("2024-12-31", "Year-end market closure", "연말 휴장일", YEAR_END, ""),
    ],
    2025: [
        ("2025-01-01", "New Year's Day", "신정", PUBLIC_HOLIDAY, ""),
        ("2025-01-27", "Temporary holiday before Seollal", "설 연휴 임시공휴일", TEMPORARY, "Government-designated temporary public holiday; KRX closed (KRX notice 2025-01-16)."),
        ("2025-01-28", "Seollal holiday", "설날 연휴", PUBLIC_HOLIDAY, ""),
        ("2025-01-29", "Seollal", "설날", PUBLIC_HOLIDAY, ""),
        ("2025-01-30", "Seollal holiday", "설날 연휴", PUBLIC_HOLIDAY, ""),
        ("2025-03-03", "Independence Movement Day substitute holiday", "삼일절 대체공휴일", SUBSTITUTE, "Substitute for 2025-03-01 (Saturday)."),
        ("2025-05-01", "Labor Day", "근로자의 날", LABOR_DAY, ""),
        ("2025-05-05", "Children's Day & Buddha's Birthday", "어린이날·부처님오신날", PUBLIC_HOLIDAY, "Both holidays fell on 2025-05-05."),
        ("2025-05-06", "Children's Day substitute holiday", "어린이날 대체공휴일", SUBSTITUTE, "Substitute because Children's Day overlapped Buddha's Birthday."),
        ("2025-06-03", "Presidential election day", "제21대 대통령선거일", ELECTION, "Temporary public holiday; KRX closed (KRX notice 2025-05-20)."),
        ("2025-06-06", "Memorial Day", "현충일", PUBLIC_HOLIDAY, ""),
        ("2025-08-15", "National Liberation Day", "광복절", PUBLIC_HOLIDAY, ""),
        ("2025-10-03", "National Foundation Day", "개천절", PUBLIC_HOLIDAY, ""),
        ("2025-10-06", "Chuseok", "추석", PUBLIC_HOLIDAY, ""),
        ("2025-10-07", "Chuseok holiday", "추석 연휴", PUBLIC_HOLIDAY, ""),
        ("2025-10-08", "Chuseok substitute holiday", "추석 대체공휴일", SUBSTITUTE, "Substitute because the Chuseok holiday period included Sunday 2025-10-05."),
        ("2025-10-09", "Hangeul Day", "한글날", PUBLIC_HOLIDAY, ""),
        ("2025-12-25", "Christmas Day", "성탄절", PUBLIC_HOLIDAY, ""),
        ("2025-12-31", "Year-end market closure", "연말 휴장일", YEAR_END, ""),
    ],
    2026: [
        ("2026-01-01", "New Year's Day", "신정", PUBLIC_HOLIDAY, ""),
        ("2026-02-16", "Seollal holiday", "설날 연휴", PUBLIC_HOLIDAY, ""),
        ("2026-02-17", "Seollal", "설날", PUBLIC_HOLIDAY, ""),
        ("2026-02-18", "Seollal holiday", "설날 연휴", PUBLIC_HOLIDAY, ""),
        ("2026-03-02", "Independence Movement Day substitute holiday", "삼일절 대체공휴일", SUBSTITUTE, "Substitute for 2026-03-01 (Sunday)."),
        ("2026-05-01", "Labor Day (public holiday from 2026)", "노동절(근로자의 날)", LABOR_DAY, "May 1 became a public holiday in 2026; KRX closes on Labor Day regardless."),
        ("2026-05-05", "Children's Day", "어린이날", PUBLIC_HOLIDAY, ""),
        ("2026-05-25", "Buddha's Birthday substitute holiday", "부처님오신날 대체공휴일", SUBSTITUTE, "Substitute for 2026-05-24 (Sunday)."),
        ("2026-06-03", "9th nationwide local election day", "제9회 전국동시지방선거일", ELECTION, "Temporary public holiday; KRX closed (KRX notice 2026-05-20)."),
        ("2026-07-17", "Constitution Day", "제헌절", PUBLIC_HOLIDAY, "Restored as a public holiday in 2026."),
        ("2026-08-17", "National Liberation Day substitute holiday", "광복절 대체공휴일", SUBSTITUTE, "Substitute for 2026-08-15 (Saturday)."),
        ("2026-09-24", "Chuseok holiday", "추석 연휴", PUBLIC_HOLIDAY, ""),
        ("2026-09-25", "Chuseok", "추석", PUBLIC_HOLIDAY, ""),
        ("2026-10-05", "National Foundation Day substitute holiday", "개천절 대체공휴일", SUBSTITUTE, "Substitute for 2026-10-03 (Saturday)."),
        ("2026-10-09", "Hangeul Day", "한글날", PUBLIC_HOLIDAY, ""),
        ("2026-12-25", "Christmas Day", "성탄절", PUBLIC_HOLIDAY, ""),
        ("2026-12-31", "Year-end market closure", "연말 휴장일", YEAR_END, "Last trading day of 2026 is 2026-12-30 (KRX announcement 2026-12-17)."),
    ],
    2027: [
        ("2027-01-01", "New Year's Day", "신정", PUBLIC_HOLIDAY, ""),
        ("2027-02-08", "Seollal holiday", "설날 연휴", PUBLIC_HOLIDAY, ""),
        ("2027-02-09", "Seollal substitute holiday", "설날 대체공휴일", SUBSTITUTE, "Substitute for Seollal on Sunday 2027-02-07."),
        ("2027-03-01", "Independence Movement Day", "삼일절", PUBLIC_HOLIDAY, ""),
        ("2027-05-03", "Labor Day substitute holiday", "노동절 대체공휴일", SUBSTITUTE, "Substitute for 2027-05-01 (Saturday)."),
        ("2027-05-05", "Children's Day", "어린이날", PUBLIC_HOLIDAY, ""),
        ("2027-05-13", "Buddha's Birthday", "부처님오신날", PUBLIC_HOLIDAY, ""),
        ("2027-07-19", "Constitution Day substitute holiday", "제헌절 대체공휴일", SUBSTITUTE, "Substitute for 2027-07-17 (Saturday)."),
        ("2027-08-16", "National Liberation Day substitute holiday", "광복절 대체공휴일", SUBSTITUTE, "Substitute for 2027-08-15 (Sunday)."),
        ("2027-09-14", "Chuseok holiday", "추석 연휴", PUBLIC_HOLIDAY, ""),
        ("2027-09-15", "Chuseok", "추석", PUBLIC_HOLIDAY, ""),
        ("2027-09-16", "Chuseok holiday", "추석 연휴", PUBLIC_HOLIDAY, ""),
        ("2027-10-04", "National Foundation Day substitute holiday", "개천절 대체공휴일", SUBSTITUTE, "Substitute for 2027-10-03 (Sunday)."),
        ("2027-10-11", "Hangeul Day substitute holiday", "한글날 대체공휴일", SUBSTITUTE, "Substitute for 2027-10-09 (Saturday)."),
        ("2027-12-27", "Christmas Day substitute holiday", "성탄절 대체공휴일", SUBSTITUTE, "Substitute for 2027-12-25 (Saturday)."),
        ("2027-12-31", "Year-end market closure", "연말 휴장일", YEAR_END, "Last trading day of 2027 is 2027-12-30 (KRX announcement 2026-12-17)."),
    ],
}

KRX_HOLIDAYS: dict[int, list[dict]] = {
    year: [
        {
            "date": d,
            "name_en": en,
            "name_ko": ko,
            "kind": kind,
            "kind_label": KIND_LABELS[kind],
            "note": note,
        }
        for (d, en, ko, kind, note) in rows
    ]
    for year, rows in _RAW.items()
}

HOLIDAY_BY_DATE: dict[str, dict] = {
    h["date"]: h for rows in KRX_HOLIDAYS.values() for h in rows
}

# Days with a special (late) regular-session opening announced by KRX.
SPECIAL_SESSION_DAYS: dict[str, dict] = {
    "2026-01-02": {
        "note_en": "First trading day of 2026: regular market opened at 10:00 KST (KRX annual schedule).",
        "note_ko": "2026년 첫 거래일: 정규장 10:00 개장.",
    },
    "2026-11-19": {
        "note_en": "CSAT (대학수학능력시험) day: regular market 10:00-16:30 KST (opened and closed 1 hour late).",
        "note_ko": "대학수학능력시험일: 정규장 10:00~16:30 (1시간 지연).",
    },
    "2027-01-04": {
        "note_en": "First trading day of 2027: securities regular market opens at 10:00 KST; derivatives regular market at 09:45 KST (KRX announcement 2026-12-17).",
        "note_ko": "2027년 첫 거래일: 증권 정규장 10:00, 파생상품 정규장 09:45 개장 (한국거래소 2026-12-17 발표).",
    },
}

# Standard KRX regular session (KOSPI / KOSDAQ / KONEX, stocks and ETFs).
STANDARD_SESSION = {
    "timezone": "Asia/Seoul",
    "regular_session": "09:00-15:30",
    "continuous_trading_until": "15:20",
    "closing_call_auction": "15:20-15:30",
    "pre_market_auction": "08:30-09:00",
    "after_hours_single_price_auction": "15:40-16:00",
    "note_en": "KRX regular market hours. KRX may open late on the first trading day of a year and on the CSAT (수능) day. Alternative trading system (Nextrade, NXT) sessions are separate and not covered here.",
    "note_ko": "한국거래소 정규시장 시간. 연초 첫 거래일과 수능일에는 개장·폐장이 1시간 늦춰질 수 있습니다. 대체거래소(넥스트레이드, NXT) 거래시간은 별도입니다.",
}

# Derivatives expiry rules (KRX 파생상품시장 세칙). Rule: the nominal date in the
# payment month; if it is a KRX holiday or weekend, the expiry moves to the
# PREVIOUS trading day.
DERIVATIVE_RULES = {
    "index_futures_options": {
        "name_en": "KOSPI 200 / KOSDAQ 150 / KRX 300 index futures & options, stock futures & options, ETF futures",
        "name_ko": "코스피200·코스닥150·KRX300 지수선물·옵션, 주식선물·옵션, ETF선물",
        "rule_en": "Second Thursday of the delivery month. If that day is a KRX holiday, it moves to the previous trading day.",
        "rule_ko": "결제월의 두 번째 목요일. 휴장일이면 직전 거래일로 앞당김.",
        "frequency": "monthly",
        "quarterly_months": [3, 6, 9, 12],
        "nominal": "second_thursday",
    },
    "bond_futures": {
        "name_en": "3-year / 5-year / 10-year Korea government bond futures",
        "name_ko": "3년·5년·10년 국채선물",
        "rule_en": "Third Tuesday of the quarter month (Mar, Jun, Sep, Dec). If that day is a KRX holiday, it moves to the previous trading day.",
        "rule_ko": "분기월(3·6·9·12월)의 세 번째 화요일. 휴장일이면 직전 거래일로 앞당김.",
        "frequency": "quarterly",
        "quarterly_months": [3, 6, 9, 12],
        "nominal": "third_tuesday",
    },
    "currency_futures": {
        "name_en": "USD currency futures & options (and other KRW currency futures)",
        "name_ko": "미국달러선물·옵션 등 통화선물",
        "rule_en": "Third Monday of the month. If that day is a KRX holiday, it moves to the previous trading day.",
        "rule_ko": "결제월의 세 번째 월요일. 휴장일이면 직전 거래일로 앞당김.",
        "frequency": "monthly",
        "quarterly_months": [],
        "nominal": "third_monday",
    },
    "gold_futures": {
        "name_en": "KRX gold futures (and other general commodity futures)",
        "name_ko": "금선물 등 일반상품선물",
        "rule_en": "Third Wednesday of the month. If that day is a KRX holiday, it moves to the previous trading day.",
        "rule_ko": "결제월의 세 번째 수요일. 휴장일이면 직전 거래일로 앞당김.",
        "frequency": "monthly",
        "quarterly_months": [],
        "nominal": "third_wednesday",
    },
}
