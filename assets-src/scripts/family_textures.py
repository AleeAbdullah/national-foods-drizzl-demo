"""Build presentation print art. Run with uv run --with pillow --with numpy
--with opencv-python-headless python -B assets-src/scripts/family_textures.py.
"""
import math

import numpy as np

from packaging_textures import FONT_DIR, REFERENCE, ROOT, straighten

TEXTURES = ROOT / "public/textures/family"
POUCH_PRINT_SIZE = (900, 1320)
CARTON_PANELS = {
    "Front": (12, 12, 700, 1032),
    "Right": (724, 12, 258, 1032),
    "Back": (994, 12, 700, 1032),
    "Left": (1706, 12, 258, 1032),
    "Top": (12, 1056, 700, 258),
    "Bottom": (724, 1056, 700, 258),
}
CARTON_ATLAS = (1980, 1326)
# (Row, left edge, right edge) measured in half-resolution reference crops.
POUCHES = {
    "national-ketchup-pouch": (
        (1530, 350),
        [(13, 180, 575), (42, 150, 571), (110, 84, 562), (174, 27, 551),
         (250, 45, 542), (340, 56, 532), (458, 66, 523), (570, 72, 522),
         (665, 75, 523), (742, 75, 526), (777, 75, 531)],
        [(0, 0), (.06, 4), (.18, 26), (.30, 41), (.42, 49), (.53, 52),
         (.64, 50), (.75, 43), (.86, 32), (.95, 15), (1, 0)],
    ),
    "national-mayo-pouch": (
        (1460, 300),
        [(19, 233, 662), (71, 187, 655), (126, 141, 648), (183, 98, 642),
         (235, 63, 636), (320, 74, 626), (430, 83, 615), (550, 92, 604),
         (670, 98, 600), (790, 100, 599), (871, 100, 599), (925, 101, 600)],
        [(0, 0), (.06, 0), (.11, 7), (.18, 31), (.30, 50), (.43, 62),
         (.54, 64), (.66, 60), (.78, 48), (.88, 32), (.94, 9), (1, 0)],
    ),
}


def reference(name):
    return Image.open(REFERENCE / f"{name}.jpg").convert("RGB")


def save(image, name):
    image.save(TEXTURES / f"{name}.jpg", quality=94, subsampling=0, optimize=True)


def remap(image, x, y):
    import cv2

    return Image.fromarray(cv2.remap(np.asarray(image), x.astype(np.float32),
                                    y.astype(np.float32), cv2.INTER_CUBIC,
                                    borderMode=cv2.BORDER_REPLICATE))


def font(size, face="Arial Bold"):
    return ImageFont.truetype(FONT_DIR / f"{face}.ttf", size)


def title(draw, x, y, value, size, color, face="Arial Bold"):
    draw.text((x, y), value, font=font(size, face), fill=color, anchor="mt")


def photo_print(image):
    # Reduce the source photo's exposure so it still has color under the studio key.
    return ImageEnhance.Brightness(ImageEnhance.Color(image).enhance(1.12)).enhance(.91)


def logo(image, region, outline):
    mask = Image.new("L", (image.width * 2, image.height * 2))
    ImageDraw.Draw(mask).polygon([(x * 2, y * 2) for x, y in outline], fill=255)
    logo = image.copy()
    logo.putalpha(mask.resize(image.size, Image.Resampling.LANCZOS))
    return logo.crop(region)


def paste(art, piece, width, center_x, top):
    piece = piece.resize((width, round(piece.height * width / piece.width)),
                         Image.Resampling.LANCZOS)
    art.paste(piece, (round(center_x - width / 2), top),
              piece if piece.mode == "RGBA" else None)


def pouch_front(name):
    (ox, oy), stations, foot = POUCHES[name]
    width, height = POUCH_PRINT_SIZE
    u, v = np.meshgrid(np.linspace(0, 1, width), np.linspace(0, 1, height))
    rows, left, right = np.array(stations).T
    foot_u, foot_y = np.array(foot).T
    rows_at_y = rows[0] + v * (rows[-1] - rows[0]) + v**5 * np.interp(u, foot_u, foot_y)
    left_at_y, right_at_y = [np.interp(rows_at_y, rows, edge) for edge in (left, right)]
    return remap(reference(name), ox + 2 * (left_at_y + u * (right_at_y - left_at_y)),
                 oy + 2 * rows_at_y)


