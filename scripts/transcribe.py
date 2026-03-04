# scripts/transcribe.py
"""
Transcription wrapper.
Modes:
  --use-transcripts  : (default) copies or validates *.txt transcripts in dataset/
  --use-whisper      : attempt to transcribe audio files (e.g., .mp3/.wav) using local whisper (if installed).
This Day 3 implementation focuses on transcripts-first mode and provides a helpful message for Whisper usage.
"""
import sys
from pathlib import Path
import shutil

def use_transcripts(dataset_dir: Path):
    # Ensure at least one demo_*.txt or onboard_*.txt exists
    txts = list(dataset_dir.glob("*.txt"))
    if not txts:
        print("No transcripts (.txt) found in", dataset_dir)
        print("Either add transcript files or run with --use-whisper after installing whisper.")
        return 1
    print(f"Found {len(txts)} transcript(s) in {dataset_dir}. No action required in transcripts-first mode.")
    for t in txts:
        print(" -", t.name)
    return 0

def use_whisper(dataset_dir: Path):
    try:
        import whisper
    except Exception as e:
        print("Local whisper is not available or failed to import.")
        print("To enable whisper transcription, install: pip install -U openai-whisper")
        print("Also ensure ffmpeg is installed on your system.")
        return 2
    # naive transcription: transcribe any .wav/.mp3 files into .txt with same stem
    audio_files = [p for p in dataset_dir.glob("*.wav")] + [p for p in dataset_dir.glob("*.mp3")]
    if not audio_files:
        print("No .wav or .mp3 audio files found in", dataset_dir)
        return 1
    model = whisper.load_model("small")  # user can change model name; small is a compromise
    for a in audio_files:
        print("Transcribing", a.name)
        result = model.transcribe(str(a))
        txt_path = a.with_suffix(".txt")
        txt_path.write_text(result["text"], encoding="utf-8")
        print("Wrote transcript:", txt_path)
    return 0

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="dataset")
    parser.add_argument("--mode", choices=["transcripts","whisper"], default="transcripts", help="transcription mode")
    args = parser.parse_args()
    ds = Path(args.dataset)
    if not ds.exists():
        print("Dataset directory not found:", ds)
        sys.exit(2)
    if args.mode == "transcripts":
        rc = use_transcripts(ds)
        sys.exit(rc)
    else:
        rc = use_whisper(ds)
        sys.exit(rc)

if __name__ == "__main__":
    main()