# scripts/validate_mapping.py
"""
Validate dataset/account_map.csv for common problems:
- missing files
- duplicate account_id
- duplicate filename entries
- invalid type values

Produces a JSON report and returns non-zero exit on fatal errors (missing files).
"""
import csv
import json
from pathlib import Path
from collections import defaultdict
import sys

VALID_TYPES = {"demo", "onboarding"}

def load_mapping(map_path: Path):
    if not map_path.exists():
        raise FileNotFoundError(f"Mapping CSV not found: {map_path}")
    rows = []
    with map_path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            rows.append({k: (v.strip() if v is not None else "") for k,v in r.items()})
    return rows

def validate(dataset_dir: Path, mapping_path: Path):
    rows = load_mapping(mapping_path)
    report = {
        "mapping_file": str(mapping_path),
        "dataset_dir": str(dataset_dir),
        "total_rows": len(rows),
        "errors": [],
        "warnings": [],
        "duplicates": {},
        "missing_files": []
    }
    # Check duplicates
    by_account = defaultdict(list)
    by_filename = defaultdict(list)
    for idx, r in enumerate(rows):
        filename = r.get("filename","")
        account_id = r.get("account_id","")
        typ = (r.get("type") or "").lower()
        by_account[account_id].append(idx+1)
        by_filename[filename].append(idx+1)
        if typ and typ not in VALID_TYPES:
            report["errors"].append(f"Invalid type '{typ}' in row {idx+1} (allowed: {VALID_TYPES})")
    # Duplicate account_ids
    duplicates_accounts = {k:v for k,v in by_account.items() if k and len(v)>1}
    duplicates_filenames = {k:v for k,v in by_filename.items() if k and len(v)>1}
    if duplicates_accounts:
        report["duplicates"]["account_id"] = duplicates_accounts
        report["warnings"].append("Duplicate account_id values found.")
    if duplicates_filenames:
        report["duplicates"]["filename"] = duplicates_filenames
        report["warnings"].append("Duplicate filename values found.")
    # Check files exist
    for r in rows:
        filename = r.get("filename","")
        if not filename:
            report["errors"].append("Empty filename in mapping row.")
            continue
        fpath = dataset_dir / filename
        if not fpath.exists():
            report["missing_files"].append(filename)
    return report

def main(dataset="dataset", mapping="dataset/account_map.csv", out_report="logs/validation_report.json"):
    dataset_dir = Path(dataset)
    mapping_path = Path(mapping)
    outp = Path(out_report)
    try:
        report = validate(dataset_dir, mapping_path)
    except FileNotFoundError as e:
        print(str(e))
        sys.exit(2)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Wrote validation report to", outp)
    # Exit with non-zero if any missing files or errors
    if report.get("missing_files") or report.get("errors"):
        print("Validation found missing files or errors. See report.")
        sys.exit(3)
    print("Validation succeeded with warnings:", report.get("warnings",[]))
    sys.exit(0)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="dataset")
    parser.add_argument("--mapping", default="dataset/account_map.csv")
    parser.add_argument("--out", default="logs/validation_report.json")
    args = parser.parse_args()
    main(args.dataset, args.mapping, args.out)