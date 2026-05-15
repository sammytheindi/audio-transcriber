#!/usr/bin/env python3
import os
import click
import assemblyai as aai
from datetime import timedelta, date
from dotenv import load_dotenv
from rich.console import Console

load_dotenv()
console = Console()

SPEAKER_COLORS = ["cyan", "magenta", "yellow", "green", "blue"]


def fmt_time(ms: int) -> str:
    t = timedelta(milliseconds=ms)
    total_sec = int(t.total_seconds())
    h, rem = divmod(total_sec, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


@click.command()
@click.argument("audio_file", type=click.Path(exists=True))
@click.option("-o", "--output", type=click.Path(), default=None, help="Save markdown to file")
@click.option("--speakers", type=int, default=None, help="Expected number of speakers (improves accuracy)")
@click.option("--no-diarize", is_flag=True, default=False, help="Skip speaker identification (faster)")
def transcribe(audio_file, output, speakers, no_diarize):
    """Transcribe AUDIO_FILE with speaker identification.

    Examples:

      python transcribe.py meeting.mp3

      python transcribe.py meeting.mp3 -o transcript.md

      python transcribe.py meeting.mp3 --speakers 2 -o notes.md
    """
    api_key = os.environ.get("ASSEMBLYAI_API_KEY")
    if not api_key:
        console.print("[red]Error:[/red] ASSEMBLYAI_API_KEY not set.")
        console.print("Add it to a .env file or run: export ASSEMBLYAI_API_KEY=your_key")
        raise SystemExit(1)

    aai.settings.api_key = api_key

    config = aai.TranscriptionConfig(
        speaker_labels=not no_diarize,
        speakers_expected=speakers,
        speech_models=["universal-3-pro"],
    )

    transcript = _transcribe_with_progress(audio_file, config)

    if transcript.status == aai.TranscriptStatus.error:
        console.print(f"[red]Transcription failed:[/red] {transcript.error}")
        raise SystemExit(1)

    utterances = transcript.utterances if not no_diarize else None

    name_map = _prompt_speaker_names(utterances) if utterances else {}

    if output:
        _save_markdown(audio_file, transcript, utterances, output, name_map)
    else:
        _print_terminal(transcript, utterances, name_map)


def _transcribe_with_progress(audio_file, config):
    import time

    STATUS_LABEL = {
        "queued": ("yellow", "queued      — waiting in queue"),
        "processing": ("cyan", "processing  — transcribing audio"),
        "completed": ("green", "completed"),
        "error": ("red", "error"),
    }

    console.print("[bold]Uploading...[/bold]")
    transcriber = aai.Transcriber()
    transcript = transcriber.submit(audio_file, config=config)

    seen_status = None
    while transcript.status not in (aai.TranscriptStatus.completed, aai.TranscriptStatus.error):
        status = transcript.status.value
        if status != seen_status:
            color, label = STATUS_LABEL.get(status, ("white", status))
            console.print(f"  [{color}]●[/{color}] {label}")
            seen_status = status
        time.sleep(3)
        transcript = aai.Transcript.get_by_id(transcript.id)

    color, label = STATUS_LABEL.get(transcript.status.value, ("white", transcript.status.value))
    console.print(f"  [{color}]●[/{color}] {label}")
    return transcript


def _prompt_speaker_names(utterances) -> dict[str, str]:
    # Collect up to 3 sample utterances per speaker, picking longer ones
    samples: dict[str, list[str]] = {}
    for utt in utterances:
        samples.setdefault(utt.speaker, [])
        if len(samples[utt.speaker]) < 3:
            samples[utt.speaker].append(utt.text)

    name_map: dict[str, str] = {}
    console.print("\n[bold]Identify speakers[/bold] (press Enter to keep the label as-is)\n")

    for speaker, color in zip(sorted(samples), SPEAKER_COLORS):
        console.print(f"[{color}]{speaker}[/{color}] — sample lines:")
        for line in samples[speaker]:
            console.print(f"  [dim]\"{line}\"[/dim]")
        name = console.input(f"  Name for [{color}]{speaker}[/{color}]: ").strip()
        name_map[speaker] = name if name else speaker
        console.print()

    return name_map


def _save_markdown(audio_file, transcript, utterances, output, name_map=None):
    filename = os.path.basename(audio_file)
    lines = [f"# Transcript: {filename}", f"*{date.today()}*", "", "---", ""]

    if utterances:
        for utt in utterances:
            name = (name_map or {}).get(utt.speaker, utt.speaker)
            lines.append(f"**{name}** `{fmt_time(utt.start)}`")
            lines.append(utt.text)
            lines.append("")
    else:
        lines.append(transcript.text or "")

    with open(output, "w") as f:
        f.write("\n".join(lines))

    console.print(f"[green]Saved to {output}[/green]")


def _print_terminal(transcript, utterances, name_map=None):
    if utterances:
        speaker_colors: dict[str, str] = {}
        for utt in utterances:
            if utt.speaker not in speaker_colors:
                speaker_colors[utt.speaker] = SPEAKER_COLORS[len(speaker_colors) % len(SPEAKER_COLORS)]
            color = speaker_colors[utt.speaker]
            name = (name_map or {}).get(utt.speaker, utt.speaker)
            console.print(f"[{color}][{fmt_time(utt.start)}] {name}:[/{color}] {utt.text}")
    else:
        console.print(transcript.text or "")


if __name__ == "__main__":
    transcribe()
