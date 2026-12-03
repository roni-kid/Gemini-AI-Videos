"""Composite raw 3-angle character turnaround renders into 1920x1080 studio reference sheets."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\rocks\.gemini\antigravity\scratch\greatest-programming-language")
sys.path.insert(0, str(ROOT))
from scripts.common.config import CHARACTER_PALETTES, TURNAROUNDS_DIR


def load_font(size, bold=False):
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def main():
    font_lg = load_font(36, bold=True)
    font_sm = load_font(20, bold=False)

    taglines = {
        "python": "Relax. There's probably a library for that.",
        "cpp": "Move aside. Some of us actually care about performance.",
        "javascript": "Wait... why did that work?",
        "java": "Write once. Run anywhere. Remember that.",
        "csharp": "Let's make this competition a little more interesting.",
        "rust": "Safety isn't optional.",
        "c_lang": "You youngsters wouldn't exist without me.",
        "go_lang": "Less talking. More executing.",
    }

    for key in ["python", "cpp", "javascript", "java", "csharp", "rust", "c_lang", "go_lang"]:
        pal = CHARACTER_PALETTES[key]
        p_hero = TURNAROUNDS_DIR / f"_{key}_hero.png"
        p_face = TURNAROUNDS_DIR / f"_{key}_face.png"
        p_back = TURNAROUNDS_DIR / f"_{key}_back.png"
        if not (p_hero.exists() and p_face.exists() and p_back.exists()):
            print(f"[SKIP] Missing raw views for {key}")
            continue

        sheet = Image.new("RGB", (1920, 1080), (12, 16, 26))
        sheet.paste(Image.open(p_hero).convert("RGB"), (0, 0))
        sheet.paste(Image.open(p_face).convert("RGB"), (960, 0))
        sheet.paste(Image.open(p_back).convert("RGB"), (960, 540))

        draw = ImageDraw.Draw(sheet)
        accent = tuple(int(c * 255) for c in pal["accent"])
        draw.line([(960, 0), (960, 1080)], fill=accent, width=3)
        draw.line([(960, 540), (1920, 540)], fill=accent, width=3)

        draw.rectangle([(24, 952), (936, 1056)], fill=(10, 14, 24), outline=accent, width=2)
        draw.text((42, 962), f"{pal['name'].upper()}  //  {pal['height']:.2f}m", fill=(246, 250, 255), font=font_lg)
        draw.text((42, 1010), f'"{taglines[key]}"', fill=accent, font=font_sm)

        out = TURNAROUNDS_DIR / f"sheet_{key}.png"
        sheet.save(out)
        for p in (p_hero, p_face, p_back):
            p.unlink(missing_ok=True)
        print(f"[COMPOSED] {out.name}")


if __name__ == "__main__":
    main()
