import asyncio
import json
import math
import shutil
import subprocess
from pathlib import Path

import edge_tts

FPS = 30
VOICE = "en-US-BrianNeural"
FALLBACK_VOICE = "en-US-AndrewMultilingualNeural"
RATE = "-5%"

REMOTION_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = REMOTION_DIR / "public" / "audio"
TIMINGS_PATH = REMOTION_DIR / "src" / "audioTimings.json"
FFMPEG_PATH = (
    REMOTION_DIR
    / "node_modules"
    / "@remotion"
    / "compositor-win32-x64-msvc"
    / "ffmpeg.exe"
)
FFPROBE_PATH = (
    REMOTION_DIR
    / "node_modules"
    / "@remotion"
    / "compositor-win32-x64-msvc"
    / "ffprobe.exe"
)

SEGMENTS = [
    {
        "id": "intro",
        "title": "Puffy AdGuard",
        "subtitle": "Internal Creative QA & Compliance Workflow",
        "url": "https://puffyai.duckdns.org",
        "text": (
            "This is Puffy AdGuard — an internal QA workflow prototype for checking creative ad "
            "copy against product specs and brand rules. Live at puffyai.duckdns.org."
        ),
    },
    {
        "id": "clip1_scenario_a",
        "title": "Live Scenario A · MCP + 8 Deterministic Guardrails + Post-Rewrite Verify",
        "subtitle": "Puffy Cloud Violation Audit & Mock Asana Handoff",
        "clip": "clips/clip_scenario_a.mp4",
        "text": (
            "Instead of trusting an LLM to remember rules, every run pulls product specs from a "
            "local MCP server built on public puffy.com data. Here, a Puffy Cloud draft claims "
            "it's a Hybrid, says Made in USA, and lists a 101-night trial. Eight deterministic "
            "guardrails block those errors before the model even runs. The LLM then generates a "
            "compliant rewrite, and the same guardrails re-verify the output so bad rewrites "
            "can't slip through. Every step is traced, ending at a human approval gate with a "
            "mock Asana handoff."
        ),
    },
    {
        "id": "clip2_scenario_c",
        "title": "Live Scenario C · False-Alarm Resistance Check",
        "subtitle": "Puffy Royal Hybrid · Back Support & $1,400 Discount Verified",
        "clip": "clips/clip_scenario_c.mp4",
        "text": (
            "Catching errors is only half the job. On a compliant Puffy Royal ad mentioning "
            "back support and a fourteen-hundred-dollar discount, the workflow passes cleanly "
            "with zero false alarms."
        ),
    },
    {
        "id": "clip3_eval_roi",
        "title": "18-Case Release Gate & Explicit Effort Model",
        "subtitle": "100% Recall · 0 False Alarms · Transparent Maintenance Assumptions",
        "clip": "clips/clip_eval_and_roi.mp4",
        "text": (
            "In the evaluation tab, an 18-case suite tests both violations and tricky lookalikes, "
            "hitting zero missed violations and zero false alarms before release. And the effort "
            "tab models net human time — explicitly counting review and maintenance under clear "
            "assumptions."
        ),
    },
    {
        "id": "outro",
        "title": "Model-Agnostic · Containerized · Ready for Production Rules",
        "subtitle": "Try it live at https://puffyai.duckdns.org",
        "url": "https://puffyai.duckdns.org",
        "text": (
            "Model-agnostic, containerized, and ready to swap in internal guidelines. "
            "Try it live at puffyai.duckdns.org."
        ),
    },
]


def _bin(path: Path, fallback: str) -> str:
    return str(path) if path.exists() else (shutil.which(fallback) or fallback)


def normalize_to_48k_stereo(raw_mp3: Path, out_mp3: Path) -> None:
    """Normalize edge-tts 24kHz mono MP3 to 48000 Hz stereo 192k MP3 with zero tempo scaling."""
    ffmpeg_bin = _bin(FFMPEG_PATH, "ffmpeg")
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-i",
            str(raw_mp3),
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            str(out_mp3),
        ],
        check=True,
        capture_output=True,
    )
    raw_mp3.unlink(missing_ok=True)


def probe_duration_sec(media_path: Path) -> float:
    ffprobe_bin = _bin(FFPROBE_PATH, "ffprobe")
    out = subprocess.check_output(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return float(out)


async def synthesize_clip(text: str, raw_path: Path) -> None:
    for attempt in range(1, 6):
        try:
            communicate = edge_tts.Communicate(text, voice=VOICE, rate=RATE)
            await communicate.save(str(raw_path))
            if raw_path.exists() and raw_path.stat().st_size > 1000:
                return
        except Exception as exc:
            print(f"Attempt {attempt} for {VOICE} failed ({exc}), retrying...")
            await asyncio.sleep(1.5 * attempt)
    raise RuntimeError(f"Failed to synthesize audio for {raw_path.name} with {VOICE}")


async def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    TIMINGS_PATH.parent.mkdir(parents=True, exist_ok=True)

    current_frame = 0
    gap_frames = 15  # 0.5s breathing pause between scenes
    audio_delay_frames = 9  # 0.3s lead-in before voice begins
    timings = []

    for seg in SEGMENTS:
        raw_mp3 = AUDIO_DIR / f"raw_{seg['id']}.mp3"
        final_mp3 = AUDIO_DIR / f"{seg['id']}.mp3"
        # Regenerate intro/clip1 or any missing file so all 5 use consistent en-US-BrianNeural
        if seg["id"] in {"intro", "clip1_scenario_a"} or not final_mp3.exists():
            await synthesize_clip(seg["text"], raw_mp3)
            normalize_to_48k_stereo(raw_mp3, final_mp3)

        audio_sec = probe_duration_sec(final_mp3)
        seg_sec = audio_sec + 0.7  # 0.3s lead-in + 0.4s calm tail
        duration_frames = math.ceil(seg_sec * FPS)

        entry = {
            "id": seg["id"],
            "title": seg["title"],
            "subtitle": seg["subtitle"],
            "audioFile": f"audio/{final_mp3.name}",
            "clip": seg.get("clip"),
            "url": seg.get("url"),
            "audioDurationSec": round(audio_sec, 3),
            "startFrame": current_frame,
            "durationInFrames": duration_frames,
            "audioDelayFrames": audio_delay_frames,
        }
        timings.append(entry)
        print(
            f"[{seg['id']}] audio={audio_sec:.2f}s | start={current_frame} | frames={duration_frames} ({duration_frames/FPS:.2f}s)"
        )
        current_frame += duration_frames + gap_frames

    total_frames = current_frame - gap_frames
    payload = {
        "fps": FPS,
        "width": 1920,
        "height": 1080,
        "voice": VOICE,
        "rate": RATE,
        "totalDurationFrames": total_frames,
        "totalDurationSec": round(total_frames / FPS, 2),
        "segments": timings,
    }
    TIMINGS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {TIMINGS_PATH} | Total duration: {payload['totalDurationSec']}s ({total_frames} frames)")


if __name__ == "__main__":
    asyncio.run(main())
