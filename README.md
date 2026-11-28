
# ASCII art generator

Generates ascii arts in .svg files


## Usage
```bash
python generate.py /path/to/image.png
```
This script accepts PNGs and JPGs
## Comand line arguments
|argument|default value|description|
|-|-|-|
|--font-size|3|changes the output art density. must be at least 3|
|--color-optimization|12|changes the rounding of RGB colors. the more this value the less size of svg|
|--output|output.svg|change the output file name