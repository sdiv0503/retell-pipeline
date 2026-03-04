import sys
import os
from pathlib import Path
import subprocess

def run_extractor_module(dataset_dir="dataset", mapping="dataset/account_map.csv", outputs_dir="outputs"):
    # Run the extractor as a module to avoid relative import path problems.
    # Use the current Python interpreter (sys.executable) so virtualenv is used.
    cmd = [
        sys.executable,
        os.path.join("scripts", "extract_memo.py"),
        "--dataset", dataset_dir,
        "--mapping", mapping,
        "--outputs", outputs_dir
    ]
    print("Running:", " ".join(cmd))
    subprocess.check_call(cmd)

def main():
    run_extractor_module()

if __name__ == "__main__":
    main()