"""Korean bank account-number structure rules.

Each rule describes a published account-number structure of a Korean bank:
digit length, hyphen grouping, the position of the account-type ("subject")
code and which subject codes mean which product.

Primary sources (cross-checked 2026-12-19 KST):
- KFTC CMS participant account-number structure tables (cmsedi.or.kr, as posted
  2024-08 and later notices; table used by banks and PGs).
- Namu Wiki "계좌번호" (structure as of 2024-12-31, last edited 2026-11-06)
  summarising the KFTC structure tables bank by bank.
- NICEPAY / Hecto Financial / Toss Payments bank code tables for bank identity.

This is FORMAT-LEVEL reference data only. Check-digit algorithms differ by bank
and are not published as a single standard; they are deliberately NOT verified.
"""

from __future__ import annotations

# ----------------------------------------------------------------------------
# Product labels
# ----------------------------------------------------------------------------
PRODUCTS = {
    "checking": {"en": "Demand deposit (checking)", "ko": "보통예금", "ko_roman": "botong yegum"},
    "national_treasury": {"en": "National treasury deposit", "ko": "국고예금", "ko_roman": "gukgo yegum"},
    "savings": {"en": "Savings deposit", "ko": "저축예금", "ko_roman": "jeochuk yegum"},
    "free_savings": {"en": "Free savings deposit", "ko": "자유저축예금", "ko_roman": "jayu jeochuk"},
    "household_checking": {"en": "Household checking", "ko": "가계당좌예금", "ko_roman": "gagye dangjwa"},
    "corporate_checking": {"en": "Corporate checking", "ko": "당좌예금", "ko_roman": "dangjwa yegum"},
    "corporate_free": {"en": "Corporate free deposit", "ko": "기업자유예금", "ko_roman": "gieop jayu"},
    "virtual": {"en": "Virtual account (deposit-only)", "ko": "가상계좌", "ko_roman": "gasang gyejwa"},
    "fx": {"en": "Foreign currency deposit", "ko": "외화예금", "ko_roman": "oehwa yegum"},
    "installment": {"en": "Installment savings", "ko": "적금", "ko_roman": "jeokgeum"},
    "trust": {"en": "Trust account", "ko": "신탁계좌", "ko_roman": "sintak gyejwa"},
    "isa": {"en": "ISA (Individual Savings Account)", "ko": "ISA", "ko_roman": "ISA"},
    "housing": {"en": "Housing subscription savings", "ko": "주택청약저축", "ko_roman": "jutaek cheongyak"},
    "linkage": {"en": "Linked account", "ko": "연계계좌", "ko_roman": "yeongye gyejwa"},
    "deposit_only": {"en": "Deposit-only account", "ko": "입금전용계좌", "ko_roman": "ipgeum jeonyong"},
    "lifelong": {"en": "Lifelong / custom account", "ko": "평생계좌", "ko_roman": "pyeongsaeng gyejwa"},
    "custom": {"en": "Customer-designated account", "ko": "고객지정계좌", "ko_roman": "gogaek jijeong"},
    "regular_deposit": {"en": "Time deposit", "ko": "정기예금", "ko_roman": "jeonggi yegum"},
    "safe_box": {"en": "Safe box (pocket savings)", "ko": "저금통(세이프박스)", "ko_roman": "jeogeumtong"},
    "plus_box": {"en": "Plus Box", "ko": "플러스박스", "ko_roman": "peulleoseu bakseu"},
    "mini": {"en": "Mini account (virtual)", "ko": "mini 통장 (가상)", "ko_roman": "mini tongjang"},
    "group": {"en": "Group account (virtual)", "ko": "모임통장 (가상)", "ko_roman": "moim tongjang"},
    "tax_payment": {"en": "Tax payment (virtual)", "ko": "세금납부 (가상)", "ko_roman": "segeum napbu"},
    "moa": {"en": "Saving pot (moa)", "ko": "모으기 통장", "ko_roman": "moeugi tongjang"},
    "toss_money": {"en": "Toss Money", "ko": "토스머니", "ko_roman": "toseu meoni"},
    "serial_only": {"en": "Serial-number account (no subject code)", "ko": "일련번호식 계좌", "ko_roman": "illyeonbeonho"},
}


