import argparse
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

OUT_DIR = Path("output")
OUT_DIR.mkdir(parents=True, exist_ok=True)

EPISODES = {
    "ตอนที่ 3: มะม่วงสุกก่อนตัดสิน": [
        (["baitong"], "th-TH-PremwadeeNeural", "วันนี้ใบตองทำขนมมะม่วงสุกมาแบ่งทุกคนในหมู่บ้านครับ", "happy", "zoom_in"),
        (["uncle_po", "baitong"], "th-TH-NiwatNeural", "โธ่ มะม่วงหน้านี้เปรี้ยวเข็ดฟันแน่ อย่าไปกินเลย", "shock", "pan_right"),
        (["grandpa", "baitong"], "th-TH-NiwatNeural", "ลองชิมดูก่อนเถอะลุงโป อย่าเพิ่งตัดสินจากคำบอกเล่า", "smile", "zoom_out"),
        (["baitong", "khaopan"], "th-TH-PremwadeeNeural", "หวานหอมมากเลยครับ ข้าวปั้นก็ชอบนะ", "happy", "pan_left"),
        (["grandpa", "baitong"], "th-TH-NiwatNeural", "ข้อคิดวันนี้ ฟังหูไว้หู เช็กให้ชัดก่อนค่อยตัดสินครับ", "happy", "zoom_in"),
    ],
    "ตอนที่ 4: เงาในลำธาร": [
        (["baitong", "khaopan"], "th-TH-PremwadeeNeural", "เหมียว ข้าวปั้นเห็นสัตว์ประหลาดในน้ำด้วยครับ", "shock", "zoom_in"),
        (["uncle_po", "baitong"], "th-TH-NiwatNeural", "รีบหนีเร็ว เดี๋ยวมันกระโดดขึ้นมางับ", "shock", "pan_right"),
        (["grandpa", "baitong"], "th-TH-NiwatNeural", "ใจเย็นก่อน นั่นมันเงาของเจ้าเองยามต้องแดด", "smile", "zoom_out"),
        (["baitong", "khaopan"], "th-TH-PremwadeeNeural", "พอตั้งสติดูดี ๆ ก็ไม่น่ากลัวเลยครับ", "happy", "pan_left"),
    ],
    "ตอนที่ 5: เสียงกระซิบหน้าวัด": [
        (["uncle_po"], "th-TH-NiwatNeural", "เมื่อคืนลุงได้ยินเสียงโหยหวนตรงต้นไทรหน้าวัด", "shock", "pan_right"),
        (["baitong"], "th-TH-PremwadeeNeural", "เช้านี้ลองเดินไปดูด้วยกันไหมครับ", "smile", "zoom_in"),
        (["grandpa", "baitong"], "th-TH-NiwatNeural", "มีแต่สายลมลอดกิ่งไม้กับฝูงค้างคาวกินผลไม้เท่านั้นเอง", "smile", "zoom_out"),
        (["baitong", "khaopan"], "th-TH-PremwadeeNeural", "หายสงสัยแล้วครับ กลับบ้านกันเถอะ", "happy", "pan_left"),
    ],
}

OUTLINE = (28, 28, 28)
SKIN = (248, 210, 178)
CHEEK = (242, 130, 120)


def slugify_episode(title: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in title)
    return safe.strip("_") or "episode"


def draw_background(draw: ImageDraw.ImageDraw, w: int, h: int):
    # ท้องฟ้าสีฟ้า
    draw.rectangle([0, 0, w, 1200], fill=(138, 204, 228))
    # พื้นหญ้าสีเขียว
    draw.rectangle([0, 1200, w, h], fill=(116, 158, 86))
    # พระอาทิตย์
    draw.ellipse([780, 180, 960, 360], fill=(255, 206, 36))
    # เมฆ
    for cx, cy, s in [(240, 360, 1.0), (740, 560, 1.15), (420, 480, 0.7)]:
        draw.ellipse([cx - 90 * s, cy - 45 * s, cx + 90 * s, cy + 45 * s], fill=(250, 250, 250))
        draw.ellipse([cx - 50 * s, cy - 75 * s, cx + 50 * s, cy + 25 * s], fill=(250, 250, 250))
    # ต้นไม้ซ้าย-ขวา
    for tx in [40, 1040]:
        draw.rectangle([tx - 24, 960, tx + 24, 1260], fill=(120, 74, 42))
        draw.ellipse([tx - 150, 700, tx + 150, 1020], fill=(64, 128, 62), outline=OUTLINE, width=8)


