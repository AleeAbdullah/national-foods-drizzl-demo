"""Compose the three campaign prints with their supplied pack shots.

uv run --with pillow --with numpy --with zxing-cpp python -B assets-src/scripts/billboard_textures.py
"""

import math

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from partner_textures import FONTS, PUBLIC, ROOT, webp

SIZE = (2048, 683)
REFERENCE = ROOT / "assets-src/reference"
FOOD = ROOT / "assets-src/artwork/billboard-food.jpg"
OUT = PUBLIC / "billboard"
RESAMPLE = Image.Resampling.LANCZOS


def text(draw, position, copy, size, color, face, **kwargs):
    font = ImageFont.truetype(FONTS / f"{face}.ttf", size)
    draw.text(position, copy, fill=color, font=font, anchor="lt", **kwargs)
    assert draw.textbbox(position, copy, font=font, anchor="lt")[2] < SIZE[0]


def gradient(start, end):
    t = (np.linspace(0, 1, SIZE[0])[None, :, None]) ** .88
    a, b = np.array(ImageColor.getrgb(start)), np.array(ImageColor.getrgb(end))
    color = a * (1 - t) + b * t
    return Image.fromarray(np.repeat(color.astype("uint8"), SIZE[1], axis=0)).convert("RGBA")


def reference(name):
    return Image.open(REFERENCE / f"{name}.jpg").convert("RGBA")


def cutout(source, points, layout):
    x_scale, y_scale = source.width / layout[0], source.height / layout[1]
    mask = Image.new("L", source.size)
    ImageDraw.Draw(mask).polygon([(round(x*x_scale), round(y*y_scale)) for x, y in points], fill=255)
    result = source.copy()
    result.putalpha(mask)
    return result.crop(mask.getbbox())


def colored_decal(source, rect):
    result = source.crop(rect).convert("RGBA")
    red, green, blue = np.asarray(result, dtype=np.int16)[:, :, :3].transpose(2, 0, 1)
    mask = np.clip(np.maximum.reduce([red-42, 188-green, 91-blue, blue-195]) * 13, 0, 255)
    result.putalpha(Image.fromarray(mask.astype("uint8")))
    return result.crop(result.getbbox())


def place(canvas, piece, height, center, tilt=0, shadow=False):
    piece = piece.resize((round(piece.width * height / piece.height), height), RESAMPLE)
    if tilt:
        piece = piece.rotate(tilt, expand=True, resample=Image.Resampling.BICUBIC)
    x, y = (round(mid - dim / 2) for mid, dim in zip(center, piece.size))
    if shadow:
        mask = Image.new("L", canvas.size)
        mask.paste(piece.getchannel("A"), (x + 16, y + 18))
        shade = Image.new("RGBA", canvas.size, "#17201d")
        shade.putalpha(mask.filter(ImageFilter.GaussianBlur(22)).point(lambda p: round(p * .45)))
        canvas.alpha_composite(shade)
    canvas.alpha_composite(piece, (x, y))


def spark(draw, x, y, radius, color):
    points = [(x+math.cos(a*math.pi/4)*radius*(1 if a % 2 == 0 else .23),
               y+math.sin(a*math.pi/4)*radius*(1 if a % 2 == 0 else .23)) for a in range(8)]
    draw.polygon(points, fill=color)


def drizzl():
    art = gradient("#a3ffcc", "#25dba0")
    draw = ImageDraw.Draw(art)
    draw.ellipse((1064, -118, 2006, 835), fill="#ebff68")
    draw.ellipse((1104, -76, 1964, 798), outline="#d3692c", width=5)
    for x, y, r in [(1131, 220, 28), (1345, 112, 42), (1865, 154, 30), (1850, 493, 44), (1223, 570, 27)]:
        spark(draw, x, y, r, "#f3482c")
    label = Image.open(PUBLIC / "drizzl/peri-peri-label.webp").resize((850, 425), RESAMPLE)
    place(art, colored_decal(label, (307, 10, 543, 139)), 109, (186, 102))
    chilli = colored_decal(label, (551, 42, 593, 78))
    lime = colored_decal(label, (551, 4, 593, 42))
    place(art, chilli, 139, (1230, 405), 25)
    place(art, chilli, 173, (1815, 311), -23)
    place(art, lime, 124, (1380, 563), -12)
    place(art, lime, 82, (1755, 130), 10)

    source = reference("drizzl-peri-peri-front").crop((368, 44, 632, 952))
    rgb = np.asarray(source, dtype=np.int16)[:, :, :3]
    mask = np.clip((247 - rgb.min(axis=2)) * 19, 0, 255)
    for row in mask:
        opaque = np.flatnonzero(row > 180)
        if opaque.size:
            row[opaque[0]:opaque[-1]+1] = 255
    source.putalpha(Image.fromarray(mask.astype("uint8")))
    place(art, source, 565, (1552, 341), -12, shadow=True)
    text(draw, (90, 206), "Not your", 151, "#10362c", "Impact")
    text(draw, (90, 351), "basic sauce", 174, "#10362c", "Impact")
    draw.rounded_rectangle((96, 558, 634, 621), radius=31, fill="#10362c")
    text(draw, (123, 575), "PORTUGUESE PERI PERI", 30, "#eaff86", "Arial Bold")
    return art


