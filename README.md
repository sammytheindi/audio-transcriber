# audio-transcriber

CLI tool to transcribe audio conversations and identify speakers. Uses [AssemblyAI](https://www.assemblyai.com) for transcription and speaker diarization.

## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add your AssemblyAI API key (free tier at assemblyai.com)
cp .env.example .env
# Edit .env and set ASSEMBLYAI_API_KEY=your_key_here
```

## Usage

```bash
# Basic — transcribe and print to terminal with speaker labels
python transcribe.py meeting.mp3

# Save output as a markdown file
python transcribe.py meeting.mp3 -o transcript.md

# Hint the number of speakers (improves diarization accuracy)
python transcribe.py meeting.mp3 --speakers 2

# Skip speaker identification (faster, no naming prompt)
python transcribe.py meeting.mp3 --no-diarize

# All options together
python transcribe.py meeting.mp3 --speakers 2 -o notes.md
```

Supported formats: `mp3`, `m4a`, `wav`, `flac`, `mp4`, `ogg`, `webm`

## What to expect

```
Uploading...
  ● queued      — waiting in queue
  ● processing  — transcribing audio
  ● completed

Identify speakers (press Enter to keep the label as-is)

Speaker A — sample lines:
  "Hey, so I wanted to walk you through the Q3 numbers."
  "Right, and that's exactly why we shifted the budget."
  Name for Speaker A: John

Speaker B — sample lines:
  "Yeah that makes sense, I had the same concern."
  Name for Speaker B: Sarah

[00:00:01] John: Hey, so I wanted to walk you through the Q3 numbers.
[00:00:06] Sarah: Yeah that makes sense, I had the same concern.
...
```

## Options

| Flag | Description |
|------|-------------|
| `-o, --output PATH` | Save transcript as a markdown file |
| `--speakers N` | Expected number of speakers (improves accuracy) |
| `--no-diarize` | Skip speaker identification (faster) |

## Pricing

AssemblyAI's free tier includes 100 hours/month. Paid usage is ~$0.006/min for transcription + ~$0.02/hr for speaker diarization.