def draw_face(draw: ImageDraw.ImageDraw, cx: int, cy: int, mood: str, glasses: bool = False, mustache: bool = False):
    # แก้มแดง
    draw.ellipse([cx - 105, cy + 12, cx - 55, cy + 44], fill=CHEEK)
    draw.ellipse([cx + 55, cy + 12, cx + 105, cy + 44], fill=CHEEK)
    # ตา
    if mood == "happy":
        draw.arc([cx - 80, cy - 40, cx - 25, cy + 5], 180, 360, fill=OUTLINE, width=10)
        draw.arc([cx + 25, cy - 40, cx + 80, cy + 5], 180, 360, fill=OUTLINE, width=10)
    else:
        draw.ellipse([cx - 65, cy - 30, cx - 40, cy - 5], fill=OUTLINE)
        draw.ellipse([cx + 40, cy - 30, cx + 65, cy - 5], fill=OUTLINE)
    # แว่นตา (ตาตะเกียง)
    if glasses:
        draw.ellipse([cx - 85, cy - 52, cx - 12, cy + 18], outline=OUTLINE, width=7)
        draw.ellipse([cx + 12, cy - 52, cx + 85, cy + 18], outline=OUTLINE, width=7)
        draw.line([cx - 12, cy - 17, cx + 12, cy - 17], fill=OUTLINE, width=7)
    # หนวด (ตาตะเกียง/ลุงโป)
    if mustache:
        draw.arc([cx - 50, cy + 18, cx, cy + 52], 180, 360, fill=OUTLINE, width=9)
        draw.arc([cx, cy + 18, cx + 50, cy + 52], 180, 360, fill=OUTLINE, width=9)
    # ปาก
    if mood == "shock":
        draw.ellipse([cx - 24, cy + 32, cx + 24, cy + 92], fill=(215, 72, 58), outline=OUTLINE, width=7)
    elif mood == "happy":
        draw.pieslice([cx - 42, cy + 20, cx + 42, cy + 90], 0, 180, fill=(215, 72, 58), outline=OUTLINE, width=7)
    else:
        draw.arc([cx - 34, cy + 24, cx + 34, cy + 68], 10, 170, fill=OUTLINE, width=8)


def draw_baitong(draw: ImageDraw.ImageDraw, cx: int, base_y: int, mood: str):
    # ขาและรองเท้า
    draw.line([cx - 42, base_y - 120, cx - 42, base_y - 25], fill=OUTLINE, width=14)
    draw.line([cx + 42, base_y - 120, cx + 42, base_y - 25], fill=OUTLINE, width=14)
    draw.ellipse([cx - 75, base_y - 38, cx - 18, base_y], fill=OUTLINE)
    draw.ellipse([cx + 18, base_y - 38, cx + 75, base_y], fill=OUTLINE)
    # แขน
    draw.line([cx - 95, base_y - 255, cx - 165, base_y - 165], fill=OUTLINE, width=14)
    draw.line([cx + 95, base_y - 255, cx + 165, base_y - 345], fill=OUTLINE, width=14)
    # ลำตัว (เสื้อเหลือง)
    draw.rounded_rectangle([cx - 95, base_y - 320, cx + 95, base_y - 110], radius=42, fill=(252, 192, 34), outline=OUTLINE, width=9)
    # หัว
    hy = base_y - 465
    draw.ellipse([cx - 145, hy - 145, cx + 145, hy + 145], fill=SKIN, outline=OUTLINE, width=9)
    # ผมและจุกใบไม้
    draw.pieslice([cx - 150, hy - 165, cx + 150, hy + 45], 180, 360, fill=OUTLINE)
    draw.ellipse([cx - 45, hy - 220, cx + 45, hy - 140], fill=OUTLINE)
    draw.polygon([(cx + 15, hy - 195), (cx + 95, hy - 255), (cx + 115, hy - 210), (cx + 35, hy - 165)], fill=(96, 178, 76), outline=OUTLINE, width=7)
    draw_face(draw, cx, hy + 15, mood)


