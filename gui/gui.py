import argparse
import json
import random

from generator.depm_builder import DEPMBuilder
from generator.generator_config import GeneratorConfig
from core.depm_reader import DEPMReader
from depm_renderer import DEPMRenderer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="gui",
        description="Build a DEPM model and render it as a graph image.",
    )

    parser.add_argument(
        "input_file",
        nargs="?",
        default=None,
        metavar="INPUT_FILE",
        help="Path to a JSON file describing the DEPM model. "
             "If omitted, a model is generated based on --mode.",
    )

    parser.add_argument(
        "-o", "--output",
        default="depm.png",
        metavar="PATH",
        help="Output file path for the rendered graph (default: depm.png).",
    )

    parser.add_argument(
        "--mode",
        choices=["probability", "mttf", "random"],
        default="random",
        help="Generator mode when no input file is provided: "
             "'probability', 'mttf', or 'random' to pick one at random (default: random). "
             "Ignored when INPUT_FILE is given.",
    )

    return parser.parse_args()


def load_depm_from_generated_model(mode: str):
    if mode == "random":
        conf = random.choice([
            GeneratorConfig.probability(),
            GeneratorConfig.mttf(),
        ])
    elif mode == "probability":
        conf = GeneratorConfig.probability()
    elif mode == "mttf":
        conf = GeneratorConfig.mttf()

    return DEPMBuilder(conf).build()

def load_depm_from_file(filepath: str):
    try:
        with open(filepath, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"File {filepath} not found!")
        return None
    except json.JSONDecodeError as e:
        print(f"Invalid JSON: {e}")
        return None

    depm_reader = DEPMReader()
    return depm_reader.read(data)


def main():
    args = parse_args()

    if args.input_file is not None:
        if args.mode != "random":
            print(f"Warning: --mode is ignored when INPUT_FILE is provided.")
        depm = load_depm_from_file(args.input_file)
        if depm is None:
            return
    else:
        depm = load_depm_from_generated_model(args.mode)

    DEPMRenderer(output_path=args.output).render(depm)


if __name__ == "__main__":
    main()