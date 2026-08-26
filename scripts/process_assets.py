import numpy as np
from PIL import Image
from scipy.ndimage import label
import os

SRC = os.path.expanduser("~/Downloads")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)


def remove_bg(im, tol=20):
    im = im.convert("RGBA")
    arr = np.array(im).astype(np.int16)
    h, w = arr.shape[:2]
    rgb = arr[:, :, :3]
    seed = rgb[0, 0].astype(np.int16)
    diff = np.abs(rgb - seed).max(axis=2)
    bgish = diff <= tol
    lbl, n = label(bgish)
    border_labels = set(lbl[0, :]) | set(lbl[-1, :]) | set(lbl[:, 0]) | set(lbl[:, -1])
    border_labels.discard(0)
    mask = np.isin(lbl, list(border_labels))
    out = np.array(im)
    out[mask, 3] = 0
    return Image.fromarray(out, "RGBA")


def trim(im):
    arr = np.array(im)
    alpha = arr[:, :, 3]
    ys, xs = np.where(alpha > 8)
    if len(ys) == 0:
        return im
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return im.crop((x0, y0, x1, y1))


def save_scaled(im, path, target_h):
    im = trim(remove_bg(im))
    scale = target_h / im.height
    w = max(1, round(im.width * scale))
    h = target_h
    im = im.resize((w, h), Image.NEAREST)
    im.save(path)
    print(f"saved {path}  {im.width}x{im.height}")


def crop_grid(im, rows, cols, top_margin_frac=0.0):
    w, h = im.size
    cw, ch = w // cols, h // rows
    top_pad = int(ch * top_margin_frac)
    panels = []
    for r in range(rows):
        for c in range(cols):
            panels.append(im.crop((c * cw, r * ch + top_pad, (c + 1) * cw, (r + 1) * ch)))
    return panels


SPRITE_H = 46  # on-screen sprite height in px (player hitbox is 42px tall)

# ---------- character sheets: 6 panels each ----------
# order: front, back, right_a, right_b, left_a, left_b
names = ["front", "back", "right_a", "right_b", "left_a", "left_b"]

boy_sheet = Image.open(os.path.join(SRC, "1.jpeg"))
girl_sheet = Image.open(os.path.join(SRC, "2.jpeg"))

for prefix, sheet in [("boy", boy_sheet), ("girl", girl_sheet)]:
    panels = crop_grid(sheet, 2, 3, top_margin_frac=0.14)
    for name, panel in zip(names, panels):
        save_scaled(panel, os.path.join(OUT, f"{prefix}_{name}.png"), SPRITE_H)

# ---------- ground tiles (top edge + fill), 2 tiles side by side ----------
tile_sheet = Image.open(os.path.join(SRC, "Gemini_Generated_Image_oxdwzuoxdwzuoxdw.png")).convert("RGBA")
tw, th = tile_sheet.size
half = tw // 2
top_tile = tile_sheet.crop((0, 0, half, th))
fill_tile = tile_sheet.crop((half, 0, tw, th))
TILE_PX = 40  # on-screen tile size

for name, tile in [("tile_top", top_tile), ("tile_fill", fill_tile)]:
    t = remove_bg(tile) if False else tile.convert("RGBA")  # tiles are meant to be opaque squares, keep as-is
    t = t.resize((TILE_PX, TILE_PX), Image.NEAREST)
    t.save(os.path.join(OUT, f"{name}.png"))
    print(f"saved {name}.png {TILE_PX}x{TILE_PX}")

# ---------- single props ----------
def save_prop(fname, outname, target_h):
    im = Image.open(os.path.join(SRC, fname))
    save_scaled(im, os.path.join(OUT, outname), target_h)

save_prop("5ca33689-4757-484b-9f5b-54818c226f55.jpeg", "flag.png", 100)
save_prop("ee1121d0-6c2e-4a9f-b7ab-c54ddbafe194.jpeg", "switch.png", 20)
save_prop("Gemini_Generated_Image_ynbt5synbt5synbt.png", "elevator.png", 20)

# ---------- sky background (opaque, just resize to canvas) ----------
sky = Image.open(os.path.join(SRC, "Gemini_Generated_Image_q6qg11q6qg11q6qg.png")).convert("RGB")
sky = sky.resize((960, 540), Image.LANCZOS)
sky.save(os.path.join(OUT, "sky.png"))
print("saved sky.png 960x540")

print("done")
