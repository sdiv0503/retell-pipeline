# scripts/batch_run.py
"""
Batch runner for Day 3.
Steps:
  1) validate mapping (scripts/validate_mapping.py)
  2) transcribe (scripts/transcribe.py) in transcripts mode by default
  3) run ingest (scripts/ingest.py) to process demo rows
  4) run gen_agent_spec (scripts/gen_agent_spec.py)
  5) summarize into outputs/batch_report.json and write a log in logs/
"""
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime
import csv

ROOT = Path(".").resolve()
LOGS_DIR = ROOT / "logs"
OUT_DIR = ROOT / "outputs"
BATCH_TS = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
LOG_PATH = LOGS_DIR / f"batch_run_{BATCH_TS}.log"
REPORT_PATH = OUT_DIR / "batch_report.json"

def run_cmd(cmd, capture=False):
    print("RUN:", " ".join(cmd))
    if capture:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return res.returncode, res.stdout
    else:
        res = subprocess.run(cmd)
        return res.returncode, None

def write_log(text):
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(text + "\n")

def main():
    summary = {
        "timestamp": BATCH_TS,
        "steps": [],
        "errors": []
    }
    # 1) validate mapping
    cmd = [sys.executable, str(ROOT / "scripts" / "validate_mapping.py"), "--dataset", "dataset", "--mapping", "dataset/account_map.csv", "--out", str(LOGS_DIR/"validation_report.json")]
    rc, out = run_cmd(cmd, capture=True)
    summary["steps"].append({"name":"validate_mapping","returncode":rc})
    write_log(f"validate_mapping rc={rc}\n{out or ''}")
    if rc != 0:
        summary["errors"].append("validate_mapping failed; see logs/validation_report.json")
        print("Validation failed. Aborting batch run. See logs/validation_report.json")
        REPORT_PATH.write_text(json.dumps(summary, indent=2))
        return 1
    # 2) transcribe (transcripts-first)
    cmd = [sys.executable, str(ROOT / "scripts" / "transcribe.py"), "--dataset", "dataset", "--mode", "transcripts"]
    rc, out = run_cmd(cmd, capture=True)
    summary["steps"].append({"name":"transcribe","returncode":rc})
    write_log(f"transcribe rc={rc}\n{out or ''}")
    if rc not in (0,1): # 1 means no transcripts - not fatal here
        summary["errors"].append("transcribe failed")
        print("Transcription step failed. Aborting.")
        REPORT_PATH.write_text(json.dumps(summary, indent=2))
        return 2
    # 3) ingest (runs extractor for demo rows)
    cmd = [sys.executable, str(ROOT / "scripts" / "ingest.py")]
    rc, out = run_cmd(cmd, capture=True)
    summary["steps"].append({"name":"ingest","returncode":rc})
    write_log(f"ingest rc={rc}\n{out or ''}")
    if rc != 0:
        summary["errors"].append("ingest failed")
        print("Ingest failed. Aborting.")
        REPORT_PATH.write_text(json.dumps(summary, indent=2))
        return 3
    
    # onboarding processing
    mapping = Path("dataset/account_map.csv")

    with mapping.open() as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["type"] == "onboarding":
                account_id = row["account_id"]
                file = Path("dataset") / row["filename"]

                cmd = [
                    sys.executable,
                    "scripts/patch_onboarding.py",
                    account_id,
                    str(file)
                ]

                subprocess.run(cmd)
    
    # 4) gen_agent_spec
    cmd = [sys.executable, str(ROOT / "scripts" / "gen_agent_spec.py")]
    rc, out = run_cmd(cmd, capture=True)
    summary["steps"].append({"name":"gen_agent_spec","returncode":rc})
    write_log(f"gen_agent_spec rc={rc}\n{out or ''}")
    if rc != 0:
        summary["errors"].append("gen_agent_spec failed")
        print("Agent spec generation failed.")
    # 5) create batch report: list accounts processed
    processed = []
    for p in (OUT_DIR / "accounts").glob("*/v1/memo.json"):
        try:
            txt = p.read_text(encoding="utf-8")
            j = json.loads(txt)
            processed.append({"account_id": j.get("account_id"), "memo_path": str(p)})
        except Exception as e:
            write_log(f"Failed to read memo {p}: {e}")
    summary["processed_accounts"] = processed
    REPORT_PATH.write_text(json.dumps(summary, indent=2))
    print("Batch run completed. Report written to", REPORT_PATH)
    write_log(f"Batch completed; report -> {REPORT_PATH}")
    return 0

if __name__ == "__main__":
    rc = main()
    sys.exit(rc)