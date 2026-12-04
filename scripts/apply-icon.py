#!/usr/bin/env python3
"""Apply the Namaz app icon (assets/icon.png) to the generated Android project.

Run after `npx cap sync android`, before the Gradle build.
Generates legacy + round launcher icons and adaptive-icon foregrounds
for every density, and sets the adaptive background colour to the
icon's dominant green. Only green/white pixels are used: white pixels
become the foreground silhouette, everything else becomes transparent
so the green background shows through.
"""
import os
from collections import Counter
from PIL import Image, ImageDraw

RES = "android/app/src/main/res"
ICON = "assets/icon.png"
DENSITIES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
FG_SIZES = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}


def main():
    src = Image.open(ICON).convert("RGB")
    # Dominant colour = background green (most common pixel).
    green, _ = Counter(src.resize((128, 128)).getdata()).most_common(1)[0]
    hex_green = "#%02x%02x%02x" % green
    print("Background green:", hex_green)

    # Foreground: white silhouette on transparency.
    # Alpha from whiteness so anti-aliased edges feather cleanly.
    px = src.load()
    fg_full = Image.new("RGBA", src.size, (0, 0, 0, 0))
    fp = fg_full.load()
    for y in range(src.size[1]):
        for x in range(src.size[0]):
            r, g, b = px[x, y]
            a = min(r, g, b)
            if a > 10:
                fp[x, y] = (255, 255, 255, a)
    # Full-bleed composite for legacy icons.
    bg = Image.new("RGBA", src.size, green + (255,))
    legacy_full = Image.alpha_composite(bg, fg_full)

    for name, size in DENSITIES.items():
        d = os.path.join(RES, "mipmap-" + name)
        os.makedirs(d, exist_ok=True)
        legacy = legacy_full.resize((size, size), Image.LANCZOS)
        legacy.save(os.path.join(d, "ic_launcher.png"))
        # Round: circular crop of the legacy icon.
        circ = Image.new("L", (size, size), 0)
        ImageDraw.Draw(circ).ellipse((0, 0, size, size), fill=255)
        rnd = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        rnd.paste(legacy, (0, 0), circ)
        rnd.save(os.path.join(d, "ic_launcher_round.png"))
        # Adaptive foreground, centred in the safe zone.
        fsize = FG_SIZES[name]
        fg = fg_full.resize((fsize, fsize), Image.LANCZOS)
        fg.save(os.path.join(d, "ic_launcher_foreground.png"))
        print(name, "icons written")

    # Adaptive background colour.
    values = os.path.join(RES, "values", "ic_launcher_background.xml")
    with open(values, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                '    <color name="ic_launcher_background">%s</color>\n</resources>\n' % hex_green)
    print("Background colour written to", values)


if __name__ == "__main__":
    main()
