import argparse
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

ASSETS_DIR = Path("assets/characters")
OUT_DIR = Path("output")
OUT_DIR.mkdir(parents=True, exist_ok=True)

EPISODES = {
    "ตอนที่ 3: มะม่วงสุกก่อนตัดสิน": [
        ("baitong.png", (34, 139, 94), "th-TH-PremwadeeNeural", "วันนี้ใบตองทำขนมมะม่วงสุกมาแบ่งทุกคนในหมู่บ้านครับ", "zoom_in"),
        ("uncle_po.png", (180, 95, 45), "th-TH-NiwatNeural", "โธ่ มะม่วงหน้านี้เปรี้ยวเข็ดฟันแน่ อย่าไปกินเลย", "pan_right"),
        ("grandpa.png", (72, 96, 150), "th-TH-NiwatNeural", "ลองชิมดูก่อนเถอะลุงโป อย่าเพิ่งตัดสินจากคำบอกเล่า", "zoom_out"),
        ("khaopan.png", (210, 150, 50), "th-TH-PremwadeeNeural", "หวานหอมมากเลยครับ ข้าวปั้นก็ชอบนะ", "pan_left"),
    ],
    "ตอนที่ 4: เงาในลำธาร": [
        ("khaopan.png", (210, 150, 50), "th-TH-PremwadeeNeural", "เหมียว ข้าวปั้นเห็นสัตว์ประหลาดในน้ำด้วยครับ", "zoom_in"),
        ("uncle_po.png", (180, 95, 45), "th-TH-NiwatNeural", "รีบหนีเร็ว เดี๋ยวมันกระโดดขึ้นมางับ", "pan_right"),
        ("grandpa.png", (72, 96, 150), "th-TH-NiwatNeural", "ใจเย็นก่อน นั่นมันเงาของเจ้าเองยามต้องแดด", "zoom_out"),
        ("baitong.png", (34, 139, 94), "th-TH-PremwadeeNeural", "พอตั้งสติดูดี ๆ ก็ไม่น่ากลัวเลยครับ", "pan_left"),
    ],
    "ตอนที่ 5: เสียงกระซิบหน้าวัด": [
        ("uncle_po.png", (180, 95, 45), "th-TH-NiwatNeural", "เมื่อคืนลุงได้ยินเสียงโหยหวนตรงต้นไทรหน้าวัด", "pan_right"),
        ("baitong.png", (34, 139, 94), "th-TH-PremwadeeNeural", "เช้านี้ลองเดินไปดูด้วยกันไหมครับ", "zoom_in"),
        ("grandpa.png", (72, 96, 150), "th-TH-NiwatNeural", "มีแต่สายลมลอดกิ่งไม้กับฝูงค้างคาวกินผลไม้เท่านั้นเอง", "zoom_out"),
        ("khaopan.png", (210, 150, 50), "th-TH-PremwadeeNeural", "หายสงสัยแล้วครับ กลับบ้านกันเถอะ", "pan_left"),
    ],
}


def slugify_episode(title: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in title)
    return safe.strip("_") or "episode"


def build_clean_frame(char_filename: str, sky_color: tuple[int, int, int], out_img: Path):
    w, h = 1080, 1920
    img = Image.new("RGB", (w, h), (244, 238, 224))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, w, 1250], fill=sky_color)
    draw.rectangle([0, 1250, w, h], fill=(118, 178, 92))
    draw.ellipse([780, 140, 980, 340], fill=(255, 232, 140))

    char_path = ASSETS_DIR / char_filename
    if char_path.exists():
        char = Image.open(char_path).convert("RGBA")
        char.thumbnail((780, 1000))
        x = (w - char.width) // 2
        y = 1380 - char.height
        img.paste(char, (x, y), char)
    else:
        draw.ellipse([340, 760, 740, 1160], fill=(255, 248, 235), outline=sky_color, width=16)

    img.save(out_img)


def get_audio_duration(mp3_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(mp3_path),
        ],
        text=True,
    ).strip()
    return max(2.0, float(out))


def make_thai_tts(voice: str, text: str, mp3_path: Path):
    subprocess.run(
        ["edge-tts", "--voice", voice, "--text", text, "--write-media", str(mp3_path)],
        check=True,
    )


def ken_burns_filter(mode: str, duration: float, fps: int = 30) -> str:
    frames = max(30, int(duration * fps))
    if mode == "zoom_in":
        z, x, y = f"1+0.10*on/{frames}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif mode == "zoom_out":
        z, x, y = f"1.10-0.10*on/{frames}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif mode == "pan_right":
        z, x, y = "1.08", f"(iw-iw/zoom)*on/{frames}", "(ih-ih/zoom)/2"
    else:
        z, x, y = "1.08", f"(iw-iw/zoom)*(1-on/{frames})", "(ih-ih/zoom)/2"
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s=1080x1920:fps={fps},format=yuv420p"


def render_episode(title: str) -> Path:
    scenes = EPISODES.get(title) or next(iter(EPISODES.values()))
    slug = slugify_episode(title)
    work_dir = OUT_DIR / slug
    work_dir.mkdir(parents=True, exist_ok=True)

    segments = []
    for idx, (char_file, sky, voice, line, mode) in enumerate(scenes):
        frame_path = work_dir / f"clean_{idx}.png"
        audio_path = work_dir / f"voice_{idx}.mp3"
        seg_path = work_dir / f"seg_{idx}.mp4"

        build_clean_frame(char_file, sky, frame_path)
        make_thai_tts(voice, line, audio_path)
        dur = get_audio_duration(audio_path)

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(frame_path),
                "-i",
                str(audio_path),
                "-vf",
                ken_burns_filter(mode, dur),
                "-t",
                str(dur),
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-pix_fmt",
                "yuv420p",
                str(seg_path),
            ],
            check=True,
        )
        segments.append(seg_path)

    concat_file = work_dir / "concat.txt"
    concat_file.write_text("\n".join(f"file '{p.name}'" for p in segments), encoding="utf-8")

    final_video = OUT_DIR / f"{slug}_no_sub.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            str(final_video),
        ],
        check=True,
    )
    return final_video


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", default=os.getenv("EPISODE_TITLE", "ตอนที่ 3: มะม่วงสุกก่อนตัดสิน"))
    args = parser.parse_args()

    os.makedirs(ASSETS_DIR, exist_ok=True)
    out = render_episode(args.title)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()

