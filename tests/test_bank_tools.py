"""Tests for Korean bank reference, account validation/identification and SWIFT tools."""

from __future__ import annotations

import pytest

from korea_finance_toolkit import tools as T
from korea_finance_toolkit.data_banks import BANKS, DATA_AS_OF

EXPECTED_TOOLS = [
    "get_korea_finance_toolkit_info",
    "list_korean_banks",
    "resolve_korean_bank",
    "get_korean_bank_account_formats",
    "validate_korean_account",
    "identify_korean_bank",
    "lookup_korean_swift",
    "check_krx_trading_day",
    "get_krx_holidays",
    "get_krx_trading_calendar",
    "count_krx_trading_days",
    "add_krx_trading_days",
    "get_krx_settlement_date",
    "get_krx_derivatives_expiry",
]


def test_tool_registry_names_and_count():
    names = [fn.__name__ for fn in T.TOOLS]
    assert names == EXPECTED_TOOLS
    assert len(names) == 14
    for fn in T.TOOLS:
        assert fn.__doc__, f"{fn.__name__} needs a docstring (it becomes the MCP tool description)"


class TestListBanks:
    def test_lists_active_institutions(self):
        r = T.list_korean_banks()
        assert r["ok"] is True
        assert r["count"] == len(r["banks"])
        assert r["count"] >= 40
        codes = {b["code"] for b in r["banks"]}
        for code in ("004", "088", "090", "089", "092", "011", "020"):
            assert code in codes
        assert r["data_as_of"] == DATA_AS_OF
        kb = next(b for b in r["banks"] if b["code"] == "004")
        assert kb["name_en"] == "KB Kookmin Bank"
        assert kb["name_ko"] == "KB국민은행"
        assert kb["swift_bic"] == "CZNBKRSE"
        assert kb["swift_bic_11"] == "CZNBKRSEXXX"

    def test_type_filter(self):
        r = T.list_korean_banks(bank_type="internet")
        assert r["ok"] is True
        assert {b["code"] for b in r["banks"]} >= {"089", "090", "092"}
        assert all(b["type"] == "internet" for b in r["banks"])

    def test_query_filter_korean_and_english(self):
        for q in ("국민", "kookmin", "KB"):
            r = T.list_korean_banks(query=q)
            assert r["ok"] is True
            assert any(b["code"] == "004" for b in r["banks"]), q

    def test_include_inactive_returns_more_or_equal(self):
        active = T.list_korean_banks()
        all_b = T.list_korean_banks(include_inactive=True)
        assert all_b["count"] >= active["count"]
        assert all_b["count"] == len(BANKS)

    def test_invalid_type_is_structured_error(self):
        r = T.list_korean_banks(bank_type="nope")
        assert r["ok"] is False
        assert r["error"]["code"] == "invalid_bank_type"
        assert "valid_types" in r["error"]["details"]
        assert "hint" in r


class TestResolveBank:
    @pytest.mark.parametrize(
        "query,code,kind",
        [
            ("004", "004", "code"),
            ("006", "004", "legacy_code"),  # former Housing & Commercial Bank code
            ("KB", "004", "name"),
            ("KB국민은행", "004", "name"),
            ("CZNBKRSE", "004", "swift_bic"),
            ("CZNBKRSEXXX", "004", "swift_bic"),
            ("신한", "088", "name"),
            ("카카오뱅크", "090", "name"),
            ("KakaoBank", "090", "name"),
            ("토스뱅크", "092", "name"),
            ("케이뱅크", "089", "name"),
            ("우리은행", "020", "name"),
            ("하나은행", "081", "name"),
            ("농협은행", "011", "name"),
        ],
    )
    def test_resolve_known_identifiers(self, query, code, kind):
        r = T.resolve_korean_bank(query)
        assert r["ok"] is True
        assert r["resolved"] is True and r["unique"] is True
        assert r["bank"]["code"] == code
        assert r["match_type"] == kind

    def test_partial_name_is_ambiguous_not_guessed(self):
        r = T.resolve_korean_bank("은행")
        assert r["ok"] is True
        assert r["resolved"] is False
        assert r["unique"] is False
        assert r["bank"] is None
        assert len(r["candidates"]) > 1

    def test_unknown_bank_returns_structured_error_with_hint(self):
        r = T.resolve_korean_bank("없는은행XYZ")
        assert r["ok"] is False
        assert r["error"]["code"] == "unknown_bank"
        assert "004" in r["hint"]

    def test_empty_query(self):
        r = T.resolve_korean_bank("   ")
        assert r["ok"] is False
        assert r["error"]["code"] == "empty_bank"


