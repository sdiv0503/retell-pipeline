# scripts/patch_onboarding.py

import json
import re
from pathlib import Path
import jsonpatch
from models import AccountMemo, BusinessHours


def extract_updates(text):
    updates = {}

    hours_match = re.search(r'(\d{1,2}[:.]?\d{0,2})\s*(to|-)\s*(\d{1,2}[:.]?\d{0,2})', text)
    if hours_match:
        start = hours_match.group(1).replace(".", ":")
        end = hours_match.group(3).replace(".", ":")
        if ":" not in start:
            start += ":00"
        if ":" not in end:
            end += ":00"
        updates["business_hours"] = {
            "days": ["Mon","Tue","Wed","Thu","Fri"],
            "start": start,
            "end": end,
            "timezone": "Asia/Kolkata"
        }

    addr_match = re.search(r'address[:\-]\s*(.+)', text, re.IGNORECASE)
    if addr_match:
        updates["office_address"] = addr_match.group(1).strip()

    phone_match = re.search(r'\+?\d[\d\-\s]{7,}\d', text)
    if phone_match:
        updates["emergency_contact"] = phone_match.group(0)

    return updates


def apply_updates(account_id, onboarding_file):
    base = Path("outputs/accounts") / account_id
    v1_path = base / "v1" / "memo.json"

    if not v1_path.exists():
        print(f"No v1 memo for {account_id}")
        return

    v1 = json.loads(v1_path.read_text())

    text = Path(onboarding_file).read_text()
    updates = extract_updates(text)

    v2 = dict(v1)

    if "business_hours" in updates:
        v2["business_hours"] = updates["business_hours"]

    if "office_address" in updates:
        v2["office_address"] = updates["office_address"]

    if "emergency_contact" in updates:
        v2.setdefault("emergency_routing_rules", [])
        v2["emergency_routing_rules"] = [{
            "order": 1,
            "contact": "Emergency Contact",
            "phone": updates["emergency_contact"]
        }]

    patch = jsonpatch.make_patch(v1, v2)

    v2_dir = base / "v2"
    v2_dir.mkdir(parents=True, exist_ok=True)

    (v2_dir / "memo.json").write_text(json.dumps(v2, indent=2))
    (base / "changes.json").write_text(json.dumps(patch.patch, indent=2))

    print(f"Updated {account_id} to v2")

if __name__ == "__main__":
    import sys
    apply_updates(sys.argv[1], sys.argv[2])