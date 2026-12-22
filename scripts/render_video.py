import asyncio
import os
import subprocess
from pathlib import Path
import edge_tts
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path("output")
OUT_DIR.mkdir(exist_ok=True)

title = os.environ.get("VIDEO_TITLE", "Fakta Singkat")
ratio = os.environ.get("VIDEO_RATIO", "9:16")
voice = os.environ.get("VOICE_NAME", "id-ID-ArdiNeural")

RATIO_MAP = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "1:1": (1080, 1080),
}
width, height = RATIO_MAP.get(ratio, (1080, 1920))

def build_script(topic: str) -> str:
    # Placeholder otomatis: ganti bagian ini dengan panggilan API LLM bila ingin naskah variatif
    return (
        f"Tahukah kamu tentang {topic}? "
        f"Dalam satu menit, kita bahas poin paling penting dari {topic} "
        f"yang sering terlewat. Simpan video ini agar tidak lupa."
    )

script_text = build_script(title)
audio_path = OUT_DIR / "voice.mp3"
slide_path = OUT_DIR / "slide.png"
final_path = OUT_DIR / "final.mp4"

# 1. Buat audio TTS
async def make_audio():
    comm = edge_tts.Communicate(script_text, voice)
    await comm.save(str(audio_path))

asyncio.run(make_audio())

# 2. Buat visual dasar sesuai rasio (fallback tanpa ketergantungan aset eksternal)
img = Image.new("RGB", (width, height), (17, 24, 39))
draw = ImageDraw.Draw(img)
font = ImageFont.load_default()
draw.text((80, height // 2 - 40), title[:80], fill=(249, 250, 251), font=font)
img.save(slide_path)

# 3. Rakit video dengan efek zoom halus (Ken Burns) + audio
zoom_expr = "min(zoom+0.0008,1.15)"
vf = (
    f"zoompan=z='{zoom_expr}':d=125*30:s={width}x{height}:fps=30,"
    f"format=yuv420p"
)

cmd = [
    "ffmpeg", "-y",
    "-loop", "1", "-i", str(slide_path),
    "-i", str(audio_path),
    "-vf", vf,
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
    "-c:a", "aac", "-b:a", "128k",
    "-shortest",
    str(final_path),
]
subprocess.run(cmd, check=True)