class TestAccountFormats:
    def test_shinhan_formats(self):
        r = T.get_korean_bank_account_formats("신한")
        assert r["ok"] is True
        assert r["bank"]["code"] == "088"
        assert r["bank_specific_rules"] is True
        ids = [f["id"] for f in r["formats"]]
        assert "shinhan_current_12" in ids
        assert r["count"] == len(r["formats"])
        fmt = next(f for f in r["formats"] if f["id"] == "shinhan_current_12")
        assert fmt["lengths"] == [12]
        assert fmt["hyphen_groups"] == [3, 3, 6]
        assert fmt["pattern"] == "YYY-ZZZ-ZZZZZC"

    def test_kakao_format(self):
        r = T.get_korean_bank_account_formats("카카오뱅크")
        assert r["ok"] is True
        assert [f["id"] for f in r["formats"]] == ["kakao_current_13"]

    def test_bank_without_specific_rules(self):
        r = T.get_korean_bank_account_formats("103")  # SBI Savings Bank
        assert r["ok"] is True
        assert r["bank_specific_rules"] is False
        assert r["formats"] == []

    def test_unknown_bank(self):
        r = T.get_korean_bank_account_formats("NOPE-BANK")
        assert r["ok"] is False
        assert r["error"]["code"] == "unknown_bank"


class TestValidateAccount:
    @pytest.mark.parametrize(
        "bank,account,rule,product_key,subject",
        [
            ("004", "1234-01-12345678", "kb_current_14", "checking", "01"),
            ("국민은행", "12340112345678", "kb_current_14", "checking", "01"),
            ("신한", "110-123-456789", "shinhan_current_12", "savings", "110"),
            ("카카오뱅크", "3333-01-1234567", "kakao_current_13", "checking", "3333"),
            ("토스뱅크", "1000-1234-5678", "toss_current_12", "checking", "100"),
            ("케이뱅크", "1002-1234-5678", "kbank_current_12", "checking", "1002"),
            ("우리은행", "1002-123-456789", "woori_current_13", "savings", "002"),
        ],
    )
    def test_valid_accounts(self, bank, account, rule, product_key, subject):
        r = T.validate_korean_account(bank, account)
        assert r["ok"] is True
        assert r["valid_format"] is True, r
        assert r["matched_format"]["id"] == rule
        assert r["subject_code"] == subject
        assert r["product"] is not None
        assert r["confidence"] in ("high", "medium")
        assert r["data_as_of"] == DATA_AS_OF
        assert "does NOT verify" in r["disclaimer"]
        # masked form never exposes the full number
        assert r["account"]["digits"] == r["account"]["digits"]
        assert "*" in r["account"]["masked"]

    def test_normalizes_hyphenation(self):
        r = T.validate_korean_account("카카오뱅크", "3333011234567")
        assert r["ok"] is True and r["valid_format"] is True
        assert r["normalized"] == "3333-01-1234567"

    def test_wrong_length(self):
        r = T.validate_korean_account("카카오뱅크", "3333-01-12345")
        assert r["ok"] is True
        assert r["valid_format"] is False
        assert r["confidence"] == "none"
        assert r["reasons"][0]["code"] == "length_mismatch"
        assert 13 in r["reasons"][0]["expected_lengths"]
        assert r["supported_formats"]

    def test_unrecognized_subject_code(self):
        r = T.validate_korean_account("카카오뱅크", "9999-01-1234567")
        assert r["ok"] is True
        assert r["valid_format"] is False
        assert r["reasons"][0]["code"] == "unrecognized_subject_code"

    def test_non_digits_rejected(self):
        r = T.validate_korean_account("신한", "110-abc-456789")
        assert r["ok"] is False
        assert r["error"]["code"] == "invalid_characters"
        assert "hint" in r

    def test_empty_account(self):
        r = T.validate_korean_account("신한", "   ")
        assert r["ok"] is False
        assert r["error"]["code"] == "empty_account"

    def test_too_long_account(self):
        r = T.validate_korean_account("신한", "1" * 65)
        assert r["ok"] is False
        assert r["error"]["code"] == "account_too_long"

    def test_general_fallback_for_bank_without_rules(self):
        ok = T.validate_korean_account("103", "1234567")
        assert ok["ok"] is True and ok["valid_format"] is True
        assert ok["bank_specific_rules"] is False
        assert ok["confidence"] == "low"
        bad = T.validate_korean_account("103", "123")
        assert bad["ok"] is True and bad["valid_format"] is False
        assert bad["reasons"][0]["code"] == "length_out_of_range"


