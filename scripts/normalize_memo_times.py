# scripts/normalize_memo_times.py
"""
Scan outputs/accounts/*/v*/memo.json and normalize business_hours.start and .end to HH:MM
(backfill missing minutes). Writes files back in place.
"""
import json
from pathlib import Path
import re

TIME_RE = re.compile(r'^\d{1,2}[:.]?\d{0,2}$')

def normalize_time_str(s: str):
    if s is None:
        return None
    s = str(s).strip().replace('.', ':')
    if s == "":
        return None
    if s.endswith(':'):
        s = s + "00"
    if ':' in s:
        parts = s.split(':')[:2]
        hh = parts[0].zfill(2)
        mm = parts[1].zfill(2) if len(parts) > 1 and parts[1] != "" else "00"
        try:
            h = int(hh)
            m = int(mm)
        except:
            return None
        h = max(0, min(23, h)); m = max(0, min(59, m))
        return f"{h:02d}:{m:02d}"
    else:
        if s.isdigit():
            h = int(s)
            h = max(0, min(23, h))
            return f"{h:02d}:00"
        return s

def repair_one(path: Path):
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print("Failed to read", path, e); return False
    bh = obj.get("business_hours")
    changed = False
    if isinstance(bh, dict):
        start = bh.get("start")
        end = bh.get("end")
        new_start = normalize_time_str(start) if start is not None else None
        new_end = normalize_time_str(end) if end is not None else None
        if new_start != start:
            obj.setdefault("business_hours", {})["start"] = new_start
            changed = True
        if new_end != end:
            obj.setdefault("business_hours", {})["end"] = new_end
            changed = True
    if changed:
        path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
        print("Repaired times in", path)
    else:
        print("No change for", path)
    return True

def main():
    base = Path("outputs/accounts")
    for p in base.glob("*/v*/memo.json"):
        repair_one(p)

if __name__ == "__main__":
    main()