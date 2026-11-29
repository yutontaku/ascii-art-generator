import os
import html
import argparse
from PIL import Image, ImageEnhance, ImageDraw, ImageFont
import pillow_jxl

chars = ".:-=+*#%@"

parser = argparse.ArgumentParser(description="Generate an ASCII art from a photo")
parser.add_argument("image", help="Path to the source image")
parser.add_argument("--font-size", type=int, default=3, help="Font size (default: 3)")
parser.add_argument("--font", default=None, help="Use a specific monospace font (default: system default)")
parser.add_argument("--chars", default=chars, help=f"ASCII characters set (default: {chars})")
parser.add_argument("--color-optimize", type=int, default=8, help="Color simplification (default: 8)")
parser.add_argument("--output", default="output", help="Output filename without extension (default: output)")
parser.add_argument("--scale", type=float, default=1.0, help="Scale multiplier for raster output (default: 1.0)")
parser.add_argument("--format", default="webp", help="Output format: svg, webp, png, jpg, jxl (default: webp)")
parser.add_argument("--brightness", type=float, default=1.0, help="Adjust brightness (default: 1.0)")
parser.add_argument("--contrast", type=float, default=1.0, help="Adjust contrast (default: 1.0)")
parser.add_argument("--glow", type=float, default=0.1, help="Pixels glow strength 0.0-0.6 (default: 0.1)")
args = parser.parse_args()

if args.font_size < 3:
    parser.error("--font-size must be at least 3")
if args.color_optimize < 1:
    parser.error("--color-optimize must be at least 1")
if args.scale <= 0:
    parser.error("--scale must be greater than 0")
if args.glow < 0 or args.glow > 0.6:
    parser.error("--glow must be between 0.0 and 0.6")
if args.format.lower() not in ["svg", "webp", "png", "jpg", "jxl"]:
    parser.error("--format must be one of: svg, webp, png, jpg, jxl")

def get_font(font_path=None, size=12):
    """Load a bold monospace font"""
    size = max(1, int(size))
    if font_path and os.path.exists(font_path):
        return ImageFont.truetype(font_path, size=size)

    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/lucon.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)

    return ImageFont.load_default(size=size)