def pouch_reverse(front, mark, name, detail, colors, serving):
    width, height = front.size
    light, dark, ink = colors
    layer = Image.new("RGB", front.size, light)
    draw = ImageDraw.Draw(layer)
    draw.ellipse((-460, -540, width + 580, 670), fill=dark)
    draw.ellipse((-570, 1000, width + 430, 1620), fill="#047444" if name == "Tomato Ketchup" else dark)
    draw.rounded_rectangle((107, 637, 793, 954), radius=28, outline=dark, width=3)
    paste(layer, mark, 305, 450, 231)
    title(draw, 450, 442, name, 75, light)
    title(draw, 450, 540, detail, 32, light)
    title(draw, 450, 705, "SERVING SUGGESTION", 31, ink)
    title(draw, 450, 774, serving, 28, ink, "Arial")
    title(draw, 450, 830, "Refrigerate after opening.", 25, ink, "Arial")
    # Keep the photo's seam colors on the reverse edge, blending them into the print.
    result = np.asarray(layer).astype(float).copy()
    photo = np.asarray(front)
    for index in range(70):
        blend = (1 - index / 70) ** 2
        result[:, index] = result[:, index] * (1 - blend) + photo[:, -12] * blend
        result[:, -1 - index] = result[:, -1 - index] * (1 - blend) + photo[:, 11] * blend
    return Image.fromarray(np.uint8(result))


def national_pouches():
    ketchup = reference("national-ketchup-pouch")
    marks = [(144, 102), (294, 97), (462, 108), (431, 232), (277, 232), (171, 264)]
    marks = [(1530 + 2 * x, 350 + 2 * y) for x, y in marks]
    mark = logo(ketchup, (1818, 544, 2454, 878), marks)
    for name, label, detail, colors, serving in [
        ("national-ketchup-pouch", "Tomato Ketchup", "THICK & DELICIOUS",
         ("#fff1c8", "#c61414", "#831911"), "Serve with fries, burgers or snacks."),
        ("national-mayo-pouch", "Mayo Classic", "THICK & CREAMY",
         ("#f4f1e3", "#0c80af", "#172961"), "Spread on sandwiches or burgers."),
    ]:
        front = pouch_front(name)
        if name.endswith("ketchup-pouch"):
            # Replace the narrow black packaging registration mark at the top-right.
            draw = np.asarray(front).copy()
            for x in range(871, 900):
                blend = (x - 871) / 29 * np.clip((160 - np.arange(front.height)) / 35, 0, 1)
                draw[:, x] = draw[:, x] * (1 - blend[:, None]) + draw[:, 870] * blend[:, None]
            front = Image.fromarray(draw)
        # A clean seal color removes white backdrop caught at the cutout edge.
        pixels = np.asarray(front).astype(float).copy()
        if name.endswith("ketchup-pouch"):
            # Recover red in the photo's brightest foil reflections near the top seal.
            u, v = np.meshgrid(np.linspace(0, 1, front.width), np.linspace(0, 1, front.height))
            red, green, blue = pixels.transpose(2, 0, 1)
            glare = np.clip((red - blue - 24) / 60, 0, 1) * np.clip((green - 78) / 75, 0, 1)
            border = np.maximum.reduce([np.clip((.21 - u) / .14, 0, 1),
                                        np.clip((u - .76) / .16, 0, 1),
                                        np.clip((.13 - v) / .07, 0, 1)])
            mix = (.46 * glare * border * np.clip((.49 - v) / .20, 0, 1))[..., None]
            pixels = (1 - mix) * pixels + mix * (214, 31, 27)
            ramp = np.clip((np.linspace(0, 1, front.height) - .66) / .17, 0, 1)[:, None]
            seal = (1 - ramp) * (187, 13, 20) + ramp * (9, 111, 56)
        else:
            seal = np.repeat([[10, 123, 162]], front.height, axis=0)
        for x in range(32):
            blend = (1 - x / 32) ** 2
            pixels[:, x] = pixels[:, x] * (1 - blend) + seal * blend
            pixels[:, -1 - x] = pixels[:, -1 - x] * (1 - blend) + seal * blend
        front = photo_print(Image.fromarray(np.uint8(pixels)))
        save(front, f"{name}-front")
        save(pouch_reverse(front, mark, label, detail, colors, serving), f"{name}-back")
    return mark


