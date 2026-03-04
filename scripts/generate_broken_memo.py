# scripts/generate_broken_memo.py
"""
Generate an intentionally-broken memo for validator testing.
Creates outputs/accounts/test_broken/v1/memo.json
"""
import json
from pathlib import Path

OUT_DIR = Path("outputs/accounts/test_broken/v1")
OUT_DIR.mkdir(parents=True, exist_ok=True)

bad = {
    "account_id": "bad id with spaces",   # invalid: spaces not allowed
    "company_name": 123,                   # invalid type: should be string
    "business_hours": {"start": "9", "end": "17"},  # normalizes to 09:00 & 17:00 but types wrong elsewhere
    "services_supported": "HVAC",          # invalid: should be list
    # missing routing rules and no questions: this will create a warning but it's allowed
}

(OUT_DIR / "memo.json").write_text(json.dumps(bad, indent=2), encoding="utf-8")
print("Wrote broken memo to", OUT_DIR / "memo.json")