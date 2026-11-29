# ASCII art generator

Generates ascii arts in .svg files

## Usage
```bash
python generate.py /path/to/image
```
This script accepts PNGs, JPGs and JXLs
## Comand line arguments
|argument|default value|description|
|-|-|-|
|--font-size|3|changes the output art density. must be at least 3|
|--color-optimization|12|changes the rounding of RGB colors. the more this value the less size of svg|
|--output|output|set the output file name (without extension)|
|--format|webp|change the output file format|
|--brightness|1.0|increase image brightness|
|--contrast|1.0|increase image contrast|