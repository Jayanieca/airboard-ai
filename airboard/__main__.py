"""Command-line entry point for AirBoard AI."""

import argparse
from pathlib import Path
import sys


def nonnegative_int(value: str) -> int:
    index = int(value)
    if index < 0:
        raise argparse.ArgumentTypeError("camera index must be zero or greater")
    return index


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m airboard", description="Draw on a whiteboard with your webcam.")
    parser.add_argument("--camera", type=nonnegative_int, default=0, help="camera index (default: 0)")
    parser.add_argument(
        "--backend", choices=("auto", "dshow", "msmf", "any"), default="auto",
        help="OpenCV camera backend (Windows auto tries DirectShow and Media Foundation)",
    )
    parser.add_argument("--model", type=Path, default=Path("models/hand_landmarker.task"))
    parser.add_argument("--output-dir", type=Path, default=Path("exports"))
    parser.add_argument("--check-model", action="store_true", help="test the model without a camera")
    args = parser.parse_args(argv)

    try:
        from .app import check_model, run

        if args.check_model:
            check_model(args.model)
        else:
            run(args.camera, args.backend, args.model, args.output_dir)
    except (ImportError, OSError) as error:
        print(f"AirBoard AI could not load a dependency: {error}", file=sys.stderr)
        print("Use the project environment and install requirements.txt. See README.md.", file=sys.stderr)
        return 1
    except RuntimeError as error:
        print(f"AirBoard AI: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
