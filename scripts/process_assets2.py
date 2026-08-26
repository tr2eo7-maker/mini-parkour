"""2차 에셋 배치 처리: 애니메이션 시트·타일·스위치·승강 발판.

입력(다운로드 폴더):
  af9ca495-...jpeg                 남자 옆모습 시트 2x3 (walk1-4, jump, fall)
  Gemini_..._h2l1s5h2l1s5h2l1.png        남자 정면 시트 2x3 (idleA, idleB, smile / pocket, back, victory)
  Gemini_..._icn2v6icn2v6icn2.png        여자 옆모습 시트 2x3
  Gemini_..._raod1sraod1sraod.png        여자 정면 시트 1x4 (idleA, idleB, back, victory)
  Gemini_..._i47l2bi47l2bi47l.png        스위치 2패널 (off, on)
  Gemini_..._u0f5cnu0f5cnu0f5.png        승강 발판
  Gemini_..._aimu14aimu14aimu.png        잔디 스트립
  Gemini_..._fg5k6mfg5k6mfg5k.png        흙 타일 3x3 (재생성 오면 dirt만 다시 실행)
"""
import numpy as np
from PIL import Image
from scipy.ndimage import label
import os

SRC = os.path.expanduser("~/Downloads")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)

SPRITE_H = 46  # 기준 키(픽셀). 시트 전체가 이 기준으로 같은 배율로 축소된다.


def remove_bg(im, tol=22):
    im = im.convert("RGBA")
    arr = np.array(im).astype(np.int16)
    rgb = arr[:, :, :3]
    seed = rgb[2, 2].astype(np.int16)
    diff = np.abs(rgb - seed).max(axis=2)
    bgish = diff <= tol
    lbl, _ = label(bgish)
    border = set(lbl[0, :]) | set(lbl[-1, :]) | set(lbl[:, 0]) | set(lbl[:, -1])
    border.discard(0)
    mask = np.isin(lbl, list(border))
    out = np.array(im)
    out[mask, 3] = 0
    return Image.fromarray(out, "RGBA")


def trim(im):
    arr = np.array(im)
    ys, xs = np.where(arr[:, :, 3] > 8)
    if len(ys) == 0:
        return im
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def crop_grid(im, rows, cols, inset=0):
    w, h = im.size
    cw, ch = w // cols, h // rows
    return [
        im.crop((c * cw + inset, r * ch + inset, (c + 1) * cw - inset, (r + 1) * ch - inset))
        for r in range(rows) for c in range(cols)
    ]


def process_sheet(path, rows, cols, names, prefix, ref_index, tol=22, inset=0):
    """시트 전체를 같은 배율로 축소해 프레임 간 비례를 유지한다."""
    sheet = Image.open(os.path.join(SRC, path))
    panels = [trim(remove_bg(p, tol)) for p in crop_grid(sheet, rows, cols, inset)]
    scale = SPRITE_H / panels[ref_index].height
    for name, p in zip(names, panels):
        if name is None:
            continue
        w = max(1, round(p.width * scale))
        h = max(1, round(p.height * scale))
        p = p.resize((w, h), Image.NEAREST)
        p.save(os.path.join(OUT, f"{prefix}_{name}.png"))
        print(f"{prefix}_{name}.png  {w}x{h}")


# ---------- 캐릭터 ----------
side_names = ["walk1", "walk2", "walk3", "walk4", "jump", "fall"]
process_sheet("af9ca495-e71e-4800-ac24-264cfc30f1b6.jpeg", 2, 3, side_names, "boy", 0, tol=30, inset=10)
process_sheet("Gemini_Generated_Image_icn2v6icn2v6icn2.png", 2, 3, side_names, "girl", 0, tol=22, inset=14)

# 남자 정면: idleA, idleB, smile(버림) / pocket(버림), back, victory
process_sheet("Gemini_Generated_Image_h2l1s5h2l1s5h2l1.png", 2, 3,
              ["idle", "idle2", None, None, "back", "victory"], "boy", 0, tol=26, inset=4)
# 여자 정면: idleA, idleB(버림), back, victory
process_sheet("Gemini_Generated_Image_raod1sraod1sraod.png", 1, 4,
              ["idle", None, "back", "victory"], "girl", 0, tol=22, inset=4)

# ---------- 스위치 ----------
sw = Image.open(os.path.join(SRC, "Gemini_Generated_Image_i47l2bi47l2bi47l.png"))
for name, panel in zip(["switch_off", "switch_on"], crop_grid(sw, 1, 2, inset=20)):
    p = trim(remove_bg(panel, 22))
    p = p.resize((72, max(1, round(p.height * 72 / p.width))), Image.NEAREST)
    p.save(os.path.join(OUT, f"{name}.png"))
    print(f"{name}.png  {p.width}x{p.height}")

# ---------- 승강 발판 ----------
el = Image.open(os.path.join(SRC, "Gemini_Generated_Image_u0f5cnu0f5cnu0f5.png"))
w, h = el.size
el = el.crop((0, int(h * 0.2), w, int(h * 0.62)))  # 판자 영역만, 하단 워터마크 배제
p = trim(remove_bg(el, 22))
p = p.resize((96, max(1, round(p.height * 96 / p.width))), Image.NEAREST)
p.save(os.path.join(OUT, "elevator.png"))
print(f"elevator.png  {p.width}x{p.height}")

# ---------- 잔디 스트립 ----------
gr = Image.open(os.path.join(SRC, "Gemini_Generated_Image_aimu14aimu14aimu.png"))
w, h = gr.size
gr = gr.crop((0, 0, w - 160, h))  # 오른쪽 워터마크 배제
p = trim(remove_bg(gr, 18))
scale = 40 / p.height
p = p.resize((max(1, round(p.width * scale)), 40), Image.NEAREST)
p.save(os.path.join(OUT, "grass.png"))
print(f"grass.png  {p.width}x{p.height}")

# ---------- 흙 타일 (재생성 전 임시: 3x3의 가운데 칸에서 경계선 안쪽만) ----------
dirt_src = "Gemini_Generated_Image_fg5k6mfg5k6mfg5k.png"
if os.path.exists(os.path.join(SRC, dirt_src)):
    dt = Image.open(os.path.join(SRC, dirt_src)).convert("RGB")
    w, h = dt.size
    cw, ch = w // 3, h // 3
    inset = 14
    center = dt.crop((cw + inset, ch + inset, 2 * cw - inset, 2 * ch - inset))
    center = center.resize((40, 40), Image.NEAREST)
    center.save(os.path.join(OUT, "dirt.png"))
    print("dirt.png  40x40 (임시: 재생성본 오면 process_dirt.py로 교체)")

print("done")
