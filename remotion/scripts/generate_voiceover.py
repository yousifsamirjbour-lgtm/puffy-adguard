import asyncio
import json
import math
from pathlib import Path

import edge_tts
from mutagen.mp3 import MP3

FPS = 30
VOICE = "en-US-BrianNeural"
FALLBACK_VOICE = "en-US-AndrewMultilingualNeural"
RATE = "+24%"

REMOTION_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = REMOTION_DIR / "public" / "audio"
TIMINGS_PATH = REMOTION_DIR / "src" / "audioTimings.json"

SEGMENTS = [
    {
        "id": "intro",
        "title": "Puffy AdGuard",
        "subtitle": "Internal Creative QA & Compliance Workflow",
        "url": "https://puffyai.duckdns.org",
        "min_sec": 7.5,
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
        "min_sec": 26.0,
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
        "min_sec": 12.0,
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
        "min_sec": 14.0,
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
        "min_sec": 8.0,
        "text": (
            "Model-agnostic, containerized, and ready to swap in internal guidelines. "
            "Try it live at puffyai.duckdns.org."
        ),
    },
]


async def synthesize_clip(text: str, out_path: Path) -> None:
    for voice in (VOICE, FALLBACK_VOICE):
        try:
            communicate = edge_tts.Communicate(text, voice=voice, rate=RATE)
            await communicate.save(str(out_path))
            if out_path.exists() and out_path.stat().st_size > 1000:
                return
        except Exception as exc:
            print(f"Voice {voice} failed ({exc}), trying fallback...")
    raise RuntimeError(f"Failed to synthesize audio for {out_path.name}")


async def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    TIMINGS_PATH.parent.mkdir(parents=True, exist_ok=True)

    current_frame = 0
    gap_frames = 12  # 0.4s breathing room between segments
    timings = []

    for seg in SEGMENTS:
        mp3_path = AUDIO_DIR / f"{seg['id']}.mp3"
        await synthesize_clip(seg["text"], mp3_path)
        audio_sec = float(MP3(str(mp3_path)).info.length)
        seg_sec = audio_sec + 0.5
        duration_frames = math.ceil(seg_sec * FPS)

        entry = {
            "id": seg["id"],
            "title": seg["title"],
            "subtitle": seg["subtitle"],
            "audioFile": f"audio/{mp3_path.name}",
            "clip": seg.get("clip"),
            "url": seg.get("url"),
            "audioDurationSec": round(audio_sec, 3),
            "startFrame": current_frame,
            "durationInFrames": duration_frames,
            "audioDelayFrames": 6,  # 0.2s lead-in so speech never clips at boundary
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
        "totalDurationFrames": total_frames,
        "totalDurationSec": round(total_frames / FPS, 2),
        "segments": timings,
    }
    TIMINGS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {TIMINGS_PATH} | Total duration: {payload['totalDurationSec']}s ({total_frames} frames)")


if __name__ == "__main__":
    asyncio.run(main())
