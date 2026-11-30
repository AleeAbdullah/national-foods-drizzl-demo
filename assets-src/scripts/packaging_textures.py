"""Build the packaging print textures with Pillow, qrcode and zxing-cpp."""

import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets-src"
REFERENCE = SOURCE / "reference"
SACHET_TEXTURES = ROOT / "public/textures/sachet"
URL = "https://example.com/drizzl-trial"
FONT_DIR = Path("/System/Library/Fonts/Supplemental")

# Name, reference image, atlas origin, print size, source corners (TL TR BR BL).
BOX_PANELS = (
    ("Front", 1, (12, 12), (654, 895), ((239, 52), (812, 65), (812, 876), (239, 947))),
    ("Back", 2, (678, 12), (654, 895), ((176, 53), (825, 53), (825, 947), (176, 947))),
    ("Left", 3, (1344, 12), (154, 895), ((426, 53), (574, 53), (574, 947), (426, 947))),
    ("Right", 4, (1510, 12), (154, 895), ((426, 53), (574, 53), (574, 947), (426, 947))),
)
ATLAS_SIZE = (2048, 1024)
ORANGE_SWATCH = (1700, 16)


def straighten(image, size, corners):
    from PIL import Image

    # Inverse homography from output pixels to the photographed quadrilateral.
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = corners
    dx1, dx2, dx3 = x1 - x2, x3 - x2, x0 - x1 + x2 - x3
    dy1, dy2, dy3 = y1 - y2, y3 - y2, y0 - y1 + y2 - y3
    determinant = dx1 * dy2 - dx2 * dy1
    g = (dx3 * dy2 - dx2 * dy3) / determinant
    h = (dx1 * dy3 - dx3 * dy1) / determinant
    width, height = size
    coefficients = (
        (x1 - x0 + g * x1) / width, (x3 - x0 + h * x3) / height, x0,
        (y1 - y0 + g * y1) / width, (y3 - y0 + h * y3) / height, y0,
        g / width, h / height,
    )
    return image.transform(size, Image.Transform.PERSPECTIVE, coefficients, Image.Resampling.BICUBIC)


def box_atlas():
    from PIL import Image

    front = Image.open(REFERENCE / "national-biryani-box-1.jpg").convert("RGB")
    swatch = list(front.crop((277, 166, 340, 211)).get_flattened_data())
    orange = tuple(round(median(channel)) for channel in zip(*swatch))
    atlas = Image.new("RGB", ATLAS_SIZE, orange)
    for _, number, (x, y), (width, height), corners in BOX_PANELS:
        image = Image.open(REFERENCE / f"national-biryani-box-{number}.jpg").convert("RGB")
        panel = straighten(image, (width, height), corners)
        # Extrude the print beyond each UV island for filtered sampling.
        padded = panel.transform(
            (width + 12, height + 12), Image.Transform.AFFINE, (1, 0, -6, 0, 1, -6)
        )
        padded.paste(panel.crop((0, 0, width, 1)).resize((width, 6)), (6, 0))
        padded.paste(panel.crop((0, height - 1, width, height)).resize((width, 6)), (6, height + 6))
        padded.paste(padded.crop((6, 0, 7, height + 12)).resize((6, height + 12)), (0, 0))
        padded.paste(padded.crop((width + 5, 0, width + 6, height + 12)).resize((6, height + 12)), (width + 6, 0))
        atlas.paste(padded, (x - 6, y - 6))
    atlas.save(SOURCE / "national-biryani-atlas.jpg", quality=94, subsampling=0)


def sachet_artwork():
    from PIL import Image, ImageDraw, ImageFont
    import qrcode

    SACHET_TEXTURES.mkdir(parents=True, exist_ok=True)
    art = Image.open(SOURCE / "drizzl-sachet-art.png").convert("RGB")
    assert art.size == (1070, 1470), "Update the panel coordinates if the source artwork changes"
    regular = FONT_DIR / "Arial.ttf"
    bold = FONT_DIR / "Arial Bold.ttf"

    # Keep the caption in both front variants so replacing the QR is a single paste.
    draw = ImageDraw.Draw(art)
    draw.rectangle((307, 997, 762, 1401), fill="white")
    caption = ImageFont.truetype(bold, 29)
    draw.text((535, 1316), "Scan for recipes + your", fill="#14322a", font=caption, anchor="mt")
    draw.text((535, 1351), "re-purchase voucher", fill="#14322a", font=caption, anchor="mt")
    art.save(SACHET_TEXTURES / "front-no-qr.png", optimize=True)

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=4)
    qr.add_data(URL)
    code = qr.make_image(fill_color="black", back_color="white").get_image()
    code.save(SACHET_TEXTURES / "qr.png")
    art.paste(code, (535 - code.width // 2, 1009))
    final_front = SACHET_TEXTURES / "front.png"
    art.save(final_front, optimize=True)
    verify_qr(SACHET_TEXTURES / "qr.png")
    verify_qr(final_front)

    # Reuse the generated brand lockup and a few illustration details on the reverse.
    mint = (11, 237, 163)
    back = Image.new("RGB", (1070, 1470), mint)
    for crop, size, position in [
        ((206, 45, 850, 443), (564, 349), (334, 158)),
        ((846, 73, 1069, 280), (182, 169), (22, 1010)),
        ((8, 1066, 252, 1380), (180, 232), (814, 1050)),
    ]:
        piece = art.crop(crop)
        mask = Image.new("L", piece.size)
        # The bright green ground is much lighter than the green ink in the lockup.
        alpha = [max(0, min(255, round(max(r - 30, 214 - g, 130 - b, b - 190) * 14)))
                 for r, g, b in piece.get_flattened_data()]
        mask.putdata(alpha)
        back.paste(piece.resize(size, Image.Resampling.LANCZOS), position,
                   mask.resize(size, Image.Resampling.LANCZOS))
    draw = ImageDraw.Draw(back)
    draw.text((626, 638), "PERI PERI", anchor="mt", fill="#133527", font=ImageFont.truetype(bold, 96))
    draw.text((626, 775), "Give desi food a global twist", anchor="mt", fill="#133527",
              font=ImageFont.truetype(regular, 40))
    draw.line((365, 896, 890, 896), fill="#133527", width=3)
    draw.text((626, 957), "TRY IT WITH", anchor="mt", fill="#133527", font=ImageFont.truetype(bold, 40))
    draw.text((626, 1023), "Fries  ·  Tikka  ·  Rolls", anchor="mt", fill="#133527",
              font=ImageFont.truetype(regular, 39))
    back.save(SACHET_TEXTURES / "back.jpg", quality=94, subsampling=0)


def verify_qr(path):
    from PIL import Image
    import zxingcpp

    decoded = zxingcpp.read_barcode(Image.open(path))
    assert decoded and decoded.text == URL, f"QR verification failed for {path}"
    print(f"{path.name} decodes to {decoded.text}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--box"]:
        box_atlas()
    elif sys.argv[1:] == ["--sachet"]:
        sachet_artwork()
    elif not sys.argv[1:]:
        box_atlas()
        sachet_artwork()
    else:
        raise SystemExit("Expected --box, --sachet, or no argument for both")
