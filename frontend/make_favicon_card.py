#!/usr/bin/env python3
"""RefLens.io の favicon.svg / favicon-card.png (512x512) / favicon.ico を生成するスクリプト。

初代コンパスマーク（外周リング＋コンパス針＋ピボット）をフラット単色（#4338ca）で復刻し、
全体に「ちょっと角がある」印象を与えたミニマルマーク。
  - タイル角は小さめの角丸（rx=8）
  - 針はストロークなしの鋭いカイト形（尖ったティップ）
  - 中心ピボットはダイヤ（回転させた正方形）
"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PUBLIC_DIR = ROOT / 'public'
PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

SVG_PATH = PUBLIC_DIR / 'favicon.svg'
PNG_PATH = PUBLIC_DIR / 'favicon-card.png'
ICO_PATH = PUBLIC_DIR / 'favicon.ico'

INDIGO = (67, 56, 202, 255)        # #4338ca
WHITE = (255, 255, 255, 255)       # #ffffff
NEEDLE_SOUTH = (255, 255, 255, 77)  # 白 30%（針の南側半分）
CARD_BG = (15, 17, 22, 255)        # #0f1116

# --- ジオメトリ（64ユニット座標系） ---
TILE_RX = 8.0             # タイル角丸半径（ちょっと角がある）
RING_R_OUT = 20.0         # コンパス外周リングの外縁
RING_R_IN = 17.0          # コンパス外周リングの内縁
NEEDLE_NE = (42.0, 22.0)  # 針の北ティップ
NEEDLE_SW = (22.0, 42.0)  # 針の南ティップ
NEEDLE_SE = (36.0, 36.0)  # 針の南東ウェスト
NEEDLE_NW = (28.0, 28.0)  # 針の北西ウェスト
CENTER = (32.0, 32.0)
PIVOT = [(32.0, 29.7), (34.3, 32.0), (32.0, 34.3), (29.7, 32.0)]  # ダイヤピボット

svg_content = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <rect x="2" y="2" width="60" height="60" rx="8" fill="#4338ca"/>
  <circle cx="32" cy="32" r="18.5" stroke="#ffffff" stroke-width="3"/>
  <polygon points="22,42 36,36 32,32 28,28" fill="#ffffff" fill-opacity="0.3"/>
  <polygon points="42,22 36,36 32,32 28,28" fill="#ffffff"/>
  <polygon points="32,29.7 34.3,32 32,34.3 29.7,32" fill="#ffffff"/>
</svg>
"""
SVG_PATH.write_text(svg_content.strip() + '\n', encoding='utf-8')
print(f'生成: {SVG_PATH}')


def render_mark(size: int, *, inset_units: float = 2.0, bg_fill=None) -> Image.Image:
    """8x SSAA でフラットなコンパスマークをラスタライズする。"""
    ssaa = 8
    canvas = size * ssaa
    bg = bg_fill if bg_fill is not None else (0, 0, 0, 0)
    im = Image.new('RGBA', (canvas, canvas), bg)
    draw = ImageDraw.Draw(im)

    # 64ユニット座標系を canvas へマッピング
    span = canvas - 2 * (inset_units / 64.0) * canvas
    scale = span / 60.0
    origin = (canvas - 60.0 * scale) / 2.0

    def pt(x: float, y: float) -> tuple[float, float]:
        return (origin + (x - 2.0) * scale, origin + (y - 2.0) * scale)

    # ちょっと角があるタイル
    x0, y0 = pt(2.0, 2.0)
    x1, y1 = pt(62.0, 62.0)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=TILE_RX * scale, fill=INDIGO)

    # コンパス外周リング（2円の差分でクリスプに描く）
    cx, cy = pt(*CENTER)
    ro = RING_R_OUT * scale
    ri = RING_R_IN * scale
    draw.ellipse([cx - ro, cy - ro, cx + ro, cy + ro], fill=WHITE)
    draw.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], fill=INDIGO)

    # 針の南側半分（白30%）は別レイヤーへ描いてアルファ合成する
    south = Image.new('RGBA', (canvas, canvas), (0, 0, 0, 0))
    sd = ImageDraw.Draw(south)
    sd.polygon([pt(*NEEDLE_SW), pt(*NEEDLE_SE), pt(*CENTER), pt(*NEEDLE_NW)], fill=NEEDLE_SOUTH)
    im = Image.alpha_composite(im, south)
    draw = ImageDraw.Draw(im)

    # 針の北側半分（ベタ白の鋭いカイト）
    draw.polygon([pt(*NEEDLE_NE), pt(*NEEDLE_SE), pt(*CENTER), pt(*NEEDLE_NW)], fill=WHITE)
    # ダイヤピボット
    draw.polygon([pt(*p) for p in PIVOT], fill=WHITE)

    return im.resize((size, size), Image.Resampling.LANCZOS)


# favicon-card.png (512x512)
card_img = render_mark(512, inset_units=4.0, bg_fill=CARD_BG)
card_img.save(PNG_PATH, format='PNG', optimize=True)
print(f'生成: {PNG_PATH}')

# favicon.ico (16x16, 32x32, 48x48)
ico_48 = render_mark(48, inset_units=2.0)
ico_32 = render_mark(32, inset_units=2.0)
ico_16 = render_mark(16, inset_units=2.0)
ico_48.save(ICO_PATH, format='ICO', sizes=[(16, 16), (32, 32), (48, 48)], append_images=[ico_32, ico_16])
print(f'生成: {ICO_PATH}')
