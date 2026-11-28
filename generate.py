from PIL import Image, ImageEnhance
import argparse
import html

chars = " .:-=+*#%@"

parser = argparse.ArgumentParser(description="Generate an SVG from an image using ASCII characters")
parser.add_argument("image", help="Path to the source image")
parser.add_argument("--font-size", type=int, default=3, help="Font size in pixels (default: 3)")
parser.add_argument("--color-optimize", type=int, default=12, help="Color rounding step (default: 12)")
parser.add_argument("--output", default="output.svg", help="Output SVG filename (default: output.svg)")
args = parser.parse_args()

if args.font_size < 3:
    parser.error("--font-size must be at least 3")
if args.color_optimize < 1:
    parser.error("--color-optimize must be at least 1")

font_size = args.font_size
char_width = font_size * 0.6
line_height = font_size * 1.0
image = Image.open(args.image).convert("RGB")

width, height = image.size
aspect_ratio = height / width
color_optimize = args.color_optimize

match width:
  case w if w >= 7000:  # 8k
    divisor = 12
  case w if w >= 3500:  # 4k
    divisor = 7
  case w if w >= 2400:  # 2k
    divisor = 4.5
  case w if w >= 1800:  # fhd
    divisor = 3.5
  case _:  # less than fhd
    divisor = 2.5

target_width = int(width/divisor)
font_scale = font_size / 5.0
target_width = max(1, int(target_width / font_scale))
target_height = int(target_width * aspect_ratio * (char_width / line_height))
image = image.resize((target_width, target_height), Image.Resampling.LANCZOS) # some resizing for image to look normal (not stretched)
image = ImageEnhance.Sharpness(image).enhance(1.5) # a bit of sharpening

svg_width = target_width * char_width
svg_height = target_height * line_height

svg_lines = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_width:.1f}'
    f' {svg_height:.1f}" width="{svg_width:.1f}" height="{svg_height:.1f}">',
    '<rect width="100%" height="100%" fill="#0a0a0a"/>', # dark bg
    (
        f'<g font-family="monospace" font-size="{font_size}px"'
        ' xml:space="preserve">'
    ),
  ]
for y in range(target_height):
    tspans = list()
    for x in range(target_width):
        r, g, b = image.getpixel((x, y))
        brightness = int(0.299 * r + 0.587 * g + 0.114 * b) # some ahh recomendation from chatgpt (idk)
        char = html.escape(chars[brightness * len(chars) // 256])

        r = (r // color_optimize) * color_optimize
        g = (g // color_optimize) * color_optimize
        b = (b // color_optimize) * color_optimize

        hex_color = f"#{r:02x}{g:02x}{b:02x}"
        tspans.append(f'<tspan fill="{hex_color}">{char}</tspan>')
    y_coord = (y + 1) * line_height - (font_size * 0.2)
    svg_lines.append(f"<text x='0' y='{y_coord:.1f}'>{''.join(tspans)}</text>")

svg_lines.append('</g>')
svg_lines.append('</svg>')

with open(args.output, 'w', encoding='utf-8') as file:
    file.write('\n'.join(svg_lines))
    file.close()