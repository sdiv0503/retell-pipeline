import subprocess
import sys
import os
from pathlib import Path

def run_extractor(dataset_dir="dataset", outputs_dir="outputs"):
    # call extract_memo.py using same python interpreter
    cmd = [sys.executable, os.path.join("scripts","extract_memo.py"), "--dataset", dataset_dir, "--outputs", outputs_dir]
    print("Running:", " ".join(cmd))
    subprocess.check_call(cmd)

def main():
    run_extractor()

if __name__ == "__main__":
    main()