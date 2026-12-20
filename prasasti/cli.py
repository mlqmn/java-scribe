import argparse
import sys
from pathlib import Path

from .image_io import read_rgb, write_images
from .pipeline import enhance_inscription


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Perjelas aksara pada foto prasasti.",
        epilog="Buka antarmuka desktop dengan python -m prasasti gui.",
    )
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["gui"]:
        try:
            from .gui import main as launch_gui
        except ModuleNotFoundError as error:
            if error.name != "PySide6":
                raise
            parser.exit(1, 'Pasang dependensi desktop dengan python -m pip install -e ".[gui]"\n')
        return launch_gui()

    parser.add_argument("input", type=Path, help="Path foto sumber")
    parser.add_argument("output", type=Path, help="Path citra hasil, misalnya hasil.png")
    parser.add_argument("--stages", type=Path, help="Folder untuk citra grayscale dan CLAHE")
    parser.add_argument("--clip-limit", type=float, default=2.0, help="Batas klip CLAHE (2.0)")
    parser.add_argument("--tile-grid", type=int, default=8, help="Jumlah petak per sumbu (8)")
    parser.add_argument("--kernel-size", type=int, default=15, help="Ukuran kernel morfologi (15)")
    parser.add_argument("--strength", type=float, default=0.8, help="Bobot morfologi 0–4 (0.8)")
    parser.add_argument("--polarity", choices=["dark", "bright", "both"], default="both")
    args = parser.parse_args(argv)

    try:
        result = enhance_inscription(
            read_rgb(args.input),
            clip_limit=args.clip_limit,
            tile_grid=args.tile_grid,
            kernel_size=args.kernel_size,
            strength=args.strength,
            polarity=args.polarity,
        )
        outputs = [(args.output, result.image)]
        if args.stages is not None:
            outputs.extend([
                (args.stages / "01-grayscale.png", result.grayscale),
                (args.stages / "02-clahe.png", result.contrast),
            ])
        write_images(args.input, outputs)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")

    print(f"Citra hasil disimpan di {args.output}")
    return 0
