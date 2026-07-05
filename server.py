#!/usr/bin/env python3
"""MCP server for the Mixer System transcription tool.

Exposes the transcription pipeline (convert -> segment -> Whisper in
parallel -> merge) as MCP tools over stdio. Requires `ffmpeg` on PATH and
OPENAI_API_KEY in the environment.
"""

from pathlib import Path

from mcp.server.fastmcp import FastMCP

from transcribe import transcribe

mcp = FastMCP("transcription")


@mcp.tool()
def transcribe_media(file_path: str) -> str:
    """Transcribe an audio or video file to text and return the transcript.

    Args:
        file_path: Absolute path to the media file (any format ffmpeg reads:
            mp3, m4a, wav, mp4, mov, webm, ...).
    """
    p = Path(file_path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"no such file: {p}")
    return transcribe(p)


@mcp.tool()
def transcribe_media_to_file(file_path: str, output_path: str) -> str:
    """Transcribe an audio/video file and write the transcript to a text file.
    Use this for long recordings so the transcript doesn't flood the context.
    Returns a short confirmation with the output path and transcript length.
    """
    p = Path(file_path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"no such file: {p}")
    text = transcribe(p)
    out = Path(output_path).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    return f"transcribed {p.name} -> {out} ({len(text)} chars)"


def main():
    mcp.run()


if __name__ == "__main__":
    main()
