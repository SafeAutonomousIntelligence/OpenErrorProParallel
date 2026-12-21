import json

from core.prism_converter import PrismConverter
from depm_reader import DEPMReader
from depm_writer import DEPMWriter
from backend.storm.storm_model_checker import StormModelChecker
from backend.check_goal import CheckGoal, Metric

import argparse


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("input_file", help="Path to DEPM input file")

    args = parser.parse_args()
    filepath = args.input_file

    try:
        with open(filepath, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"File {filepath} not found!")
    except json.JSONDecodeError as e:
        print(f"Invalid JSON: {e}")

    depm_reader = DEPMReader()
    depm = depm_reader.read(data)

    converter = PrismConverter(depm)
    prism_str = converter.to_prism()
    print(prism_str)

    model_checker = StormModelChecker(depm, 1e-6, 1e-3)
    goals = [CheckGoal(f, Metric.MTTF) for f in depm.failure_formulas]
    results = model_checker.check_all(goals)
    for r in results:
        print(r.probability if r.has_probability else r.mttf)
    return depm


if __name__ == '__main__':
    main()