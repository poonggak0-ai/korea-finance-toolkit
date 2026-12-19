"""Validation and identification engine for Korean bank codes and account numbers."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from .account_rules import PRODUCTS, rules_for
from .data_banks import BANK_TYPES, BANKS, BANKS_BY_CODE, DATA_AS_OF

DISCLAIMER_FORMAT = (
    "Format validation only. This tool checks the number against published Korean account-number "
    "structures; it does NOT verify that the account exists, is open, or belongs to any holder, "
    "and it does not verify bank check digits."
)
DISCLAIMER_IDENTIFY = (
    "Bank identification is a heuristic based on published account-number structures and can be "
    "wrong (legacy formats and coincidental subject codes). Confirm with the account holder or bank."
)


class EngineError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, details: Any = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details


# ----------------------------------------------------------------------------
# Normalisation helpers
# ----------------------------------------------------------------------------
_PUNCT_RE = re.compile(r"[\s\-_.,/()\[\]{}'\"·ㆍ]+")


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", str(text)).strip().lower()
    return _PUNCT_RE.sub("", text)


def _bank_public(b: dict) -> dict:
    out = {
        "code": b["code"],
        "name_en": b["name_en"],
        "name_ko": b["name_ko"],
        "short_name": b["short_name"],
        "swift_bic": b["swift_bic"],
        "swift_bic_11": (b["swift_bic"] + "XXX") if b["swift_bic"] else None,
        "type": b["type"],
        "type_label": BANK_TYPES.get(b["type"], b["type"]),
        "legacy_codes": b["legacy_codes"],
        "active": b["active"],
    }
    if b.get("swift_bic_note"):
        out["swift_bic_note"] = b["swift_bic_note"]
    if b.get("notes"):
        out["notes"] = b["notes"]
    return out


def list_banks(bank_type: str | None = None, q: str | None = None, include_inactive: bool = False) -> list[dict]:
    items = list(BANKS)
    if not include_inactive:
        items = [b for b in items if b["active"]]
    if bank_type:
        t = bank_type.strip().lower()
        if t not in BANK_TYPES:
            raise EngineError(
                "invalid_bank_type",
                f"Unknown bank type '{bank_type}'. Valid types: {', '.join(sorted(BANK_TYPES))}.",
                400,
                {"valid_types": sorted(BANK_TYPES)},
            )
        items = [b for b in items if b["type"] == t]
    if q:
        nq = _norm(q)
        if not nq:
            raise EngineError("invalid_query", "Query parameter 'q' is empty after normalisation.", 400)
        matched = []
        for b in items:
            hay = [_norm(b["code"]), _norm(b["name_ko"]), _norm(b["name_en"]), _norm(b["short_name"])]
            hay += [_norm(a) for a in b["aliases"]] + [_norm(c) for c in b["legacy_codes"]]
            if b["swift_bic"]:
                hay.append(b["swift_bic"].lower())
            if any(nq in h for h in hay):
                matched.append(b)
        items = matched
    return [_bank_public(b) for b in items]


def _match_bank_candidates(query: str) -> list[dict]:
    """Return scored candidate matches for a free-text bank identifier."""
    raw = str(query).strip()
    if not raw:
        raise EngineError("empty_bank", "Bank identifier is required (code, name or SWIFT/BIC).", 400)
    nq = _norm(raw)
    up = raw.upper().replace(" ", "")
    bic_core = up[:8] if len(up) in (8, 11) else None

    scored: dict[str, tuple[int, str]] = {}

    def put(b: dict, score: int, kind: str) -> None:
        prev = scored.get(b["code"])
        if prev is None or score > prev[0]:
            scored[b["code"]] = (score, kind)

    for b in BANKS:
        if nq == b["code"]:
            put(b, 100, "code")
        elif nq in b["legacy_codes"]:
            put(b, 85, "legacy_code")
        if bic_core and b["swift_bic"] and bic_core == b["swift_bic"].upper():
            put(b, 98 if len(up) == 8 else 95, "swift_bic")
        names = [_norm(b["name_ko"]), _norm(b["name_en"]), _norm(b["short_name"])] + [_norm(a) for a in b["aliases"]]
        if nq in names:
            put(b, 90, "name")
        elif len(nq) >= 2 and any(nq in n for n in names):
            put(b, 60, "partial_name")
        elif len(nq) >= 2 and any(n.startswith(nq) for n in names):
            put(b, 55, "partial_name")

    out = []
    for code, (score, kind) in scored.items():
        b = BANKS_BY_CODE[code]
        out.append({"bank": b, "score": score, "match_type": kind, "active": b["active"]})
    out.sort(key=lambda x: (-x["score"], not x["active"], x["bank"]["code"]))
    return out


def resolve_bank(query: str) -> dict:
    """Resolve exactly one bank or raise EngineError."""
    cands = _match_bank_candidates(query)
    if not cands:
        raise EngineError(
            "unknown_bank",
            f"No Korean financial institution matches '{query}'.",
            404,
            {"query": query, "hint": "Use a 3-digit bank code (e.g. 004), a name (KB, 국민은행, Shinhan) or a SWIFT/BIC (CZNBKRSE)."},
        )
    top = cands[0]
    # Ambiguous partial matches (e.g. "은행") are rejected unless one candidate clearly wins.
    if top["match_type"] == "partial_name":
        same = [c for c in cands if c["score"] == top["score"]]
        if len(same) > 1:
            raise EngineError(
                "ambiguous_bank",
                f"'{query}' matches more than one institution; use a code or a fuller name.",
                400,
                {"candidates": [{"code": c["bank"]["code"], "name_en": c["bank"]["name_en"], "name_ko": c["bank"]["name_ko"]} for c in same[:10]]},
            )
    return {"bank": top["bank"], "match_type": top["match_type"], "score": top["score"], "candidates": cands[:5]}


def resolve_response(query: str) -> dict:
    cands = _match_bank_candidates(query)
    if not cands:
        raise EngineError(
            "unknown_bank",
            f"No Korean financial institution matches '{query}'.",
            404,
            {"query": query, "hint": "Try a 3-digit code (004), name (KB, 국민은행) or SWIFT/BIC (CZNBKRSE)."},
        )
    top = cands[0]
    unique = top["match_type"] != "partial_name" or len([c for c in cands if c["score"] == top["score"]]) == 1
    if not unique:
        return {
            "query": query,
            "resolved": False,
            "match_type": "partial_name",
            "score": top["score"],
            "unique": False,
            "bank": None,
            "candidates": [
                {"bank": _bank_public(c["bank"]), "score": c["score"], "match_type": c["match_type"]} for c in cands[:10]
            ],
        }
    return {
        "query": query,
        "resolved": True,
        "match_type": top["match_type"],
        "score": top["score"],
        "unique": True,
        "bank": _bank_public(top["bank"]),
        "candidates": [
            {"bank": _bank_public(c["bank"]), "score": c["score"], "match_type": c["match_type"]} for c in cands[:5]
        ],
    }


# ----------------------------------------------------------------------------
# Account numbers
# ----------------------------------------------------------------------------
_ACCOUNT_ALLOWED = re.compile(r"^[0-9\-\s]+$")


def extract_digits(account: str) -> str:
    if account is None:
        raise EngineError("empty_account", "Account number is required.", 400)
    s = unicodedata.normalize("NFKC", str(account)).strip()
    if not s:
        raise EngineError("empty_account", "Account number is empty.", 400)
    if len(s) > 64:
        raise EngineError("account_too_long", "Account number input is too long (max 64 characters).", 400)
    if not _ACCOUNT_ALLOWED.match(s):
        bad = sorted({ch for ch in s if not (ch.isdigit() or ch in "- ")})
        raise EngineError(
            "invalid_characters",
            "Account number contains characters other than digits, hyphens and spaces.",
            400,
            {"invalid_characters": bad},
        )
    digits = re.sub(r"\D", "", s)
    if not digits:
        raise EngineError("empty_account", "Account number has no digits.", 400)
    return digits


def _hyphenate(digits: str, groups: list[int] | None) -> str:
    if not groups or sum(groups) != len(digits):
        return digits
    out, i = [], 0
    for g in groups:
        out.append(digits[i : i + g])
        i += g
    return "-".join(out)


def _mask(digits: str) -> str:
    n = len(digits)
    if n <= 4:
        return "*" * n
    if n <= 7:
        return digits[:2] + "*" * (n - 3) + digits[-1]
    return digits[:3] + "*" * (n - 7) + digits[-4:]


def _match_subject(rule: dict, digits: str) -> tuple[str | None, str | None, list[str]]:
    """Return (subject_code, product_key, notes). Empty product means subject not recognised."""
    notes: list[str] = []
    lead_chars = rule.get("lead_chars")
    if lead_chars and digits[0] not in lead_chars:
        # Lead constraint is part of the format, treated as a mismatch by caller.
        return None, None, ["lead_char_mismatch"]

    maps = rule.get("subjects_by_lead")
    if maps:
        lead = digits[0]
        if lead not in maps:
            return None, None, notes
        spec = maps[lead]
        s, e = rule["subject_pos"]
        code = digits[s:e]
        return code, spec.get(code), notes

    if rule.get("subject_pos") is not None and rule.get("subjects"):
        s, e = rule["subject_pos"]
        if s < 0:
            s2, e2 = len(digits) + s, len(digits) + e
        else:
            s2, e2 = s, e
        code = digits[s2:e2]
        prod = rule["subjects"].get(code)
        if prod:
            return code, prod, notes
        for alt in rule.get("alt_subjects") or []:
            a_s, a_e = alt["pos"]
            a_code = digits[a_s:a_e]
            if a_code in alt["subjects"]:
                return a_code, alt["subjects"][a_code], notes
        return code, None, notes

    # alt_subjects with subject_pos None
    for alt in rule.get("alt_subjects") or []:
        a_s, a_e = alt["pos"]
        a_code = digits[a_s:a_e]
        if a_code in alt["subjects"]:
            return a_code, alt["subjects"][a_code], notes
    return None, None, notes


def _evaluate_rule(rule: dict, digits: str) -> dict:
    """Evaluate a single rule against digit string."""
    n = len(digits)
    length_ok = n in rule["lengths"]
    out = {
        "rule": rule,
        "length_ok": length_ok,
        "lead_ok": True,
        "subject_code": None,
        "product_key": None,
        "subject_recognized": None,
        "matched": False,
    }
    if not length_ok:
        return out
    lead_chars = rule.get("lead_chars")
    if lead_chars and digits[0] not in lead_chars:
        out["lead_ok"] = False
        return out
    if rule.get("subject_pos") is None and not rule.get("subjects_by_lead") and not rule.get("alt_subjects"):
        # No subject code in this format: length (and lead) is all we can check.
        out["matched"] = True
        return out
    code, product, _ = _match_subject(rule, digits)
    out["subject_code"] = code
    out["product_key"] = product
    out["subject_recognized"] = product is not None
    out["matched"] = product is not None
    return out


def _format_public(rule: dict) -> dict:
    return {
        "id": rule["id"],
        "label": rule["label"],
        "label_ko": rule["label_ko"],
        "status": rule["status"],
        "pattern": rule["pattern"],
        "length": rule["lengths"][0] if len(rule["lengths"]) == 1 else None,
        "lengths": rule["lengths"],
        "hyphen_groups": rule["groups"],
        "confidence": rule["confidence"],
        "note": rule.get("note", ""),
    }


def validate_account(bank_query: str, account: str) -> dict:
    resolved = resolve_bank(bank_query)
    bank = resolved["bank"]
    digits = extract_digits(account)
    rules = rules_for(bank["code"])

    base = {
        "input": {"bank": bank_query, "account": account},
        "bank": _bank_public(bank),
        "account": {
            "digits": digits,
            "length": len(digits),
            "masked": _mask(digits),
        },
    }

    if not rules:
        ok = 7 <= len(digits) <= 14
        result = {
            **base,
            "valid_format": ok,
            "confidence": "low" if ok else "none",
            "matched_format": None,
            "subject_code": None,
            "product": None,
            "normalized": digits,
            "checks": [
                {"name": "general_length_range", "passed": ok, "detail": "KFTC account numbers are 7-14 digits."},
            ],
            "bank_specific_rules": False,
            "warnings": ["No bank-specific account structure is published in this dataset for this institution; only the general 7-14 digit range was checked."],
            "disclaimer": DISCLAIMER_FORMAT,
            "data_as_of": DATA_AS_OF,
        }
        if not ok:
            result["reasons"] = [
                {"code": "length_out_of_range", "message": f"Expected 7-14 digits, got {len(digits)}."}
            ]
        return result

    evaluated = [_evaluate_rule(r, digits) for r in rules]
    matched = [e for e in evaluated if e["matched"]]
    length_ok = [e for e in evaluated if e["length_ok"] and e["lead_ok"]]
    unrecognized = [e for e in length_ok if not e["matched"]]

    if matched:
        # Prefer current formats over legacy/special, keep definition order.
        order = {"current": 0, "legacy": 1, "special": 2}
        matched.sort(key=lambda e: order.get(e["rule"]["status"], 3))
        best = matched[0]
        rule = best["rule"]
        product_key = best["product_key"]
        product = PRODUCTS.get(product_key) if product_key else None
        normalized = _hyphenate(digits, rule["groups"])
        result = {
            **base,
            "valid_format": True,
            "confidence": rule["confidence"] if (product_key or rule["confidence"] == "low") else "medium",
            "matched_format": _format_public(rule),
            "other_matching_formats": [_format_public(e["rule"]) for e in matched[1:4]],
            "subject_code": best["subject_code"],
            "product": product,
            "normalized": normalized,
            "checks": [
                {"name": "digit_length", "passed": True, "detail": f"{len(digits)} digits matches {rule['label']}."},
                {
                    "name": "subject_code",
                    "passed": bool(product_key),
                    "detail": (
                        f"Subject code {best['subject_code']} = {product['en']} ({product['ko']})."
                        if product_key
                        else "Format has no subject code."
                    ),
                },
            ],
            "bank_specific_rules": True,
            "warnings": [],
            "disclaimer": DISCLAIMER_FORMAT,
            "data_as_of": DATA_AS_OF,
        }
        if rule.get("note"):
            result["warnings"].append(rule["note"])
        return result

    # Not valid
    expected_lengths = sorted({l for r in rules for l in r["lengths"]})
    reasons: list[dict] = []
    if not length_ok:
        reasons.append(
            {
                "code": "length_mismatch",
                "message": f"{len(digits)} digits does not match any published {bank['name_en']} account format.",
                "expected_lengths": expected_lengths,
                "actual_length": len(digits),
            }
        )
        if unrecognized:
            pass
    else:
        codes = [e["subject_code"] for e in unrecognized if e["subject_code"]]
        reasons.append(
            {
                "code": "unrecognized_subject_code",
                "message": "Length matches a published format, but the account-type (subject) code is not a known code for this bank.",
                "subject_codes_checked": sorted(set(codes)),
                "formats_considered": [_format_public(e["rule"]) for e in unrecognized[:4]],
            }
        )
    result = {
        **base,
        "valid_format": False,
        "confidence": "none",
        "matched_format": None,
        "subject_code": None,
        "product": None,
        "normalized": None,
        "checks": [
            {"name": "digit_length", "passed": bool(length_ok), "detail": f"Expected one of {expected_lengths} digits, got {len(digits)}." if not length_ok else "Length matched a format."},
            {"name": "subject_code", "passed": False, "detail": "No recognised subject code."},
        ],
        "reasons": reasons,
        "supported_formats": [_format_public(r) for r in rules],
        "bank_specific_rules": True,
        "warnings": [],
        "disclaimer": DISCLAIMER_FORMAT,
        "data_as_of": DATA_AS_OF,
    }
    return result


def _subject_coverage(rule: dict) -> float | None:
    """Fraction of all possible subject codes that this rule accepts (lower = more specific)."""
    maps: list[tuple[dict, int]] = []
    if rule.get("subjects_by_lead"):
        for spec in rule["subjects_by_lead"].values():
            maps.append((spec, len(next(iter(spec))) if spec else 2))
    elif rule.get("subjects"):
        s, e = rule["subject_pos"]
        maps.append((rule["subjects"], e - s))
    elif rule.get("alt_subjects"):
        for alt in rule["alt_subjects"]:
            s, e = alt["pos"]
            maps.append((alt["subjects"], e - s))
    if not maps:
        return None
    cov = max(len(m) / (10 ** w) for m, w in maps)
    return cov


def identify_account(account: str) -> dict:
    digits = extract_digits(account)
    n = len(digits)
    candidates: list[dict] = []
    seen_banks: set[str] = set()
    for code, rules in _all_rule_sets():
        best: dict | None = None
        for rule in rules:
            ev = _evaluate_rule(rule, digits)
            if not ev["length_ok"] or not ev["lead_ok"]:
                continue
            if ev["matched"] and ev["subject_recognized"]:
                base = rule.get("identify_base")
                if base is None:
                    base = 0.9 if rule["status"] == "current" else (0.7 if rule["status"] == "legacy" else 0.5)
                cov = _subject_coverage(rule) or 0.0
                if cov > 0.5:
                    base *= 0.6
                elif cov > 0.3:
                    base *= 0.8
                conf = round(base, 2)
                level = "strong" if conf >= 0.7 else "medium"
            elif ev["matched"] and ev["product_key"] is None and rule.get("subject_pos") is None and not rule.get("alt_subjects"):
                conf = 0.35 if rule["status"] == "current" else 0.25
                level = "weak"
            else:
                conf = 0.2 if rule["status"] == "current" else 0.12
                level = "weak"
            cand = {"rule": rule, "ev": ev, "conf": conf, "level": level}
            if best is None or cand["conf"] > best["conf"] or (
                cand["conf"] == best["conf"] and _status_rank(rule["status"]) < _status_rank(best["rule"]["status"])
            ):
                best = cand
        if best is None:
            continue
        bank = BANKS_BY_CODE[code]
        if not bank["active"] and best["level"] != "strong":
            continue
        if code in seen_banks:
            continue
        seen_banks.add(code)
        ev = best["ev"]
        rule = best["rule"]
        product = PRODUCTS.get(ev["product_key"]) if ev["product_key"] else None
        candidates.append(
            {
                "bank": _bank_public(bank),
                "confidence": best["conf"],
                "level": best["level"],
                "matched_format": _format_public(rule),
                "subject_code": ev["subject_code"],
                "product": product,
                "normalized_if_this_bank": _hyphenate(digits, rule["groups"]) if ev["matched"] or best["level"] == "weak" else None,
            }
        )

    candidates.sort(key=lambda c: (-c["confidence"], c["bank"]["code"]))
    candidates = candidates[:10]

    confident = False
    if candidates:
        top = candidates[0]
        second_conf = candidates[1]["confidence"] if len(candidates) > 1 else 0.0
        if top["level"] == "strong" and top["confidence"] >= 0.85 and second_conf < top["confidence"] - 0.15:
            confident = True

    if not candidates:
        message = "No Korean bank account format matched this number."
    elif confident:
        message = f"Best match: {candidates[0]['bank']['name_en']} ({candidates[0]['bank']['code']})."
    else:
        message = "Multiple banks match this number; review the ranked candidates."

    return {
        "input": {"account": account},
        "account": {"digits": digits, "length": n, "masked": _mask(digits)},
        "confident": confident,
        "best_guess": candidates[0]["bank"] if confident else None,
        "candidates": candidates,
        "message": message,
        "disclaimer": DISCLAIMER_IDENTIFY,
        "data_as_of": DATA_AS_OF,
    }


def _status_rank(status: str) -> int:
    return {"current": 0, "legacy": 1, "special": 2}.get(status, 3)


def _all_rule_sets():
    from .account_rules import RULES

    yield from RULES.items()


# ----------------------------------------------------------------------------
# SWIFT/BIC
# ----------------------------------------------------------------------------
_BIC_RE = re.compile(r"^[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?$")


def swift_lookup(bic: str) -> dict:
    raw = str(bic or "").strip().upper().replace(" ", "")
    if not raw:
        raise EngineError("empty_bic", "SWIFT/BIC code is required.", 400)
    if not _BIC_RE.match(raw):
        raise EngineError(
            "invalid_bic_format",
            "SWIFT/BIC must be 8 or 11 characters: 4 letters (bank), 2 letters (country), 2 alphanumerics (location), optional 3 alphanumerics (branch).",
            400,
            {"input": bic},
        )
    country = raw[4:6]
    head8 = raw[:8]
    bank = None
    match_type = "unknown_institution"
    for b in BANKS:
        if b["swift_bic"] and b["swift_bic"].upper() == head8:
            bank = b
            if len(raw) == 8 or raw[8:] in ("XXX",):
                match_type = "head_office"
            else:
                match_type = "head_office_with_branch_code"
            break
    out = {
        "input": bic,
        "bic": raw,
        "valid_format": True,
        "length": len(raw),
        "country_code": country,
        "is_korea": country == "KR",
        "known_institution": bank is not None,
        "match_type": match_type if bank else ("non_korean" if country != "KR" else "unknown_institution"),
        "bank": _bank_public(bank) if bank else None,
        "data_as_of": DATA_AS_OF,
    }
    if country != "KR":
        out["note"] = "This BIC does not belong to a Korean institution (country code is not KR)."
    elif bank is None:
        out["note"] = "Valid BIC format, but the institution is not in the Korean bank reference table (branch offices and some foreign banks are not listed)."
    return out


def bank_formats(bank_query: str) -> dict:
    resolved = resolve_bank(bank_query)
    bank = resolved["bank"]
    rules = rules_for(bank["code"])
    return {
        "bank": _bank_public(bank),
        "bank_specific_rules": bool(rules),
        "formats": [_format_public(r) for r in rules],
        "count": len(rules),
        "disclaimer": DISCLAIMER_FORMAT,
        "data_as_of": DATA_AS_OF,
    }


def health() -> dict:
    from . import __version__

    return {
        "status": "ok",
        "service": "korea-finance-toolkit",
        "version": __version__,
        "data_as_of": DATA_AS_OF,
        "banks": len(BANKS),
        "banks_with_account_rules": sum(1 for c in BANKS_BY_CODE if rules_for(c)),
    }
