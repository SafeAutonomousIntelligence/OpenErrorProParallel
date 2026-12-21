import argparse
from model_checker_experiment import ModelCheckerExperiment


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run Storm vs Monte Carlo validation experiment."
    )

    parser.add_argument("--mttf-count", type=int, default=100,
                        help="Number of MTTF results to collect (default: 500)")
    parser.add_argument("--prob-count", type=int, default=0,
                        help="Number of probability results to collect (default: 500)")
    parser.add_argument("--storm-build-timeout", type=float, default=120.0,
                        help="Timeout in seconds for storm model build (default: 120)")
    parser.add_argument("--storm-check-timeout", type=float, default=60.0,
                        help="Timeout in seconds for each Storm check (default: 60)")
    parser.add_argument("--storm-prob-precision", type=float, default=1e-4,
                        help="Storm precision for probability checks (default: 1e-6)")
    parser.add_argument("--storm-mttf-precision", type=float, default=1e-3,
                        help="Storm precision for MTTF checks (default: 1e-3)")
    parser.add_argument("--mc-prob-precision", type=float, default=1e-2,
                        help="Monte Carlo precision for probability checks (default: 1e-2)")
    parser.add_argument("--mc-mttf-precision", type=float, default=1e-2,
                        help="Monte Carlo precision for MTTF checks (default: 1e-2)")
    parser.add_argument("--mc-confidence", type=float, default=0.95,
                        help="Monte Carlo confidence level (default: 0.95)")
    parser.add_argument("--output-dir", type=str, default="data",
                        help="Directory to save results and summary (default: data)")

    return parser.parse_args()


def main():
    args = parse_args()

    experiment = ModelCheckerExperiment(
        mttf_count=args.mttf_count,
        prob_count=args.prob_count,
        storm_build_timeout=args.storm_build_timeout,
        storm_check_timeout=args.storm_check_timeout,
        storm_prob_precision=args.storm_prob_precision,
        storm_mttf_precision=args.storm_mttf_precision,
        mc_prob_precision=args.mc_prob_precision,
        mc_mttf_precision=args.mc_mttf_precision,
        mc_confidence=args.mc_confidence,
    )

    experiment.run()
    experiment.save_results(args.output_dir)
    experiment.save_summary(args.output_dir)

    print(f"\nResults saved to: {args.output_dir}/")


if __name__ == "__main__":
    main()