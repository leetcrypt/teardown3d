"""Fetch products/<slug>/recognition.json photo_url -> runs/<slug>/01-identify/photo.jpg (venv, Pillow).
A photo taken in the app is uploaded to products/<slug>/photo.jpg; when that file exists it is used and nothing is fetched."""
import io, json, sys
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stages/03-harvest"))
import harvest as H
prod, out = Path(sys.argv[1]), Path(sys.argv[2]) / "01-identify"
local = prod / "photo.jpg"
if local.exists():
    body = local.read_bytes()
else:
    u = json.loads((prod / "recognition.json").read_text())["photo_url"]
    assert H.allowed_url(u)
    code, _, body = H.Web().get(u)
    assert code == 200 and H.sniff(body) in ("jpg", "png", "webp"), (code, body[:20])
im = Image.open(io.BytesIO(body)).convert("RGBA")
bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im)
bg.thumbnail((1280, 1280)); out.mkdir(parents=True, exist_ok=True); bg.convert("RGB").save(out / "photo.jpg", quality=88)