def draw_grandpa(draw: ImageDraw.ImageDraw, cx: int, base_y: int, mood: str):
    # ขาและรองเท้า
    draw.line([cx - 50, base_y - 120, cx - 50, base_y - 25], fill=OUTLINE, width=14)
    draw.line([cx + 50, base_y - 120, cx + 50, base_y - 25], fill=OUTLINE, width=14)
    draw.ellipse([cx - 84, base_y - 38, cx - 22, base_y], fill=OUTLINE)
    draw.ellipse([cx + 22, base_y - 38, cx + 84, base_y], fill=OUTLINE)
    # แขน
    draw.line([cx - 115, base_y - 275, cx - 190, base_y - 180], fill=OUTLINE, width=14)
    draw.line([cx + 115, base_y - 275, cx + 185, base_y - 195], fill=OUTLINE, width=14)
    # ตะเกียงถือในมือ
    lx, ly = cx + 195, base_y - 140
    draw.arc([lx - 26, ly - 95, lx + 26, ly - 35], 180, 360, fill=OUTLINE, width=7)
    draw.rounded_rectangle([lx - 38, ly - 55, lx + 38, ly + 35], radius=16, fill=(255, 214, 62), outline=OUTLINE, width=8)
    draw.ellipse([lx - 14, ly - 32, lx + 14, ly + 12], fill=(255, 245, 190), outline=OUTLINE, width=5)
    # ลำตัว (เสื้อม่อฮ่อม + ผ้าขาวม้าแดงขาว)
    draw.rounded_rectangle([cx - 118, base_y - 350, cx + 118, base_y - 110], radius=38, fill=(38, 72, 138), outline=OUTLINE, width=9)
    draw.rectangle([cx - 112, base_y - 190, cx + 112, base_y - 145], fill=(205, 58, 52), outline=OUTLINE, width=6)
    for sx in range(cx - 85, cx + 90, 38):
        draw.rectangle([sx, base_y - 190, sx + 12, base_y - 145], fill=(248, 248, 248))
    # หัวและผมขาว
    hy = base_y - 490
    draw.ellipse([cx - 185, hy - 125, cx - 85, hy - 25], fill=(250, 250, 250), outline=OUTLINE, width=7)
    draw.ellipse([cx + 85, hy - 125, cx + 185, hy - 25], fill=(250, 250, 250), outline=OUTLINE, width=7)
    draw.ellipse([cx - 155, hy - 150, cx + 155, hy + 145], fill=SKIN, outline=OUTLINE, width=9)
    draw.ellipse([cx - 65, hy - 205, cx + 5, hy - 135], fill=(250, 250, 250), outline=OUTLINE, width=7)
    draw.ellipse([cx - 5, hy - 205, cx + 65, hy - 135], fill=(250, 250, 250), outline=OUTLINE, width=7)
    draw_face(draw, cx, hy + 12, mood, glasses=True, mustache=True)


def draw_uncle_po(draw: ImageDraw.ImageDraw, cx: int, base_y: int, mood: str):
    draw.line([cx - 46, base_y - 120, cx - 46, base_y - 25], fill=OUTLINE, width=14)
    draw.line([cx + 46, base_y - 120, cx + 46, base_y - 25], fill=OUTLINE, width=14)
    draw.ellipse([cx - 80, base_y - 38, cx - 20, base_y], fill=OUTLINE)
    draw.ellipse([cx + 20, base_y - 38, cx + 80, base_y], fill=OUTLINE)
    draw.line([cx - 102, base_y - 260, cx - 165, base_y - 170], fill=OUTLINE, width=14)
    draw.line([cx + 102, base_y - 260, cx + 165, base_y - 170], fill=OUTLINE, width=14)
    # เสื้อน้ำเงิน
    draw.rounded_rectangle([cx - 102, base_y - 335, cx + 102, base_y - 110], radius=38, fill=(52, 118, 188), outline=OUTLINE, width=9)
    # หัว
    hy = base_y - 475
    draw.ellipse([cx - 148, hy - 145, cx + 148, hy + 145], fill=SKIN, outline=OUTLINE, width=9)
    # หมวกแก๊ปสีเขียว
    draw.pieslice([cx - 155, hy - 175, cx + 155, hy - 15], 180, 360, fill=(38, 116, 98), outline=OUTLINE, width=9)
    draw.rounded_rectangle([cx - 155, hy - 105, cx + 215, hy - 72], radius=18, fill=(38, 116, 98), outline=OUTLINE, width=8)
    draw_face(draw, cx, hy + 20, mood, mustache=True)


