import pathlib
from PIL import Image, ImageOps

for p in pathlib.Path("data/images").rglob("*"):
    if p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
        continue
    with Image.open(p) as original:
        img = ImageOps.exif_transpose(original)
    if max(img.size) <= 640:
        continue
    img.thumbnail((640, 640))
    if p.suffix.lower() in {".jpg", ".jpeg"}:
        img = img.convert("RGB")
    img.save(p, quality=80)

total = sum(p.stat().st_size for p in pathlib.Path("data/images").rglob("*") if p.is_file())
print(round(total / 1e6, 1), "MB")