def simplify(value, step):
    return min(255, (value // step) * step)

font_size = args.font_size

# some math about the font to get the correct width and height of the characters
probe_font = get_font(args.font, size=100)
glyph_ratio = probe_font.getlength("M") / 100.0
char_width = font_size * glyph_ratio * 1.12

# make the image denser by adjusting the line height based on font size
if font_size >= 6:
    line_height = font_size * 0.94
    font_scale = (font_size / 5.0) ** 0.5
else:
    line_height = font_size * 1.02
    font_scale = font_size / 5.0

image = Image.open(args.image).convert("RGB")
width, height = image.size
aspect_ratio = height / width
step = args.color_optimize

match width:
    case w if w >= 7000:  # 8k
        divisor = 12
    case w if w >= 3500:  # 4k
        divisor = 7
    case w if w >= 2400:  # 2k
        divisor = 4.5
    case w if w >= 1800:  # fhd
        divisor = 3.5
    case _:  # scary zone (lower than fhd)
        divisor = 2.5

target_width = max(1, int((width / divisor) / font_scale))
target_height = max(1, int(target_width * aspect_ratio * (char_width / line_height)))

# juicy ASCII rendering
image = image.resize((target_width, target_height), Image.Resampling.LANCZOS)
image = ImageEnhance.Sharpness(image).enhance(1.4)
image = ImageEnhance.Color(image).enhance(1.6)
image = ImageEnhance.Contrast(image).enhance(args.contrast * 1.1)
image = ImageEnhance.Brightness(image).enhance(args.brightness * 1.15)

svg_width = target_width * char_width
svg_height = target_height * line_height
gamma = 0.45
glow = max(0.0, min(0.6, args.glow))

def map_pixel(r, g, b):
    luminance = int(0.299 * r + 0.587 * g + 0.114 * b)
    char_idx = min(len(args.chars) - 1, luminance * len(args.chars) // 256)
    char = args.chars[char_idx]

    step = args.color_optimize
    char_r = simplify(int(255 * ((r / 255) ** gamma)), step)
    char_g = simplify(int(255 * ((g / 255) ** gamma)), step)
    char_b = simplify(int(255 * ((b / 255) ** gamma)), step)
    char_hex = f"#{char_r:02x}{char_g:02x}{char_b:02x}"

    bg_r = simplify(int(r * glow), step)
    bg_g = simplify(int(g * glow), step)
    bg_b = simplify(int(b * glow), step)
    bg_hex = f"#{bg_r:02x}{bg_g:02x}{bg_b:02x}"

    return char, char_hex, bg_hex

format = args.format.lower()
if format == "svg":
    print(f"Generating SVG ({svg_width:.0f} x {svg_height:.0f})...")
    with open(f"{args.output}.svg", "w", encoding="utf-8") as f:
        f.write(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_width:.1f}'
            f' {svg_height:.1f}" width="{svg_width:.1f}" height="{svg_height:.1f}">\n'
        )
        f.write('<rect width="100%" height="100%" fill="#0a0a0a"/>\n')

        bg_elements = []
        text_elements = []

        for y in range(target_height):
            tspans = []
            current_fg = None
            current_chars = []

            current_bg = None
            bg_start_x = 0
            bg_run_len = 0

            for x in range(target_width):
                r, g, b = image.getpixel((x, y))
                char, fg_hex, bg_hex = map_pixel(r, g, b)

                # Run-length encode adjacent background cells with identical fill colors
                if bg_hex == current_bg:
                    bg_run_len += 1
                else:
                    if current_bg and current_bg != "#000000":
                        bg_elements.append(
                            f'<rect x="{bg_start_x * char_width:.1f}" y="{y * line_height:.1f}" '
                            f'width="{bg_run_len * char_width:.1f}" height="{line_height + 0.3:.1f}" fill="{current_bg}"/>'
                        )
                    current_bg = bg_hex
                    bg_start_x = x
                    bg_run_len = 1

                # group chars with the same colors
                if fg_hex == current_fg:
                    current_chars.append(char)
                else:
                    if current_chars:
                        tspans.append(
                            f'<tspan fill="{current_fg}">{html.escape("".join(current_chars))}</tspan>'
                        )
                    current_fg = fg_hex
                    current_chars = [char]

            if current_bg and current_bg != "#000000":
                bg_elements.append(
                    f'<rect x="{bg_start_x * char_width:.1f}" y="{y * line_height:.1f}" '
                    f'width="{bg_run_len * char_width:.1f}" height="{line_height + 0.3:.1f}" fill="{current_bg}"/>'
                )
            if current_chars:
                tspans.append(
                    f'<tspan fill="{current_fg}">{html.escape("".join(current_chars))}</tspan>'
                )

            y_coord = (y + 1) * line_height - (font_size * 0.14)
            text_elements.append(
                f"<text x='0' y='{y_coord:.1f}' textLength='{svg_width:.1f}' lengthAdjust='spacingAndGlyphs'>{''.join(tspans)}</text>"
            )

        if glow > 0:
            f.write("<g>\n" + "\n".join(bg_elements) + "\n</g>\n")
        f.write(
            f'<g font-family="DejaVu Sans Mono, Consolas, Menlo, monospace" font-weight="bold" font-size="{font_size}px"'
            f' xml:space="preserve">\n'
        )
        f.write("\n".join(text_elements))
        f.write("\n</g>\n</svg>")
else:
    out_width = max(1, int(svg_width * args.scale))
    out_height = max(1, int(svg_height * args.scale))
    print(f"Generating image ({out_width} x {out_height})...")

    scaled_font_size = max(1, int(round(font_size * args.scale)))
    font = get_font(args.font, size=scaled_font_size)

    out_image = Image.new("RGB", (out_width, out_height), "#0a0a0a")
    draw = ImageDraw.Draw(out_image)

    cell_w = char_width * args.scale
    cell_h = line_height * args.scale

    # compute the grid of characters and colors
    grid = []
    for y in range(target_height):
        row = []
        for x in range(target_width):
            r, g, b = image.getpixel((x, y))
            row.append(map_pixel(r, g, b))
        grid.append(row)

    # draw the background glow first if it is set
    if glow > 0:
        for y, row in enumerate(grid):
            y0 = y * cell_h
            for x, (_, _, bg_hex) in enumerate(row):
                if bg_hex != "#000000":
                    x0 = x * cell_w
                    draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], fill=bg_hex)

    # draw the ASCII chars on top of the background
    for y, row in enumerate(grid):
        y0 = y * cell_h
        for x, (char, fg_hex, _) in enumerate(row):
            glyph_w = draw.textlength(char, font=font)
            x0 = x * cell_w + (cell_w - glyph_w) / 2
            draw.text((x0, y0), char, font=font, fill=fg_hex)

    match format:
        case "webp":
            out_image.save(f"{args.output}.{format}", format=format, lossless=True, quality=100, method=6)
        case "png":
            out_image.save(f"{args.output}.{format}", format=format, compress_level=8)
        case "jpg":
            out_image.save(f"{args.output}.{format}", format="jpeg", quality=100)
        case "jxl":
            out_image.save(f"{args.output}.{format}", format=format, quality_mode="lossless")

print(f"Done! Saved as {args.output}.{args.format.lower()}")