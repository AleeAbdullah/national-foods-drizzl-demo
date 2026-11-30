"""Build the runtime WebP textures from the imagegen masters and the reference back photo."""

import math
from pathlib import Path

from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "assets-src/artwork"
OUT = ROOT / "public/textures/drizzl"
LABEL_SIZE = 2048, 1024
# The artwork source is normalized to 384px for measuring the pattern repeats.
REPEATS = {
    "peri-peri": ((64, 64), (10, 5)),
    "american-hot": ((48, 48), (10, 6)),
    "thai-sweet-chilli": ((64, 72), (8, 4)),
    "american-bbq": ((96, 96), (5, 3)),
}
SATURATION = {"peri-peri": .84, "american-hot": .93, "thai-sweet-chilli": .83, "american-bbq": .81}


def wrap_edge(image, padding):
    width, height = image.size
    result = image.crop((padding, 0, width - padding, height))
    # Blend samples from the other side of the repeat within a narrow strip.
    weights = [round(128 * (1 - i / padding)) for i in range(padding)]
    fade = Image.frombytes("L", (padding, 1), bytes(weights)).resize((padding, height))
    result.paste(image.crop((width - padding, 0, width, height)), (0, 0), fade)
    result.paste(image.crop((0, 0, padding, height)),
                 (result.width - padding, 0), fade.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
    return result


def tile_sleeve(image, period, repeats):
    # Resampling the exact measured period removes the partial motifs at the source edges.
    width, height = (length * 4 for length in period)
    scale = image.width / (384 * 4)
    x, y = 300, 338
    padding = 12
    overscan = image.transform(
        (width + 2 * padding, height + 2 * padding), Image.Transform.EXTENT,
        (x - padding * scale, y - padding * scale,
         x + (width + padding) * scale, y + (height + padding) * scale),
        Image.Resampling.BICUBIC,
    )
    horizontal = wrap_edge(overscan, padding)
    cell = wrap_edge(horizontal.transpose(Image.Transpose.TRANSPOSE), padding).transpose(
        Image.Transpose.TRANSPOSE
    )
    canvas = Image.new("RGB", (cell.width * (repeats[0] + 2), cell.height * (repeats[1] + 2)))
    for col in range(repeats[0] + 2):
        for row in range(repeats[1] + 2):
            canvas.paste(cell, (col * cell.width, row * cell.height))
    # The extra cells provide wraparound pixels for the antialiasing filter.
    return canvas.resize(
        (1024, 1024), Image.Resampling.LANCZOS,
        (cell.width, cell.height, canvas.width - cell.width, canvas.height - cell.height),
    )


def add_peri_peri_back(label):
    photo = Image.open(ROOT / "assets-src/reference/drizzl-peri-peri-back.jpg").convert("RGB")
    width, height = 710, 968
    columns = []
    for col in range(width):
        angle = (col / (width - 1) - .5) * math.tau * width / LABEL_SIZE[0]
        x = 500 + 113 * math.sin(angle)
        perspective = 1 - math.cos(angle)
        top, bottom = 475 - 20 * perspective, 855 - 44 * perspective
        column = photo.transform(
            (1, height), Image.Transform.EXTENT, (x - .1, top, x + .1, bottom),
            Image.Resampling.BICUBIC,
        )
        columns.append(column)

    back = Image.new("RGB", (width, height))
    for col, column in enumerate(columns):
        back.paste(column, (col, 0))
    # Blend the teal paper at the UV seam while keeping the photographed copy intact.
    ramp_x = [min(1, i / 50, (width - 1 - i) / 50) for i in range(width)]
    ramp_y = [min(1, i / 26, (height - 1 - i) / 22) for i in range(height)]
    mask = Image.frombytes("L", back.size, bytes(round(255 * x * y) for y in ramp_y for x in ramp_x))
    left, right = (0, 0, width // 2, height), (width // 2, 0, width, height)
    y = (label.height - height) // 2
    label.paste(back.crop(left), (label.width - width // 2, y), mask.crop(left))
    label.paste(back.crop(right), (0, y), mask.crop(right))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for flavour, (period, repeats) in REPEATS.items():
        label = Image.open(ART / f"{flavour}-label.png").convert("RGB")
        label = ImageEnhance.Color(label.resize(LABEL_SIZE, Image.Resampling.LANCZOS)).enhance(
            SATURATION[flavour]
        )
        if flavour == "peri-peri":
            add_peri_peri_back(label)
        sleeve = tile_sleeve(Image.open(ART / f"{flavour}-sleeve.png").convert("RGB"), period, repeats)
        sleeve = ImageEnhance.Color(sleeve).enhance(.91)
        for kind, texture in (("label", label), ("sleeve", sleeve)):
            output = OUT / f"{flavour}-{kind}.webp"
            texture.save(output, "WEBP", quality=94, method=4)
            with Image.open(output) as saved:
                assert saved.size == texture.size and saved.format == "WEBP"


if __name__ == "__main__":
    main()