def blend_food(art, source, start):
    photo = ImageOps.fit(source, (SIZE[0] - start, SIZE[1]), method=RESAMPLE).convert("RGBA")
    mix = np.clip(np.arange(photo.width) / 155, 0, 1)
    blend = ((3-2*mix) * mix**2 * 255).astype("uint8")
    photo.putalpha(Image.fromarray(np.tile(blend, (SIZE[1], 1))))
    art.alpha_composite(photo, (start, 0))


def national_campaign(slug, food, mayo_photo):
    mayo = slug == "mayo"
    art = gradient(*(["#071c60", "#073cbb"] if mayo else ["#802b16", "#f36b05"]))
    draw = ImageDraw.Draw(art)
    if mayo:
        for width in (580, 727, 858):
            draw.ellipse((1300-width//2, 360-width//2, 1300+width//2, 360+width//2), outline="#3571ed", width=4)
    else:
        for r in range(4):
            draw.arc((581+36*r, -278+36*r, 1771-36*r, 913-36*r), 98, 258, fill="#d95d27", width=4)
    blend_food(art, food, 1300 if mayo else 1270)

    logo = cutout(mayo_photo, [(454, 134), (483, 128), (554, 126), (621, 130), (608, 183),
                              (563, 183), (506, 190), (467, 199)], (1074, 600))
    place(art, logo, 91, (199, 104))
    if mayo:
        pack = cutout(mayo_photo, [(698, 84), (481, 83), (443, 116), (427, 108), (405, 94),
                                   (398, 95), (381, 111), (379, 123), (416, 153), (395, 195),
                                   (397, 226), (408, 342), (414, 462), (412, 539), (428, 539),
                                   (434, 548), (466, 561), (516, 569), (565, 570),
                                   (613, 562), (639, 551), (650, 540), (668, 539), (667, 454),
                                   (673, 360), (682, 249)], (1074, 600))
        place(art, pack, 474, (1167, 370), 8, shadow=True)
        text(draw, (89, 193), "Switch", 170, "#fffdf2", "Arial Black")
        text(draw, (91, 345), "it up", 172, "#c2ecff", "Arial Black")
        text(draw, (100, 570), "THICK & CREAMY MAYO", 37, "#e6f3ff", "Arial Bold")
    else:
        pack = cutout(reference("national-biryani-box-1"),
                      [(102, 32), (131, 28), (447, 33), (448, 484), (129, 521), (101, 499)], (550, 550))
        pack = ImageEnhance.Color(pack).enhance(1.08)
        place(art, pack, 459, (1147, 369), 7, shadow=True)
        text(draw, (91, 197), "Aaj kya", 146, "#fff0cc", "Georgia Bold")
        text(draw, (90, 346), "pakega?", 154, "#ffdc81", "Georgia Bold")
        text(draw, (99, 569), "NATIONAL RECIPE MIXES", 37, "#fff0cc", "Arial Bold")
    return art


def main():
    photo = Image.open(FOOD).convert("RGB")
    split = photo.width // 2
    mayo = reference("national-mayo-pouch")
    OUT.mkdir(parents=True, exist_ok=True)
    posters = {
        "drizzl": drizzl(),
        "mayo": national_campaign("mayo", photo.crop((0, 0, split, photo.height)), mayo),
        "recipe": national_campaign("recipe", photo.crop((split, 0, photo.width, photo.height)), mayo),
    }
    for name, poster in posters.items():
        assert poster.size == SIZE
        webp(poster.convert("RGB"), OUT, name)


if __name__ == "__main__":
    main()
