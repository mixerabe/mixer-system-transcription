#!/usr/bin/env python3
"""
Transcribe one audio/video file to text.

Usage:
    python3 transcribe.py <input-file> [output-file]

Transcribes <input-file> and writes the text to <output-file> if given,
otherwise prints it to stdout. The agent decides where the input comes from
and where the transcript goes — this tool only does the transcription.

Pipeline: convert to mp3 → segment long files with overlap →
transcribe each segment with Whisper in parallel → merge.
Needs `openai_api_key` in mixer-system/settings.json and `ffmpeg` installed.
"""

import sys
import tempfile
import shutil
from pathlib import Path

from processors.converter import AudioConverter
from processors.segmenter import AudioSegmenter
from processors.transcriber import WhisperTranscriber
from processors.merger import TranscriptMerger
from config import MAX_WORKERS


def transcribe(input_file: Path) -> str:
    """Run the pipeline and return the transcript text."""
    converter = AudioConverter()
    segmenter = AudioSegmenter()
    transcriber = WhisperTranscriber(max_workers=MAX_WORKERS)
    merger = TranscriptMerger()

    work_dir = Path(tempfile.mkdtemp(prefix="transcribe_"))
    try:
        mp3 = converter.convert_to_mp3(input_file, work_dir)
        if not mp3:
            raise RuntimeError("mp3 conversion failed")

        segments = segmenter.segment_with_overlap(input_file, work_dir)
        if not segments:
            raise RuntimeError("segmentation failed")

        results = transcriber.transcribe_segments(segments, work_dir)
        if not results:
            raise RuntimeError("transcription failed")

        transcript = merger.merge_transcripts(results, segments)
        if not transcript:
            raise RuntimeError("merge failed")

        return transcript
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def main():
    if len(sys.argv) < 2:
        print("usage: transcribe.py <input-file> [output-file]", file=sys.stderr)
        sys.exit(2)

    input_file = Path(sys.argv[1]).expanduser().resolve()
    if not input_file.is_file():
        print(f"file not found: {input_file}", file=sys.stderr)
        sys.exit(1)

    try:
        text = transcribe(input_file)
    except Exception as e:
        print(f"transcription failed: {e}", file=sys.stderr)
        sys.exit(1)

    if len(sys.argv) >= 3:
        out = Path(sys.argv[2]).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(str(out))
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