def pickle_wrap(mark):
    width, height = 2048, 1024
    u, v = np.meshgrid(np.linspace(0, 1, width), np.linspace(0, 1, height))
    theta = math.tau * (u - .5)
    cross = np.sin(theta)
    # Invert the photographic foreshortening, including the curved label base.
    radius = 229 - 16 * v
    top = 214 - 9 * cross**2
    bottom = 842 - 43 * (1 - np.sqrt(np.maximum(0, 1 - cross**2)))
    front = remap(reference("national-mixed-pickle-jar"),
                  1560 + 2 * (282 + radius * cross), 290 + 2 * (top + v * (bottom - top)))
    palette = ("#fbc12b", "#772060", "#471047")
    gold, purple, ink = palette
    back = Image.new("RGB", (width, height), gold)
    draw = ImageDraw.Draw(back)
    draw.rounded_rectangle((181, 72, 815, 952), radius=26, fill="#fff2be")
    draw.rounded_rectangle((187, 78, 809, 946), radius=22, outline=purple, width=3)
    paste(back, mark, 285, 497, 150)
    title(draw, 497, 348, "Mixed Pickle", 66, ink, "Georgia Bold")
    draw.line((240, 463, 752, 463), fill=purple, width=3)
    title(draw, 497, 523, "SERVING SUGGESTION", 30, ink)
    for index, line in enumerate(("Serve alongside rice, dal or", "your favorite savory dishes.")):
        title(draw, 497, 606 + index * 48, line, 33, ink, "Arial")
    title(draw, 497, 818, "340 g", 31, ink)
    back = Image.fromarray(np.roll(np.asarray(back), -497, axis=1))
    blend = np.clip((1.49 - abs(theta)) / .20, 0, 1)
    blend = (blend**2 * (3 - 2 * blend))[..., None]
    save(Image.fromarray(np.uint8(np.asarray(photo_print(front)) * blend + np.asarray(back) * (1 - blend))),
         "national-mixed-pickle-jar-wrap")


def carton_atlas():
    source = reference("national-mango-custard-box")
    # Recover the unprinted two-tone header from the area above the flash.
    front = straighten(source, (700, 1032), ((274, 136), (1722, 136), (1722, 2134), (274, 2234)))
    original = np.asarray(front)
    pixels = original.copy()
    header = np.median(original[10:21], axis=0)
    for x in range(front.width):
        end = 157 if 196 < x < 506 else 173
        if 436 < x <= 458:
            end = 173
        if x > 458:
            end = 180
        for y in range(24, end):
            mix = min(1, (end - y) / 5)
            pixels[y, x] = header[x] * mix + original[y, x] * (1 - mix)
    front = photo_print(Image.fromarray(pixels))
    outline = [(200, 179), (332, 168), (426, 171), (505, 181), (489, 286),
               (365, 300), (268, 311), (215, 327)]
    mark = logo(front, (196, 166, 508, 331), outline)
    cream, yellow, orange, ink = "#fff2bd", "#ffca36", "#ef9d12", "#842715"
    back = Image.new("RGB", (700, 1032), yellow)
    draw = ImageDraw.Draw(back)
    draw.rectangle((0, 0, 248, 1032), fill=cream)
    paste(back, mark, 284, 350, 75)
    title(draw, 350, 250, "Mango", 60, ink, "Georgia")
    title(draw, 350, 322, "CUSTARD", 91, ink, "Georgia")
    draw.rounded_rectangle((63, 461, 637, 879), radius=27, fill="#fff7d8", outline=orange, width=3)
    title(draw, 350, 498, "PREPARATION", 33, ink)
    for index, (verb, copy) in enumerate([
        ("MIX", "Whisk the powder into a little cold milk."),
        ("COOK", "Stir into warm sweetened milk until thick."),
        ("CHILL", "Cool, then refrigerate before serving."),
    ]):
        y = 572 + index * 94
        draw.ellipse((103, y, 147, y + 44), fill=orange)
        title(draw, 125, y + 9, str(index + 1), 24, "#fff7d8")
        draw.text((166, y + 1), verb, font=font(24), fill=ink)
        draw.text((166, y + 34), copy, font=font(21, "Arial"), fill=ink)
    title(draw, 350, 929, "MANGO FLAVOURED POWDER   •   275 g", 25, ink)
    sides = []
    for background, stripe in [(yellow, orange), (cream, yellow)]:
        side = Image.new("RGB", (258, 1032), background)
        draw = ImageDraw.Draw(side)
        draw.rectangle((0, 0, 19, 1032), fill=stripe)
        draw.rectangle((0, 723, 258, 1032), fill=stripe)
        paste(side, mark, 191, 129, 72)
        title(draw, 131, 254, "Mango", 48, ink, "Georgia")
        title(draw, 131, 317, "CUSTARD", 41, ink, "Georgia")
        title(draw, 131, 381, "FLAVOURED POWDER", 17, ink)
        title(draw, 131, 853, "275 g", 36, ink)
        sides.append(side)
    top = Image.new("RGB", (700, 258), yellow)
    draw = ImageDraw.Draw(top)
    draw.rectangle((0, 0, 248, 258), fill=cream)
    paste(top, mark, 212, 124, 65)
    title(draw, 476, 94, "Mango Custard", 50, ink, "Georgia")
    bottom = Image.new("RGB", (700, 258), cream)
    atlas = Image.new("RGB", CARTON_ATLAS, orange)
    for key, panel in zip(CARTON_PANELS, (front, sides[0], back, sides[1], top, bottom), strict=True):
        x, y, w, h = CARTON_PANELS[key]
        assert panel.size == (w, h)
        padded = np.pad(np.asarray(panel), ((5, 5), (5, 5), (0, 0)), mode="edge")
        atlas.paste(Image.fromarray(padded), (x - 5, y - 5))
    save(atlas, "national-mango-custard-box-atlas")