def _expand(spec: str, width: int) -> set[str]:
    out: set[str] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "~" in part:
            a, b = part.split("~", 1)
            for i in range(int(a), int(b) + 1):
                out.add(str(i).zfill(width))
        else:
            out.add(part.zfill(width))
    return out


def subj(width: int, **by_product: str) -> dict[str, str]:
    """Build {subject_code: product_key} from keyword specs like checking="01,02"."""
    mapping: dict[str, str] = {}
    for product, spec in by_product.items():
        for code in _expand(spec, width):
            mapping.setdefault(code, product)
    return mapping


def _rule(
    rule_id: str,
    label: str,
    label_ko: str,
    lengths: list[int],
    groups: list[int] | None,
    pattern: str,
    status: str = "current",
    subject_pos: list[int] | None = None,
    subjects: dict[str, str] | None = None,
    subjects_by_lead: dict[str, dict[str, str]] | None = None,
    alt_subjects: list[dict] | None = None,
    lead_chars: str | None = None,
    confidence: str | None = None,
    note: str = "",
    identify_base: float | None = None,
) -> dict:
    if confidence is None:
        confidence = {"current": "high", "legacy": "medium", "special": "low"}[status]
    return {
        "id": rule_id,
        "label": label,
        "label_ko": label_ko,
        "lengths": lengths,
        "groups": groups,
        "pattern": pattern,
        "status": status,
        "subject_pos": subject_pos,
        "subjects": subjects,
        "subjects_by_lead": subjects_by_lead,
        "alt_subjects": alt_subjects,  # list of {"pos":[s,e], "subjects": {...}}
        "lead_chars": lead_chars,
        "confidence": confidence,
        "note": note,
        "identify_base": identify_base,
    }


# ----------------------------------------------------------------------------
# NH Nonghyup shared subject maps (used by 011 NH Nonghyup Bank and 012 local NH)
# ----------------------------------------------------------------------------
_NH_CODE3 = subj(
    2,
    checking="01,51",
    savings="02,52",
    free_savings="12,56",
    household_checking="06",
    corporate_checking="05",
    corporate_free="17,55",
    installment="04,10,14,21,24,34,45,47,49,59,80,54,60,84,94,98",
    trust="28,31,43,46,79,81,86,87,88",
)
_NH_TRUST = subj(2, trust="28,31,43,46,79,81,86,87,88")
_NH_FX = subj(2, fx="52,54,55")
_NH_LEGACY2 = subj(
    2,
    checking="01,51",
    savings="02,52",
    free_savings="12,56",
    household_checking="06",
    corporate_checking="05",
    corporate_free="17,55",
    installment="04,10,14,21,24,34,45,47,49,59,80,54,60,84,94,98",
    trust="28,31,43,46,79,81,86,87,88",
)

_NH_RULES = [
    _rule(
        "nh_current_13",
        "Current account (13 digits, leading 3/0/4 + 2-digit subject)",
        "현행 계좌 (13자리)",
        [13],
        [3, 4, 4, 2],
        "3YY-XXXX-XXXX-CC",
        "current",
        subject_pos=[1, 3],
        subjects_by_lead={"3": _NH_CODE3, "0": _NH_TRUST, "4": _NH_FX},
        note="Leading 3 = NH Nonghyup Bank / local Nonghyup, 0 = trust, 4 = foreign currency. "
             "The last digit also hints the issuer (1,2 NH Bank; 3,4,5 local Nonghyup).",
    ),
    _rule(
        "nh_virtual_14",
        "Current virtual account (14 digits)",
        "현행 가상계좌 (14자리)",
        [14],
        [3, 4, 4, 3],
        "AYY-ZZZZ-ZZZZ-ZZC",
        "current",
        subject_pos=[1, 3],
        subjects=subj(2, virtual="64,65,66,67"),
        alt_subjects=[{"pos": [0, 3], "subjects": subj(3, virtual="790,791,792")}],
    ),
    _rule(
        "nh_old_bank_11_12",
        "Legacy NH Nonghyup Bank account (11 or 12 digits)",
        "구계좌 NH농협은행 (11/12자리)",
        [11, 12],
        None,
        "AAA(A)-YY-XXXXXX",
        "legacy",
        subject_pos=[-8, -6],
        subjects=_NH_LEGACY2,
    ),
    _rule(
        "nh_old_coop_14",
        "Legacy agricultural cooperative account (14 digits)",
        "구계좌 농업협동조합 (14자리)",
        [14],
        [6, 2, 6],
        "XXXXXX-YY-ZZZZZC",
        "legacy",
        subject_pos=[6, 8],
        subjects=_NH_LEGACY2,
    ),
]

