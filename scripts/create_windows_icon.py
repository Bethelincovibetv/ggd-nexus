"""Generate the Windows .ico asset required by the Tauri release build.

The icon is generated in CI so the repository does not need to store a binary
asset. Requires Pillow (installed by the Windows build workflow).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ICON_DIR = ROOT / "src-tauri" / "icons"
ICON_DIR.mkdir(parents=True, exist_ok=True)

SIZE = 512
image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)

# Rounded orange tile, matching Goodgift Digital's brand palette.
draw.rounded_rectangle(
    (18, 18, SIZE - 18, SIZE - 18),
    radius=112,
    fill="#E67E22",
)
draw.rounded_rectangle(
    (42, 42, SIZE - 42, SIZE - 42),
    radius=88,
    outline="#F8B36B",
    width=8,
)

font_path = Path("C:/Windows/Fonts/arialbd.ttf")
font = ImageFont.truetype(str(font_path), 330) if font_path.exists() else ImageFont.load_default()
draw.text((SIZE // 2, SIZE // 2 - 8), "G", font=font, fill="#FFFFFF", anchor="mm", stroke_width=2)

output = ICON_DIR / "icon.ico"
image.save(
    output,
    format="ICO",
    sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
print(f"Generated Tauri Windows icon: {output}")
