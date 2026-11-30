"""Bake the partner-prop artwork.

uv run --no-project --with pillow --with numpy --with zxing-cpp python assets-src/scripts/partner_textures.py
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import zxingcpp

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public/textures"
ART = ROOT / "assets-src/artwork/partner-props"
FONTS = Path("/System/Library/Fonts/Supplemental")
MINT, INK, PAPER, LIME, RED = "#a7e2c8", "#163e32", "#fff4db", "#dbed78", "#d45132"
SACHET = Image.open(PUBLIC / "sachet/front.png").convert("RGB")
QR = Image.open(PUBLIC / "sachet/qr.png").convert("RGB")
TERMS, CODE = "Valid 90 days", "DRZL-LHR-27"


def label(draw, xy, words, size, color=INK, face="Arial Bold", anchor="lt"):
    draw.text(xy, words, font=ImageFont.truetype(str(FONTS / f"{face}.ttf"), size),
              fill=color, anchor=anchor)


def decal(image, crop, position, width, angle=0):
    # Lift the approved lockup and ingredient illustrations off the sachet’s mint background.
    piece = SACHET.crop(crop).convert("RGBA")
    rgb = np.asarray(piece, dtype=np.int16)[:, :, :3]
    r, g, b = rgb.transpose(2, 0, 1)
    mask = np.clip(np.maximum.reduce([r - 32, 217 - g, 127 - b, b - 189]) * 12, 0, 255)
    piece.putalpha(Image.fromarray(mask.astype("uint8")))
    piece = piece.resize((width, round(piece.height * width / piece.width)), Image.Resampling.LANCZOS)
    if angle:
        piece = piece.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
    image.paste(piece, position, piece)


def lockup(image, x, y, width):
    decal(image, (207, 48, 847, 435), (x, y), width)


def chilli(image, x, y, width, angle=0):
    decal(image, (23, 59, 194, 361), (x, y), width, angle)


def lime(image, x, y, width):
    decal(image, (863, 81, 1062, 275), (x, y), width)


def webp(image, directory, name, lossless=False):
    image.save(directory / f"{name}.webp", quality=94, method=6, lossless=lossless)


def grain(size, base, seed, amount):
    rng = np.random.default_rng(seed)
    width, height = size
    x = np.linspace(0, 1, width)[None, :]
    y = np.linspace(0, 1, height)[:, None]
    texture = np.sin((y + .014*np.sin(12*x + 8*y)) * 350)
    texture += .5*np.cos(1475*y + 5*np.sin(7*x + 6*y))
    texture += .4*rng.normal(size=(height, width))
    rgb = np.array(base)[None, None, :] + (texture*amount)[:, :, None]
    return Image.fromarray(rgb.clip(0, 255).astype("uint8"))


def header(draw, color):
    label(draw, (82, 132), "9:41", 47, color)
    for k, height in enumerate((13, 20, 27, 34)):
        right = 867 + 16*k
        draw.rounded_rectangle((right, 169-height, right+10, 169), 4, fill=color)
    draw.arc((933, 138, 972, 177), 226, 314, fill=color, width=6)
    draw.arc((943, 149, 963, 169), 217, 323, fill=color, width=6)
    draw.ellipse((950, 165, 956, 171), fill=color)
    draw.rounded_rectangle((982, 139, 1036, 169), 7, outline=color, width=4)
    draw.rectangle((1037, 148, 1042, 160), fill=color)
    draw.rounded_rectangle((989, 146, 1029, 162), 3, fill=color)


def phone_scan():
    frame = grain((1080, 2340), (159, 127, 98), 25, 3.4)
    gradient = Image.new("L", (1, 2340))
    gradient.putdata([round(155 * abs((y-1040)/1350)**2) for y in range(2340)])
    shade = gradient.resize(frame.size)
    frame.paste("#191811", (0, 0, 1080, 2340), shade)
    pack = SACHET.resize((828, 1137), Image.Resampling.LANCZOS)
    alpha = Image.new("L", pack.size)
    ImageDraw.Draw(alpha).rounded_rectangle((0, 0, 827, 1136), 17, fill=255)
    shadow = Image.new("L", frame.size)
    shadow.paste(alpha, (157, 535))
    shadow = shadow.filter(ImageFilter.GaussianBlur(26))
    frame.paste("#20170e", (0, 0, 1080, 2340), shadow)
    frame.paste(pack, (126, 501), alpha)
    draw = ImageDraw.Draw(frame)
    draw.rectangle((0, 0, 1080, 352), fill="#142521")
    draw.rectangle((0, 1844, 1080, 2340), fill="#142521")
    header(draw, PAPER)
    label(draw, (540, 238), "Scan the trial pack", 65, PAPER, anchor="mt")
    for x, dx in ((358, 1), (722, -1)):
        for y, dy in ((1240, 1), (1546, -1)):
            draw.line((x, y + dy*54, x, y, x + dx*54, y), fill="#efffca", width=12, joint="curve")
    draw.rounded_rectangle((398, 1906, 682, 1982), 38, fill="#2b4338")
    label(draw, (540, 1945), "QR SCANNER", 32, LIME, anchor="mm")
    label(draw, (540, 2070), "Fit the QR code inside the frame", 44, PAPER, anchor="mt")
    draw.rounded_rectangle((379, 2294, 701, 2307), 7, fill=PAPER)
    return frame


def phone_voucher():
    image = Image.new("RGB", (1080, 2340), MINT)
    draw = ImageDraw.Draw(image)
    header(draw, INK)
    draw.ellipse((-171, 377, 1248, 1716), fill="#b8ebce")
    chilli(image, -24, 425, 195, -32)
    lime(image, 883, 434, 239)
    lockup(image, 292, 264, 496)
    label(draw, (540, 813), "Your re-purchase", 93, face="Arial Black", anchor="mt")
    label(draw, (540, 926), "voucher", 93, face="Arial Black", anchor="mt")
    draw.rounded_rectangle((60, 1122, 1020, 2018), 68, fill=PAPER, outline=INK, width=5)
    draw.line((126, 1542, 947, 1542), fill="#b8ba99", width=3)
    label(draw, (540, 1244), "Rs. 100 off", 127, color=RED, face="Arial Black", anchor="mt")
    label(draw, (540, 1402), "a full Drizz’l bottle", 63, anchor="mt")
    draw.rounded_rectangle((204, 1619, 876, 1764), 31, fill=INK)
    label(draw, (540, 1690), CODE, 69, color=PAPER, face="Courier New Bold", anchor="mm")
    label(draw, (540, 1840), TERMS, 53, anchor="mt")
    label(draw, (540, 2148), "Give desi food a global twist", 47, face="Arial Bold Italic", anchor="mt")
    draw.rounded_rectangle((379, 2294, 701, 2307), 7, fill=INK)
    return image


def voucher_print():
    image = Image.new("RGB", (1530, 935), PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((1007, 0, 1530, 935), fill=MINT)
    draw.ellipse((915, -183, 1650, 471), fill="#bde9ca")
    draw.rectangle((0, 0, 1530, 29), fill=INK)
    draw.rectangle((0, 904, 1530, 935), fill=INK)
    lockup(image, 1121, 88, 314)
    lime(image, 1126, 382, 282)
    chilli(image, 1240, 543, 158, -39)
    label(draw, (70, 103), "Your re-purchase", 84, face="Arial Black")
    label(draw, (70, 203), "voucher", 84, face="Arial Black")
    draw.line((73, 338, 925, 338), fill=INK, width=4)
    label(draw, (70, 400), "Rs. 100 off", 115, color=RED, face="Arial Black")
    label(draw, (73, 541), "a full Drizz’l bottle", 66)
    draw.rounded_rectangle((73, 704, 605, 826), 22, fill=INK)
    label(draw, (339, 766), CODE, 64, PAPER, "Courier New Bold", "mm")
    label(draw, (655, 741), TERMS, 44)
    return image


def cart_prints():
    sign = Image.new("RGB", (1600, 250), INK)
    draw = ImageDraw.Draw(sign)
    draw.rounded_rectangle((19, 17, 1580, 232), 32, outline=MINT, width=5)
    label(draw, (800, 125), "Rolls · Shawarma", 108, PAPER, "Arial Black", "mm")
    chilli(sign, 61, 43, 64, -38)
    lime(sign, 1398, 51, 144)
    webp(sign, ART, "cart-sign")

    pairing = Image.new("RGB", (800, 536), MINT)
    draw = ImageDraw.Draw(pairing)
    draw.rounded_rectangle((16, 16, 784, 520), 25, outline=INK, width=5)
    lockup(pairing, 275, 40, 250)
    chilli(pairing, 24, 305, 94, -22)
    lime(pairing, 645, 332, 142)
    label(draw, (400, 232), "Try it with", 73, face="Arial Black", anchor="mt")
    label(draw, (400, 329), "Peri Peri", 88, color=INK, face="Arial Black", anchor="mt")
    webp(pairing, ART, "cart-pairing")

    stand = Image.new("RGB", (648, 880), PAPER)
    draw = ImageDraw.Draw(stand)
    draw.rectangle((0, 0, 648, 185), fill=INK)
    label(draw, (324, 95), "Scan for recipes", 52, PAPER, anchor="mm")
    stand.paste(QR.resize((444, 444), Image.Resampling.NEAREST), (102, 222))
    label(draw, (324, 736), "+ your voucher", 56, anchor="mt")
    webp(stand, ART, "cart-qr", lossless=True)

    wrap = Image.new("RGB", (768, 1024), "#f8ecd4")
    draw = ImageDraw.Draw(wrap)
    for row, y in enumerate(range(20, 1024, 126)):
        for x in range(-62 + (row % 2)*72, 768, 145):
            draw.arc((x, y, x+59, y+40), 200, 352, fill="#b88154", width=5)
            draw.arc((x+47, y+20, x+76, y+42), 193, 300, fill="#8a9e7a", width=4)
    draw.rectangle((0, 373, 768, 645), fill="#ecd2a3")
    for y in (393, 625):
        draw.line((0, y, 768, y), fill=RED, width=6)
    for x in (128, 384, 640):
        label(draw, (x, 510), "ROLLS", 61, color=INK, face="Arial Narrow Bold Italic", anchor="mm")
    webp(wrap, ART, "cart-wrapper")
    webp(grain((768, 1024), (159, 111, 71), 27, 6.6), ART, "cart-timber")


def main():
    phone = PUBLIC / "phone"
    for directory in (phone, ART):
        directory.mkdir(parents=True, exist_ok=True)
    scan = phone_scan()
    webp(scan, phone, "scan", lossless=True)
    embedded = scan.resize((945, 2048), Image.Resampling.LANCZOS)
    embedded.save(ART / "phone-scan.jpg", quality=95, subsampling=0, optimize=True)
    webp(phone_voucher(), phone, "voucher", lossless=True)
    webp(voucher_print(), ART, "voucher-print")
    cart_prints()
    expected = zxingcpp.read_barcode(QR).text
    for path in (phone / "scan.webp", ART / "phone-scan.jpg", ART / "cart-qr.webp"):
        decoded = zxingcpp.read_barcode(Image.open(path))
        assert decoded and decoded.text == expected, f"QR verification failed for {path.name}"
        print(f"{path.name} QR verified")


if __name__ == "__main__":
    main()
