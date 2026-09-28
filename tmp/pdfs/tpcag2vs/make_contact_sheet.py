from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--pattern", required=True)
    parser.add_argument("--output-prefix", required=True)
    parser.add_argument("--columns", type=int, default=4)
    parser.add_argument("--rows", type=int, default=4)
    parser.add_argument("--thumb-width", type=int, default=216)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    files = sorted(args.directory.glob(args.pattern))
    if not files:
        raise FileNotFoundError(f"No files matched {args.pattern!r} in {args.directory}")
    margin = 20
    label_height = 28
    per_sheet = args.columns * args.rows
    for start in range(0, len(files), per_sheet):
        batch = files[start : start + per_sheet]
        with Image.open(batch[0]) as first:
            ratio = args.thumb_width / first.width
            thumb_height = round(first.height * ratio)
        canvas = Image.new(
            "RGB",
            (
                args.columns * args.thumb_width + (args.columns + 1) * margin,
                args.rows * (thumb_height + label_height) + (args.rows + 1) * margin,
            ),
            "white",
        )
        draw = ImageDraw.Draw(canvas)
        for offset, path in enumerate(batch):
            with Image.open(path) as opened:
                image = opened.convert("RGB")
            image.thumbnail((args.thumb_width, thumb_height), Image.Resampling.LANCZOS)
            col = offset % args.columns
            row = offset // args.columns
            x = margin + col * (args.thumb_width + margin)
            y = margin + row * (thumb_height + label_height + margin)
            canvas.paste(image, (x, y + label_height))
            draw.text((x, y + 5), f"Página {start + offset + 1}", fill="black")
        output = args.directory / f"{args.output_prefix}_{start // per_sheet + 1:02d}.jpg"
        canvas.save(output, quality=92)


if __name__ == "__main__":
    main()
