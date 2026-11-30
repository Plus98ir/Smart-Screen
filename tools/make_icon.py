"""Build assets/smartscreen.ico (same design as the tray icon) for the exe and the installer."""
import os
from PIL import Image, ImageDraw

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 16  # draw the 64-px tray design at 1024 px, then downscale


def big():
    img = Image.new("RGBA", (64 * S, 64 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4 * S, 10 * S, 60 * S, 50 * S), 8 * S, fill=(15, 24, 41, 255),
                        outline=(56, 189, 248, 255), width=4 * S)
    pts = [(x * S, y * S) for x, y in ((14, 38), (24, 28), (32, 34), (44, 20), (50, 26))]
    d.line(pts, fill=(52, 211, 153, 255), width=4 * S, joint="curve")
    d.rectangle((26 * S, 52 * S, 38 * S, 58 * S), fill=(56, 189, 248, 255))
    return img


if __name__ == "__main__":
    out = os.path.join(APP, "assets", "smartscreen.ico")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    src = big().resize((256, 256), Image.LANCZOS)
    src.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    src.save(os.path.join(APP, "assets", "smartscreen.png"))
    print("wrote", out)