class TestIdentifyBank:
    def test_kakao_account_identified_confidently(self):
        r = T.identify_korean_bank("3333-01-1234567")
        assert r["ok"] is True
        assert r["confident"] is True
        assert r["best_guess"]["code"] == "090"
        assert r["candidates"][0]["bank"]["code"] == "090"
        assert r["candidates"][0]["level"] == "strong"

    def test_woori_account(self):
        r = T.identify_korean_bank("1002-123-456789")
        assert r["ok"] is True
        assert r["best_guess"]["code"] == "020"

    def test_ambiguous_account_is_not_forced(self):
        r = T.identify_korean_bank("110-123-456789")
        assert r["ok"] is True
        assert r["confident"] is False
        assert r["best_guess"] is None
        assert len(r["candidates"]) >= 2
        assert "Multiple banks" in r["message"]

    def test_no_match_returns_candidates_empty(self):
        r = T.identify_korean_bank("123")
        assert r["ok"] is True
        assert r["candidates"] == []
        assert r["confident"] is False

    def test_identify_invalid_chars(self):
        r = T.identify_korean_bank("abc")
        assert r["ok"] is False
        assert r["error"]["code"] == "invalid_characters"


class TestSwiftLookup:
    @pytest.mark.parametrize(
        "bic,code,kind",
        [
            ("CZNBKRSE", "004", "head_office"),
            ("cznbkrse", "004", "head_office"),
            ("CZNBKRSEXXX", "004", "head_office"),
            ("CZNBKRSE01X", "004", "head_office_with_branch_code"),
            ("SHBKKRSE", "088", "head_office"),
        ],
    )
    def test_known_korean_bics(self, bic, code, kind):
        r = T.lookup_korean_swift(bic)
        assert r["ok"] is True
        assert r["valid_format"] is True
        assert r["is_korea"] is True
        assert r["known_institution"] is True
        assert r["match_type"] == kind
        assert r["bank"]["code"] == code

    def test_non_korean_bic(self):
        r = T.lookup_korean_swift("DEUTDEFF")
        assert r["ok"] is True
        assert r["is_korea"] is False
        assert r["known_institution"] is False
        assert r["match_type"] == "non_korean"
        assert "not" in r["note"].lower()

    def test_unknown_korean_bic(self):
        r = T.lookup_korean_swift("ZZZZKRSE")
        assert r["ok"] is True
        assert r["valid_format"] is True
        assert r["known_institution"] is False
        assert r["match_type"] == "unknown_institution"

    @pytest.mark.parametrize("bad", ["ABC", "12345678", "CZNBKRS", "CZNBKRSEXX"])
    def test_invalid_bic_format(self, bad):
        r = T.lookup_korean_swift(bad)
        assert r["ok"] is False
        assert r["error"]["code"] == "invalid_bic_format"
        assert "hint" in r

    def test_empty_bic(self):
        r = T.lookup_korean_swift(" ")
        assert r["ok"] is False
        assert r["error"]["code"] == "empty_bic"


class TestInfoAndErrorContract:
    def test_info_tool(self):
        r = T.get_korea_finance_toolkit_info()
        assert r["ok"] is True
        assert r["name"] == "korea-finance-toolkit"
        assert r["coverage"]["banks"] == len(BANKS)
        assert r["coverage"]["banks_with_account_rules"] >= 24
        assert r["coverage"]["krx_years"] == [2024, 2025, 2026, 2027]
        assert r["data_as_of"]["krx_calendar"] == "2026-12-19"
        assert len(r["limitations"]) >= 4
        assert len(r["sources"]) >= 5

    def test_all_bank_results_have_data_as_of(self):
        for r in (
            T.list_korean_banks(),
            T.resolve_korean_bank("004"),
            T.get_korean_bank_account_formats("004"),
            T.validate_korean_account("004", "1234-01-12345678"),
            T.identify_korean_bank("3333-01-1234567"),
            T.lookup_korean_swift("CZNBKRSE"),
        ):
            assert r["ok"] is True
            assert r["data_as_of"] == "2026-12-19"

    def test_tools_never_raise_on_weird_input(self):
        # Strings with odd characters / huge input still return structured JSON, never exceptions.
        for r in (
            T.validate_korean_account("!!", "###"),
            T.identify_korean_bank("-"),
            T.lookup_korean_swift("한글"),
            T.resolve_korean_bank("004\n"),
        ):
            assert isinstance(r, dict) and "ok" in r