# ----------------------------------------------------------------------------
# Per-bank rules. Keys are canonical bank codes. 012 and 030 reuse 011 and 007.
# ----------------------------------------------------------------------------
RULES: dict[str, list[dict]] = {
    "002": [
        _rule("kdb_current_14", "Current account (14 digits)", "현행 계좌 (14자리)", [14], [3, 4, 4, 3],
              "YYY-ZZZZ-ZZZC-XXX", "current", [0, 3],
              subj(3, checking="013", savings="020", free_savings="019",
                   corporate_checking="011", corporate_free="022", lifelong="010"),
              note="Subject 010 (lifelong / installment) has no check digit."),
        _rule("kdb_legacy_11", "Legacy account (11 digits)", "구계좌 (11자리)", [11], [3, 2, 6],
              "XXX-YY-ZZZZZC", "legacy", [3, 5],
              subj(2, checking="13", savings="20", free_savings="19",
                   corporate_checking="11", corporate_free="22")),
    ],
    "003": [
        _rule("ibk_current_12", "Current account (12 digits)", "현행 계좌 (12자리)", [12], [3, 2, 6, 1],
              "XXX-YY-ZZZZZZC", "current", [3, 5],
              subj(2, checking="01", savings="02,03,13", household_checking="07",
                   corporate_checking="06", corporate_free="04")),
        _rule("ibk_current_14", "Current account (14 digits, customer number)", "현행 계좌 (14자리)", [14], [3, 6, 2, 3],
              "XXX-BBBBBB-YY-ZZC", "current", [9, 11],
              subj(2, checking="01", savings="02,03,13", household_checking="07",
                   corporate_checking="06", corporate_free="04")),
        _rule("ibk_lifelong_10", "Lifelong/custom account (10 digits)", "평생계좌 (10자리)", [10], [8, 2],
              "BBBBBBBB-ZZ", "special", None, None),
        _rule("ibk_lifelong_11", "Lifelong/custom account (11 digits)", "평생계좌 (11자리)", [11], [3, 8],
              "AAA-BBBBBBBB", "special", None, None),
    ],
    "004": [
        _rule("kb_current_14", "Current account (14 digits)", "현행 계좌 (14자리)", [14], [6, 2, 6],
              "AAAAYY-ZZ-ZZZZZC", "current", [4, 6],
              subj(2, checking="01", savings="02", free_savings="21,24", household_checking="05",
                   corporate_checking="04", corporate_free="25", linkage="26",
                   housing="07", virtual="92"),
              note="Subject 92 is a deposit-only virtual account."),
        _rule("kb_old_housing_12", "Former Housing & Commercial Bank account (12 digits)", "구 한국주택은행 계좌 (12자리)",
              [12], [4, 2, 6], "XXXX-YY-ZZZZZC", "legacy", [4, 6],
              subj(2, checking="01", savings="02", free_savings="25", household_checking="06",
                   corporate_checking="18", corporate_free="37", linkage="90")),
        _rule("kb_old_housing_14", "Former Housing & Commercial Bank account (14 digits)", "구 한국주택은행 계좌 (14자리)",
              [14], [4, 2, 8], "XXXX-YY-ZZZZZZZC", "legacy", [4, 6],
              subj(2, checking="01", savings="02", free_savings="25", household_checking="06",
                   corporate_checking="18", corporate_free="37", linkage="90")),
        _rule("kb_old_kb_12", "Former KB (1963) account (12 digits)", "구 국민은행 계좌 (12자리)", [12], [3, 2, 4, 3],
              "XXX-YY-ZZZZ-ZZC", "legacy", [3, 5],
              subj(2, checking="01", savings="02", free_savings="21,24", household_checking="05",
                   corporate_checking="04", corporate_free="25", linkage="26")),
        _rule("kb_custom_11", "Customer-designated account (11 digits, starts with 9)", "고객지정계좌 (11자리)", [11], [11],
              "9XXXXXXXXXX", "special", None, None, lead_chars="9"),
        _rule("kb_lifelong_10_11", "Lifelong account (10-11 digits, starts with 0)", "평생계좌 (10~11자리)", [10, 11], None,
              "0XXXXXXXXX", "special", None, None, lead_chars="0"),
    ],
    "007": [
        _rule("suhyup_current_12", "Current account (12 digits)", "현행 계좌 (12자리)", [12], [4, 4, 4],
              "YYYZ-ZZZZ-ZZZC", "current", [0, 3],
              subj(3, checking="101,201", savings="102,202,209", free_savings="103,208",
                   household_checking="106", corporate_checking="108", corporate_free="113,114,206")),
        _rule("suhyup_virtual_14", "Virtual account (14 digits)", "가상계좌 (14자리)", [14], [3, 2, 8, 1],
              "XXX-YY-ZZZZZZZZ-C", "current", [3, 5], subj(2, virtual="40")),
        _rule("suhyup_legacy_11", "Legacy account (11 digits)", "구계좌 (11자리)", [11], [3, 2, 6],
              "XXX-YY-ZZZZZC", "legacy", [3, 5],
              subj(2, checking="01", savings="02", household_checking="06", corporate_checking="08")),
    ],
    "011": _NH_RULES,
    "012": _NH_RULES,
    "020": [
        _rule("woori_current_13", "Current account (13 digits)", "현행 계좌 (13자리)", [13], [4, 3, 6],
              "SYYY-CZZ-ZZZZZZ", "current", [1, 4],
              subj(3, checking="006", national_treasury="007", savings="002",
                   household_checking="004", corporate_checking="003", corporate_free="005"),
              note="The first digit is the short code (1 for Woori)."),
        _rule("woori_virtual_14", "Virtual account (14 digits)", "가상계좌 (14자리)", [14], [3, 6, 2, 3],
              "XXX-BBBBBC-YY-ZZC", "current", [9, 11], subj(2, virtual="18,92")),
        _rule("woori_old_commercial_11", "Former Commercial Bank of Korea account (11 digits)", "구 한국상업은행 계좌 (11자리)",
              [11], [3, 2, 6], "XXX-YY-ZZZZZC", "legacy", [3, 5],
              subj(2, checking="05", savings="06,07", free_savings="08", household_checking="02",
                   corporate_checking="01", corporate_free="04")),
        _rule("woori_old_hanil_14", "Former Hanil Bank account (14 digits)", "구 한일은행 계좌 (14자리)", [14], [3, 6, 2, 3],
              "XXX-BBBBBB-YY-ZZC", "legacy", [9, 11],
              subj(2, checking="01", national_treasury="15", savings="02", free_savings="12",
                   household_checking="04", corporate_checking="03", corporate_free="13")),
        _rule("woori_old_peace_12", "Former Peace Bank account (12 digits)", "구 평화은행 계좌 (12자리)", [12], [3, 2, 7],
              "XXX-YY-ZZZZZZC", "legacy", [3, 5],
              subj(2, checking="01", savings="21", free_savings="24", household_checking="05",
                   corporate_checking="04", corporate_free="25", linkage="09")),
    ],
    "023": [
        _rule("sc_current_11", "Current account (11 digits)", "현행 계좌 (11자리)", [11], [3, 2, 5, 1],
              "XXX-YY-ZZZZZC", "current", [3, 5],
              subj(2, checking="10", savings="20", household_checking="30", fx="85")),
        _rule("sc_virtual_14", "Virtual account (14 digits)", "가상계좌 (14자리)", [14], [3, 2, 8, 1],
              "XXX-YY-ZZZZZZZZC", "current", [3, 5], subj(2, virtual="15,16")),
    ],
    "027": [
        _rule("citi_current_13", "Current account (13 digits)", "현행 계좌 (13자리)", [13], [3, 5, 3, 2],
              "XXX-ZZZZZ-YYC-ZZ", "current", [8, 10],
              subj(2, checking="01,11,21,25,31,42,51,71,81", national_treasury="23",
                   savings="05,06,15,26,29", free_savings="07,27,55", household_checking="99",
                   corporate_checking="03,13,33,41,43,53,63", corporate_free="24")),
        _rule("citi_corp_12", "Current corporate account (12 digits)", "현행 기업계좌 (12자리)", [12], [1, 6, 3, 2],
              "T-BBBBBB-CYY-ZZ", "current", [8, 10],
              subj(2, checking="01,11,21,25,31,42,51,71,81", national_treasury="23",
                   savings="05,06,15,26,29", free_savings="07,27,55", household_checking="99",
                   corporate_checking="03,13,33,41,43,53,63", corporate_free="24"),
              identify_base=0.72),
        _rule("citi_old_hanmi_11", "Former Hanmi Bank account (11 digits)", "구 한미은행 계좌 (11자리)", [11], [3, 5, 3],
              "XXX-ZZZZZ-YYC", "legacy", [8, 10],
              subj(2, checking="01,11,21,25,31,42,51,71,81", national_treasury="23",
                   savings="05,06,15,26,29", free_savings="07,27,55", household_checking="99",
                   corporate_checking="03,13,33,41,43,53,63", corporate_free="24")),
        _rule("citi_old_10", "Former Citibank account (10 digits)", "구 씨티은행 계좌 (10자리)", [10], None,
              "XX-YY-ZZZZZC / Y-ZZZZZZ-ZZC", "legacy", [4, 6],
              subj(2, checking="20,21,32,34,36,37,38,42,46,70,71,73,74,75,76,77,78,80,81,83,84,85,86,87,88,91,92,93,94,95,96,99",
                   savings="30,33,35,41,43,44,45,50,51,52,53,54,55,56,57,58,63,64",
                   free_savings="60,61,62,65,66,67,68,69", household_checking="40,48",
                   corporate_checking="00,01,02,03,04,05,06,07,08,09,10,11,12,13,14,15,16,17,18,19",
                   corporate_free="59"),
              identify_base=0.4),
    ],
    "031": [
        _rule("im_current_12", "Current account (12 digits)", "현행 계좌 (12자리)", [12], [3, 2, 6, 1],
              "YYY-ZZ-ZZZZZZ-C", "current", [0, 3],
              subj(3, checking="005,091,092,093,094,096,505", savings="006,007,508",
                   free_savings="008,013,014", household_checking="502", corporate_checking="001,501",
                   corporate_free="004,504", installment="020,021,025,027,028,519,520,521,524,525,527,528",
                   housing="506", virtual="937", trust="019")),
        _rule("im_legacy_13", "Legacy account (13 digits)", "구계좌 (13자리)", [13], [3, 2, 6, 2],
              "YYY-ZZ-ZZZZZZ-ZZ", "legacy", [0, 3],
              subj(3, checking="005,091,092,093,094,096,505", savings="006,007,508", free_savings="008,013,014",
                   household_checking="502", corporate_checking="001,501", corporate_free="004,504",
                   installment="020,021,025,027,028,519,520,521,524,525,527,528", virtual="937")),
        _rule("im_legacy_11", "Legacy account (11 digits)", "구계좌 (11자리)", [11], [3, 2, 6],
              "XXX-YY-ZZZZZZ", "legacy", [3, 5],
              subj(2, checking="05,91,92,93,94,96", savings="06,07", free_savings="08",
                   household_checking="02", corporate_checking="01", corporate_free="04",
                   installment="19,20,21,25,27,28")),
        _rule("im_legacy_12_branch", "Legacy account (12 digits, branch first)", "구계좌 (12자리)", [12], [3, 2, 6, 1],
              "XXX-YY-ZZZZZZ-C", "legacy", [3, 5],
              subj(2, checking="05,91,92,93,94,96", savings="06,07", free_savings="08",
                   household_checking="02", corporate_checking="01", corporate_free="04")),
        _rule("im_legacy_14", "Legacy account (14 digits)", "구계좌 (14자리)", [14], [3, 2, 6, 3],
              "XXX-YY-ZZZZZZ-ZZZ", "legacy", [3, 5],
              subj(2, checking="05,06,07,08,02,01,04,13,14")),
        _rule("im_serial_7_11", "Serial-number-only account (7-11 digits)", "일련번호식 계좌 (7~11자리)",
              [7, 8, 9, 10, 11], None, "Z...", "legacy", None, None, confidence="low"),
    ],
    "032": [
        _rule("busan_current_13", "Current account (13 digits)", "현행 계좌 (13자리)", [13], [3, 4, 4, 2],
              "YYY-ZZZZ-ZZZZ-ZC", "current", [0, 3],
              subj(3, checking="101", savings="102", free_savings="112", household_checking="103",
                   corporate_checking="109", corporate_free="113")),
        _rule("busan_legacy_12", "Legacy account (12 digits)", "구계좌 (12자리)", [12], [3, 2, 7],
              "XXX-YY-ZZZZZZC", "legacy", [3, 5],
              subj(2, checking="01", savings="02", free_savings="12", household_checking="03",
                   corporate_checking="09", corporate_free="13", housing="11")),
    ],
    "034": [
        _rule("gwangju_current_13", "Current account (13 digits)", "현행 계좌 (13자리)", [13], [4, 3, 5, 1],
              "ZYYY-ZZZ-ZZZZZC", "current", [1, 4],
              subj(3, checking="107,108", national_treasury="109", savings="121,123,124",
                   free_savings="122", household_checking="103", corporate_checking="101",
                   corporate_free="127", isa="716")),
        _rule("gwangju_legacy_12", "Legacy account (12 digits)", "구계좌 (12자리)", [12], [3, 3, 5, 1],
              "XXX-YYY-ZZZZZC", "legacy", [0, 3],
              subj(3, checking="107,109", savings="121", household_checking="103",
                   corporate_checking="101", corporate_free="127")),
    ],
    "035": [
        _rule("jeju_current_12", "Current account (12 digits)", "현행 계좌 (12자리)", [12], [3, 3, 5, 1],
              "YYY-ZZZ-ZZZZZC", "current", [0, 3],
              subj(3, checking="700~706", savings="770~779", free_savings="769",
                   household_checking="711,712", corporate_checking="713,714",
                   corporate_free="707~709")),
        _rule("jeju_legacy_10", "Legacy account (10 digits)", "구계좌 (10자리)", [10], [2, 2, 5, 1],
              "XX-YY-ZZZZZC", "legacy", [2, 4],
              subj(2, checking="01", savings="02", free_savings="03", household_checking="04",
                   corporate_checking="05", corporate_free="13")),
    ],
    "045": [
        _rule("mg_current_13", "Current account (13 digits, starts with 9)", "현행 계좌 (13자리)", [13], [4, 4, 4, 1],
              "9YYY-ZZZZ-ZZZZ-C", "current", [1, 4], lead_chars="9",
              subjects=subj(3, checking="002,003,004,072,090,091,092,093", corporate_free="005",
                            deposit_only="200,202,205,207,208,209,210,212")),
        _rule("mg_old_13", "Legacy account (13 digits, branch first)", "구계좌 (13자리)", [13], [4, 2, 6, 1],
              "XXXX-YY-ZZZZZZ-C", "legacy", [4, 6],
              subj(2, checking="09,10,13", virtual="37")),
        _rule("mg_old_14", "Legacy account (14 digits)", "구계좌 (14자리)", [14], [4, 3, 6, 1],
              "XXXX-YYY-ZZZZZZ-C", "legacy", [4, 7], subj(3, checking="801~810,851~860")),
    ],
    "048": [
        _rule("cu_current_12", "Current account (12 digits)", "현행 계좌 (12자리)", [12], [3, 3, 5, 1],
              "YYY-ZZZ-ZZZZZC", "current", [0, 3],
              subj(3, checking="131,132,134,731,137,138,142,144,145", virtual="910",
                   deposit_only="110,177", free_savings="133,136", corporate_free="135",
                   installment="170,171,172,173,174,178,185,186")),
        _rule("cu_short_10", "Current account without subject code (10 digits)", "현행 계좌 (10자리)", [10], [3, 3, 4],
              "XXX-XXX-ZZZZ", "current", None, None, note="Post-2009-01-12 system; no subject code in the number."),
        _rule("cu_short_11", "Current account without subject code (11 digits)", "현행 계좌 (11자리)", [11], [3, 4, 4],
              "XXX-XXXX-ZZZZ", "current", None, None),
        _rule("cu_old_13", "Legacy account (13 digits)", "구계좌 (13자리)", [13], [5, 2, 5, 1],
              "XXXXX-YY-ZZZZZ-C", "legacy", [5, 7], subj(2, checking="12,13")),
    ],
    "050": [
        _rule("sb_current_14", "Current account (14 digits)", "현행 계좌 (14자리)", [14], [3, 2, 2, 6, 1],
              "WWW-XX-YY-ZZZZZZC", "current", [5, 7],
              subj(2, checking="13", savings="21", free_savings="22", corporate_free="23"),
              note="Group code 050; the first 3 digits identify the individual savings bank."),
        _rule("sb_legacy_11", "Legacy account (11 digits)", "구계좌 (11자리)", [11], [3, 2, 2, 3, 1],
              "WWW-XX-YY-ZZZC", "legacy", [5, 7],
              subj(2, checking="13", savings="21", free_savings="22", corporate_free="23")),
    ],
    "064": [
        _rule("forest_13", "Current account (13 digits)", "현행 계좌 (13자리)", [13], [5, 2, 6],
              "ZZZZZ-YY-ZZZZZZ", "current", [5, 7],
              subj(2, checking="21", savings="22,30", free_savings="27", corporate_free="32")),
        _rule("forest_12", "Current account (12 digits)", "현행 계좌 (12자리)", [12], [3, 2, 6, 1],
              "XXX-YY-ZZZZZZC", "current", [3, 5],
              subj(2, checking="11", savings="12,13", free_savings="14", corporate_free="15")),
        _rule("forest_legacy_11", "Legacy account (11 digits)", "구계좌 (11자리)", [11], [3, 2, 5, 1],
              "XXX-YY-ZZZZZC", "legacy", [3, 5],
              subj(2, checking="11", savings="12,13", free_savings="14", corporate_free="15")),
    ],
    "071": [
        _rule("post_current_14", "Current account (14 digits)", "현행 계좌 (14자리)", [14], [6, 2, 6],
              "XXXXXX-YY-ZZZZZC", "current", [6, 8],
              subj(2, checking="01,97", national_treasury="03", savings="02,52,05,31,32,33,49,80~88,40~48",
                   free_savings="06")),
        _rule("post_current_13", "Current account (13 digits, 2023 system)", "현행 계좌 (13자리)", [13], [6, 7],
              "XXXXXX-ZZZZZZC", "current", None, None,
              note="Introduced 2023-05-03; no subject code."),
        _rule("post_virtual_13", "Virtual account (13 digits, 8/9 prefix)", "가상계좌 (13자리)", [13], [1, 12],
              "N-ZZZZZZZZZZC", "current", None, None, lead_chars="89"),
        _rule("post_current_12", "Current account (12 digits, 2023 system)", "현행 계좌 (12자리)", [12], [3, 9],
              "YYY-ZZZZZZZZC", "current", [0, 3],
              subj(3, checking="100,530", national_treasury="190", savings="110,120")),
    ],
    "081": [
        _rule("hana_current_14", "Current account (14 digits)", "현행 계좌 (14자리)", [14], [3, 6, 5],
              "XXX-ZZZZZZ-ZZCYY", "current", [12, 14],
              subj(2, checking="05", savings="07", free_savings="08", household_checking="02",
                   corporate_checking="01", corporate_free="04", linkage="94", virtual="37",
                   fx="32,38", isa="60")),
        _rule("hana_old_keb_11", "Former Korea Exchange Bank account (11 digits)", "구 외환은행 계좌 (11자리)",
              [11], [3, 2, 5, 1], "XXX-YY-ZZZZZ-C", "legacy", [3, 5],
              subj(2, checking="13,33", savings="18,38", free_savings="19,39", household_checking="26",
                   corporate_checking="11", corporate_free="22", installment="15,23,24,29",
                   trust="70,73,74,75,77")),
        _rule("hana_old_keb_12", "Former Korea Exchange Bank account (12 digits)", "구 외환은행 계좌 (12자리)",
              [12], [3, 6, 3], "YYY-ZZZZZZ-ZZC", "legacy", [0, 3],
              subj(3, checking="611", national_treasury="610", savings="620", household_checking="600",
                   corporate_checking="601", corporate_free="630", linkage="621,631",
                   installment="810,811,817,818,814,815", trust="700,703,704,705,707,710~716")),
    ],
    "088": [
        _rule("shinhan_current_12", "Current account (12 digits)", "현행 계좌 (12자리)", [12], [3, 3, 6],
              "YYY-ZZZ-ZZZZZC", "current", [0, 3],
              subj(3, checking="100~109,160,161", savings="110~139", household_checking="155~159",
                   corporate_checking="150~154", corporate_free="140~149", fx="180",
                   trust="268,269,298", virtual="560,561,562")),
        _rule("shinhan_virtual_14", "Virtual account (14 digits)", "가상계좌 (14자리)", [14], [3, 3, 7, 1],
              "YYY-TTT-ZZZZZZZC", "current", [0, 3], subj(3, virtual="560,561,562")),
        _rule("shinhan_old_11", "Former Shinhan / Chohung Bank account (11 digits)", "구 신한/조흥은행 계좌 (11자리)",
              [11], [3, 2, 6], "XXX-YY-ZZZZZC", "legacy", [3, 5],
              subj(2, checking="01,09,61", savings="02,11,13,04,05,06,08", free_savings="12",
                   household_checking="03,02", corporate_checking="04,07", corporate_free="05,03")),
        _rule("shinhan_old_choheung_virtual_13", "Former Chohung Bank virtual account (13 digits)",
              "구 조흥은행 가상계좌 (13자리)", [13], [3, 2, 8], "XXX-YY-ZZZZZZZC", "legacy", [3, 5],
              subj(2, virtual="81,82")),
        _rule("shinhan_old_virtual_14", "Former Shinhan Bank virtual account (14 digits)", "구 신한은행 가상계좌 (14자리)",
              [14], [3, 3, 7, 1], "XXX-YYY-ZZZZZZZ-C", "legacy", [0, 3], subj(3, virtual="901")),
        _rule("shinhan_lifelong_10_14", "Lifelong account (10-14 digits, starts with 0)", "평생계좌 (10~14자리)",
              [10, 11, 12, 13, 14], None, "0XXXXXXXXX", "special", None, None, lead_chars="0"),
    ],
    "089": [
        _rule("kbank_current_12", "Current account (12 digits)", "현행 계좌 (12자리)", [12], [4, 4, 4],
              "YYYY-ZZZZ-ZZZZ", "current", [0, 4],
              subj(4, checking="1001,1002", plus_box="1005", installment="1102"),
              note="1001 = checking accounts opened before the 'life' passbook, 1002 = checking, 1005 = Plus Box, 1102 = installment."),
        _rule("kbank_deposit_only_10", "Non-face-to-face deposit-only account (10 digits, starts with 9)",
              "비대면 입금전용계좌 (10자리)", [10], [1, 9], "9-ZZZZZZZZZ", "special", None, None, lead_chars="9"),
    ],
    "090": [
        _rule("kakao_current_13", "Current account (13 digits)", "현행 계좌 (13자리)", [13], [4, 2, 7],
              "TYYY-ZZ-ZZZZZZZ", "current", [0, 4],
              subj(4, checking="3333", regular_deposit="3388", installment="3355", safe_box="3310",
                   mini="7777", group="7979", tax_payment="9101")),
    ],
    "092": [
        _rule("toss_current_12", "Current account (12 digits)", "현행 계좌 (12자리)", [12], [4, 4, 4],
              "YYYZ-ZZZZ-ZZZC", "current", [0, 3],
              subj(3, checking="100", moa="106", regular_deposit="200", installment="300",
                   corporate_free="150", fx="700", toss_money="190")),
    ],
}

# Banks whose account structure is shared with another canonical code.
RULE_ALIASES = {"012": "011", "030": "007"}


def rules_for(bank_code: str) -> list[dict]:
    code = RULE_ALIASES.get(bank_code, bank_code)
    return RULES.get(code, [])


def has_specific_rules(bank_code: str) -> bool:
    return bool(rules_for(bank_code))
