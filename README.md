# mixer-system-transcription

Audio/video → text. The transcription tool of the [Mixer System](https://github.com/mixerabe/mixer-system), usable standalone as an **MCP server** or a CLI.

Pipeline: convert to mp3 (ffmpeg) → segment long files with overlap → transcribe segments with Whisper in parallel → merge with overlap reconciliation.

## Requirements

- `ffmpeg` on PATH
- `OPENAI_API_KEY` in the environment

## MCP server

Tools exposed: `transcribe_media(file_path)` → transcript text; `transcribe_media_to_file(file_path, output_path)` → writes the transcript to a file (use for long recordings).

Claude Code:

```bash
claude mcp add transcription -e OPENAI_API_KEY=sk-... -- uvx --from git+https://github.com/mixerabe/mixer-system-transcription.git mixer-transcription-mcp
```

Or in `.mcp.json`:

```json
{
  "mcpServers": {
    "transcription": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/mixerabe/mixer-system-transcription.git", "mixer-transcription-mcp"],
      "env": { "OPENAI_API_KEY": "sk-..." }
    }
  }
}
```

## CLI

```bash
uvx --from git+https://github.com/mixerabe/mixer-system-transcription.git mixer-transcribe input.m4a [output.txt]
```

Or from a checkout: `python3 transcribe.py input.m4a [output.txt]`.
