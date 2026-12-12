import asyncio, json, random, subprocess, pathlib, yaml
from PIL import Image, ImageDraw, ImageFont
import edge_tts

W, H = 1080, 1920
OUT = pathlib.Path("output")
TMP = OUT / "tmp"
TMP.mkdir(parents=True, exist_ok=True)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
PALETTES = [((20, 20, 60), (200, 40, 120)), ((10, 60, 40), (240, 180, 40)),
            ((40, 10, 60), (40, 180, 220)), ((60, 20, 10), (250, 90, 60))]


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def gradient(c1, c2):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        col = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=col)
    return img


def wrap(text, font, draw, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_card(title, rank, name, blurb, path):
    img = gradient(*random.choice(PALETTES))
    d = ImageDraw.Draw(img)
    big = load_font(FONT_BOLD, 420)
    mid = load_font(FONT_BOLD, 90)
    small = load_font(FONT_REG, 52)
    d.text((W / 2, 520), f"#{rank}", font=big, fill="white", anchor="mm")
    y = 900
    for line in wrap(name, mid, d, W - 160):
        d.text((W / 2, y), line, font=mid, fill="white", anchor="mm")
        y += 110
    y += 40
    for line in wrap(blurb, small, d, W - 200):
        d.text((W / 2, y), line, font=small, fill=(230, 230, 230), anchor="mm")
        y += 70
    d.text((W / 2, 120), title.upper(), font=load_font(FONT_BOLD, 56),
           fill=(255, 255, 255), anchor="mm")
    img.save(path)


async def tts(text, voice, path):
    await edge_tts.Communicate(text, voice).save(str(path))


def duration(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(path)])
    return float(out)


def make_segment(img, audio, mp4):
    dur = duration(audio) + 0.4
    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-i", str(img), "-i", str(audio),
        "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
        "-r", "30", "-c:a", "aac", "-ar", "44100", "-t", f"{dur:.2f}",
        "-shortest", str(mp4)], check=True)


def shuffled_order(n):
    """Random reveal order that is never the plain 1..n sequence."""
    order = list(range(1, n + 1))
    while True:
        random.shuffle(order)
        if order != sorted(order):
            return order


async def main():
    cfg = yaml.safe_load(open("config/topics.yaml"))
    topic = random.choice(cfg["topics"])
    items = topic["items"][:6]
    n = len(items)
    seed = random.randint(0, 10**9)
    random.seed(seed)
    order = shuffled_order(n)  # e.g. [3, 2, 1, 4, 5]

    segments, narration = [], []
    intro = f"{topic['title']}. Let's count them down in a random order!"
    outro = "Which one would be number one for you? Follow for more."
    plan = [("intro", intro, None)]
    for rank in order:
        it = items[rank - 1]
        plan.append(("item", f"Number {rank}: {it['name']}. {it['blurb']}", (rank, it)))
    plan.append(("outro", outro, None))

    for i, (kind, text, meta) in enumerate(plan):
        img = TMP / f"card_{i}.png"
        aud = TMP / f"voice_{i}.mp3"
        seg = TMP / f"seg_{i}.mp4"
        if kind == "item":
            rank, it = meta
            render_card(topic["title"], rank, it["name"], it["blurb"], img)
        else:
            render_card(topic["title"], "", text, "", img)
        await tts(text, cfg["voice"], aud)
        make_segment(img, aud, seg)
        segments.append(seg)
        narration.append(text)

    concat = TMP / "list.txt"
    concat.write_text("\n".join(f"file '{s.name}'" for s in segments))
    final = OUT / "short.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(concat), "-c", "copy", str(final)],
                   check=True, cwd=TMP)

    meta = {
        "title": f"{topic['title']} #shorts",
        "description": " ".join(narration)[:4000] + "\n\n#shorts #ranking #top5",
        "tags": ["ranking", "top", "shorts", topic["category"]],
        "order_shown": order,
        "seed": seed,
    }
    (OUT / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    print(f"Created {final} with reveal order {order}")


if __name__ == "__main__":
    asyncio.run(main())
