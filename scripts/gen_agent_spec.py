import json
from pathlib import Path
from models import AccountMemo
import sys
import os

def load_memo(memo_path):
    with open(memo_path, "r", encoding="utf-8") as f:
        return AccountMemo.parse_raw(f.read())

def gen_spec_for_memo(memo: AccountMemo):
    spec = {
        "agent_name": f"{memo.company_name or memo.account_id} - Retell Agent",
        "voice_style": "professional, concise",
        "system_prompt": (
            f"You are an agent for {memo.company_name or memo.account_id}. "
            "Follow business-hours and after-hours flows. Collect name, phone, "
            "brief issue. Transfer per routing rules. If missing, escalate as per fallback."
        ),
        "key_variables": {
            "timezone": memo.business_hours.timezone,
            "business_hours": {
                "days": memo.business_hours.days,
                "start": memo.business_hours.start,
                "end": memo.business_hours.end
            },
            "office_address": memo.office_address
        },
        "version": "v1"
    }
    return spec

def main(outputs_dir="outputs"):
    # find all memo.json under outputs/accounts/*/v1
    base = Path(outputs_dir) / "accounts"
    for memo_path in base.glob("*/v1/memo.json"):
        memo = load_memo(memo_path)
        spec = gen_spec_for_memo(memo)
        spec_path = memo_path.parent / "agent_spec.json"
        spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
        print("Wrote", spec_path)

if __name__ == "__main__":
    main()