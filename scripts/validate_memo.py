# scripts/validate_memo.py
"""
Validate all memo.json files under outputs/accounts/*/(v1|v2)/memo.json
Produces logs/memo_validation.json and prints a short summary.
Exit code: 0 = all valid (maybe with warnings), 2 = any fatal validation errors.
"""
import json
from pathlib import Path
from pydantic import ValidationError
from models import AccountMemo

ROOT = Path(".")
OUT = ROOT / "outputs" / "accounts"
LOGS = ROOT / "logs"
REPORT = LOGS / "memo_validation.json"

def find_memos():
    memos = []
    for p in OUT.glob("*/v*/memo.json"):
        memos.append(p)
    return sorted(memos)

def validate_memo_file(path: Path):
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        return {"path": str(path), "ok": False, "error": f"json_load_error: {e}"}
    try:
        memo = AccountMemo.parse_obj(raw)
        # collect warnings from meta if present
        warnings = memo.meta.get("validation_warnings") if isinstance(memo.meta, dict) else None
        return {"path": str(path), "ok": True, "warnings": warnings or []}
    except ValidationError as e:
        return {"path": str(path), "ok": False, "error": e.errors()}

def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    memos = find_memos()
    report = {"count": len(memos), "results": []}
    fatal = False
    for m in memos:
        r = validate_memo_file(m)
        report["results"].append(r)
        if not r["ok"]:
            fatal = True
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Wrote memo validation report to", REPORT)
    # human-friendly summary
    ok = sum(1 for r in report["results"] if r["ok"])
    bad = sum(1 for r in report["results"] if not r["ok"])
    print(f"Checked {report['count']} memo(s): {ok} valid, {bad} invalid.")
    if fatal:
        print("Some memos failed validation. Inspect", REPORT)
        return 2
    return 0

if __name__ == "__main__":
    import sys
    rc = main()
    sys.exit(rc)