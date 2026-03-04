import json
from pathlib import Path
from models import AccountMemo


def load_memo(path):
    return json.loads(Path(path).read_text())


def generate_spec(memo, version="v1"):
    return {
        "agent_name": f"{memo.get('company_name','Unknown')} Agent",
        "voice_style": "professional",
        "version": version,
        "key_variables": {
            "business_hours": memo.get("business_hours"),
            "office_address": memo.get("office_address")
        },
        "system_prompt": f"""
You are the receptionist for {memo.get('company_name')}.
Follow routing rules strictly.
Business hours: {memo.get('business_hours')}
Address: {memo.get('office_address')}
"""
    }


def main():
    accounts = Path("outputs/accounts")

    for memo_path in accounts.glob("*/v1/memo.json"):
        memo = load_memo(memo_path)
        spec = generate_spec(memo, "v1")
        out = memo_path.parent / "agent_spec.json"
        out.write_text(json.dumps(spec, indent=2))
        print("Wrote", out)

    for memo_path in accounts.glob("*/v2/memo.json"):
        memo = load_memo(memo_path)
        spec = generate_spec(memo, "v2")
        out = memo_path.parent / "agent_spec.json"
        out.write_text(json.dumps(spec, indent=2))
        print("Wrote", out)


if __name__ == "__main__":
    main()