def star(draw, x, y, radius, color):
    draw.polygon([(x + math.cos(i * math.pi / 5 - math.pi / 2) * r,
                   y + math.sin(i * math.pi / 5 - math.pi / 2) * r)
                  for i, r in enumerate([radius, radius * .44] * 5)], fill=color)


def bbq_pouch():
    art = Image.open(ROOT / "public/textures/drizzl/american-bbq-label.webp").convert("RGB")
    crop = art.crop((604, 14, 1432, 990))
    rgb = np.asarray(crop).astype(float)
    red, green, blue = rgb.transpose(2, 0, 1)
    gold_mix = np.clip((green - 130) / 42, 0, 1) * np.clip((red - 190) / 30, 0, 1)
    gold_mix *= np.clip((150 - blue) / 46, 0, 1)
    mark_mask = Image.new("L", crop.size)
    outline = [(444, 20), (520, 9), (585, 12), (581, 37), (577, 69),
               (547, 62), (501, 62), (448, 76)]
    ImageDraw.Draw(mark_mask).polygon([(2 * x - 604, 2 * y - 14) for x, y in outline], fill=255)
    gold_mix *= 1 - np.asarray(mark_mask) / 255
    blue_mix = np.clip((blue - red - 10) / 65, 0, 1)
    cream = (255, 238, 199)
    navy, crimson, tan = "#15385c", "#b61624", "#d59c52"
    recolored = rgb * (1 - gold_mix[..., None]) + np.array(cream) * gold_mix[..., None]
    recolored = recolored * (1 - blue_mix[..., None]) + np.array((21, 56, 92)) * blue_mix[..., None]
    # Retain the foil logo and lockup from the bottle; recolor the standalone stars.
    piece = Image.fromarray(np.uint8(recolored))
    draw = ImageDraw.Draw(piece)
    for x in (70, 765):
        draw.rectangle((x - 55, 359, x + 55, 447), fill=cream)
        star(draw, x, 397, 45, tan)
    draw.rectangle((242, 838, 324, 918), fill=cream)
    star(draw, 283, 876, 39, tan)
    # Repeat the three-color star pattern visible on the bottle reference.
    width, height = POUCH_PRINT_SIZE
    for back in (False, True):
        art = Image.new("RGB", POUCH_PRINT_SIZE, cream)
        draw = ImageDraw.Draw(art)
        draw.rectangle((0, 0, width, 70), fill=navy)
        draw.rectangle((0, 1170, width, height), fill=navy)
        draw.line((0, 83, width, 83), fill=crimson, width=10)
        draw.line((0, 1156, width, 1156), fill=crimson, width=10)
        for x in (67, 833):
            for index, y in enumerate(range(266, 1100, 109)):
                star(draw, x, y, 19, (crimson, navy, tan)[index % 3])
        if back:
            lockup = piece.crop((136, 0, 729, 312))
            ImageDraw.Draw(lockup).rectangle((551, 258, 593, 312), fill=cream)
            paste(art, lockup, 518, 450, 202)
            title(draw, 450, 552, "AMERICAN BBQ SAUCE", 47, navy)
            title(draw, 450, 631, "SWEET & SMOKY", 35, crimson)
            draw.line((170, 723, 730, 723), fill=tan, width=3)
            title(draw, 450, 792, "SERVING SUGGESTION", 27, navy)
            title(draw, 450, 858, "Brush on grilled food or serve as a dip.", 29, navy, "Arial")
        else:
            paste(art, piece, 748, 449, 203)
        for index, x in enumerate(range(288, 614, 81)):
            star(draw, x, 1237, 24, (crimson, cream, tan, cream, crimson)[index])
        save(art, f"drizzl-bbq-pouch-{'back' if back else 'front'}")


if __name__ == "__main__":
    from PIL import Image, ImageDraw, ImageEnhance, ImageFont

    TEXTURES.mkdir(parents=True, exist_ok=True)
    mark = national_pouches()
    pickle_wrap(mark)
    carton_atlas()
    bbq_pouch()
