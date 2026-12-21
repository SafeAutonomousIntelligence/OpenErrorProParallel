import argparse
from pathlib import Path

from core.depm_writer import DEPMWriter
from generator.depm_builder import DEPMBuilder
from generator.generator_config import GeneratorConfig


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate DEPM models.")

    parser.add_argument("--config", choices=["mttf", "probability"])
    parser.add_argument("--config-path", type=Path, metavar="PATH",
                        help="Path to config file.")
    parser.add_argument("-n", type=int, default=1, help="Number of models to generate.")
    parser.add_argument("--output", type=Path, default="generated_models", help="Output directory.")

    return parser


def validate(args, parser):
    if args.config == "" and args.config_path is None:
        parser.error("no config or config_path provided")


def main():
    parser = build_parser()
    args = parser.parse_args()
    validate(args, parser)

    conf = (
        GeneratorConfig().mttf() if args.config == "mttf" else
        GeneratorConfig().probability() if args.config == "probability" else
        GeneratorConfig().load(args.config_path)
    )

    args.output.mkdir(parents=True, exist_ok=True)

    for i in range(args.n):
        depm = DEPMBuilder(conf).build()
        writer = DEPMWriter(args.output / f"model_{i:04d}.json")
        writer.write(depm)


if __name__ == "__main__":
    main()