def draw_khaopan(draw: ImageDraw.ImageDraw, cx: int, base_y: int, mood: str):
    orange = (248, 152, 54)
    # ลำตัว
    draw.ellipse([cx - 105, base_y - 220, cx + 105, base_y - 10], fill=orange, outline=OUTLINE, width=8)
    # หัว
    hy = base_y - 315
    # หูสามเหลี่ยม
    draw.polygon([(cx - 125, hy - 165), (cx - 140, hy - 75), (cx - 45, hy - 105)], fill=orange, outline=OUTLINE, width=8)
    draw.polygon([(cx + 125, hy - 165), (cx + 140, hy - 75), (cx + 45, hy - 105)], fill=orange, outline=OUTLINE, width=8)
    draw.ellipse([cx - 125, hy - 120, cx + 125, hy + 110], fill=orange, outline=OUTLINE, width=8)
    draw.ellipse([cx - 90, hy + 5, cx - 50, hy + 30], fill=CHEEK)
    draw.ellipse([cx + 50, hy + 5, cx + 90, hy + 30], fill=CHEEK)
    draw.line([cx - 70, hy - 25, cx - 30, hy - 25], fill=OUTLINE, width=8)
    draw.line([cx + 30, hy - 25, cx + 70, hy - 25], fill=OUTLINE, width=8)
    if mood == "shock":
        draw.ellipse([cx - 20, hy + 18, cx + 20, hy + 72], fill=(215, 72, 58), outline=OUTLINE, width=7)
    else:
        draw.arc([cx - 28, hy + 12, cx + 28, hy + 54], 0, 180, fill=OUTLINE, width=8)


DRAW_FN = {
    "baitong": draw_baitong,
    "grandpa": draw_grandpa,
    "uncle_po": draw_uncle_po,
    "khaopan": draw_khaopan,
}


def build_clean_frame(chars: list[str], mood: str, out_img: Path):
    w, h = 1080, 1920
    img = Image.new("RGB", (w, h), (138, 204, 228))
    draw = ImageDraw.Draw(img)
    draw_background(draw, w, h)

    if len(chars) == 1:
        DRAW_FN[chars[0]](draw, w // 2, 1520, mood)
    else:
        positions = [300, 780]
        for ch, px in zip(chars, positions):
            DRAW_FN[ch](draw, px, 1520, mood)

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
        z, x, y = f"1+0.06*on/{frames}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif mode == "zoom_out":
        z, x, y = f"1.06-0.06*on/{frames}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif mode == "pan_right":
        z, x, y = "1.05", f"(iw-iw/zoom)*on/{frames}", "(ih-ih/zoom)/2"
    else:
        z, x, y = "1.05", f"(iw-iw/zoom)*(1-on/{frames})", "(ih-ih/zoom)/2"
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s=1080x1920:fps={fps},format=yuv420p"


def render_episode(title: str) -> Path:
    scenes = EPISODES.get(title) or next(iter(EPISODES.values()))
    slug = slugify_episode(title)
    work_dir = OUT_DIR / slug
    work_dir.mkdir(parents=True, exist_ok=True)

    segments = []
    for idx, (chars, voice, line, mood, mode) in enumerate(scenes):
        frame_path = work_dir / f"clean_{idx}.png"
        audio_path = work_dir / f"voice_{idx}.mp3"
        seg_path = work_dir / f"seg_{idx}.mp4"

        build_clean_frame(chars, mood, frame_path)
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

    out = render_episode(args.title)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
