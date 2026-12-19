"""Provenance of the reference data shipped with this MCP server (checked 2026-12-19 KST).

Bank codes (3-digit):
- NICEPAY developer center, bank/securities code table:
  https://developers.nicepay.co.kr/docs/pg/partner-code/bank-code/
- Hecto Financial developer center, financial institution codes:
  https://developers.hectofinancial.co.kr/docs/api/easy-cash/reference/02-bank-codes
  https://developers.hectofinancial.co.kr/docs/api/ezauth/reference/02-bank-codes
- Toss Payments guide, bank codes:
  https://docs-pay.toss.im/guide/bank-code
- KFTC CMS participant code table (cmsedi.or.kr, table dated 2026-12-07; reposted
  summaries: https://tnbsoft.tistory.com/entry/... , https://www.cmsedi.or.kr/cms/board/workdata)

SWIFT/BIC:
- BizWiki, Korean bank SWIFT(BIC) codes (2026-08):
  https://bizwiki.co.kr/guide/bank-swift-code
- PDinfo, Korean bank SWIFT code / English name / address (2025-02-27):
  https://pdinfo.co.kr/국내-모든-은행-swift-code스위프트-코드-영문명-영문-주소/
- Woori Bank overseas remittance BIC list:
  https://spib.wooribank.com/pib/jcc?__ID=c010067
- Korea Post BIC KOPOKRS1: SWIFT lookup sites (initask.com, openbankingtracker.com, bank-codes.com)
- AbokiCalculator Korean bank code finder (2026-09-19) — 28 codes cross-check:
  https://abokicalculator.com/korea-bank-code-finder/

Account-number structures:
- KFTC CMS "참가기관별 계좌번호체계" tables (cmsedi.or.kr board/workdata; 2024-08-06 and later notices)
- Namu Wiki "계좌번호" (structure as of 2024-12-31, page last edited 2026-11-06; CC BY-NC-SA 2.0 KR)
  https://namu.wiki/w/계좌번호
- NICEPAY / Hecto / Toss banks codes as above.
"""

DATA_SOURCES = [
    {"id": "nicepay-bank-codes", "title": "NICEPAY bank/securities code table", "checked": "2026-12-19"},
    {"id": "hecto-bank-codes", "title": "Hecto Financial institution codes", "checked": "2026-12-19"},
    {"id": "toss-bank-codes", "title": "Toss Payments bank code guide", "checked": "2026-12-19"},
    {"id": "kftc-cms-codes", "title": "KFTC CMS participant codes (2026-12-07)", "checked": "2026-12-19"},
    {"id": "bizwiki-swift", "title": "BizWiki Korea SWIFT/BIC list (2026-08)", "checked": "2026-12-19"},
    {"id": "pdinfo-swift", "title": "PDinfo Korea SWIFT/BIC list (2025-02)", "checked": "2026-12-19"},
    {"id": "woori-swift", "title": "Woori Bank overseas remittance BIC list", "checked": "2026-12-19"},
    {"id": "kftc-account-structure", "title": "KFTC CMS account-number structure tables", "checked": "2026-12-19"},
    {"id": "namu-account-number", "title": "Namu Wiki '계좌번호' (structure 2024-12-31, edited 2026-11-06)", "checked": "2026-12-19"},
]
