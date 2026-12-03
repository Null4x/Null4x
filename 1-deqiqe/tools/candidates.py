"""Hər kadr üçün Commons namizədlərini toplayır və kontakt vərəqi düzəldir."""
import json, sys, time, io, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from commons import search, UA

ep = sys.argv[1]
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
shots = json.load(open(Path(__file__).parent / "shots.json"))[ep]
allc = {}
for sid, q in shots:
    cands = []
    for kind in ("video", "image"):
        try:
            for c in search(q, kind, 8):
                c["kind"] = kind
                if (c["w"] or 0) >= (1280 if kind == "video" else 1600):
                    cands.append(c)
        except Exception as e:
            print("ERR", sid, kind, e)
        time.sleep(1.5)
    allc[sid] = cands[:10]
    # kontakt vərəqi
    tiles = []
    for i, c in enumerate(allc[sid]):
        try:
            req = urllib.request.Request(c["thumb"], headers={"User-Agent": UA})
            im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=60).read())).convert("RGB")
            im.thumbnail((320, 240))
        except Exception:
            im = Image.new("RGB", (320, 180), "gray")
        t = Image.new("RGB", (320, 270), "black"); t.paste(im, (0, 0))
        d = ImageDraw.Draw(t)
        d.text((4, 244), f"{i} {c['kind'][0].upper()} {c['w']}x{c['h']} {round(c['dur'] or 0)}s {c['license']}", fill="yellow")
        tiles.append(t); time.sleep(0.5)
    if tiles:
        sheet = Image.new("RGB", (320 * 5, 270 * ((len(tiles) + 4) // 5)), "black")
        for i, t in enumerate(tiles):
            sheet.paste(t, ((i % 5) * 320, (i // 5) * 270))
        sheet.save(out / f"{sid}.jpg", quality=80)
    print(sid, q, len(allc[sid]), flush=True)
json.dump(allc, open(out / "candidates.json", "w"), ensure_ascii=False, indent=1)
