import csv
import json
import math
import time
import queue
import multiprocessing as mp

from stormpy.info import storm_build_type

from backend.check_goal import CheckGoal, Metric
from backend.monte_carlo.monte_carlo_checker import MonteCarloChecker
from backend.result import CheckerResults, FailureResult
from backend.storm.storm_model_checker import StormModelChecker
from core.model.depm import DEPM
from core.prism_converter import PrismConverter
from generator.depm_builder import DEPMBuilder
from generator.generator_config import GeneratorConfig


class ModelCheckerExperiment:
    def __init__(
            self,
            mttf_count: int,
            prob_count: int,
            storm_build_timeout: float,
            storm_check_timeout: float,
            storm_prob_precision: float,
            storm_mttf_precision: float,
            mc_prob_precision: float,
            mc_mttf_precision: float,
            mc_confidence: float,
    ):
        self.mttf_count = mttf_count
        self.prob_count = prob_count
        self.storm_build_timeout = storm_build_timeout
        self.storm_check_timeout = storm_check_timeout
        self.storm_prob_precision = storm_prob_precision
        self.storm_mttf_precision = storm_mttf_precision
        self.mc_prob_precision = mc_prob_precision
        self.mc_mttf_precision = mc_mttf_precision
        self.mc_confidence = mc_confidence

        self._paired_results: list[dict] = []
        self._total_failures_checked: int = 0
        self._total_mttf_checked: int = 0
        self._total_prob_checked: int = 0
        self._mc_skipped: int = 0
        self._total_elapsed: float = 0

    @property
    def max_failures(self) -> int:
        return self.mttf_count + self.prob_count

    @property
    def total_failures_checked(self) -> int:
        return self._total_failures_checked

    @property
    def mttf_fraction(self) -> float:
        if self._total_failures_checked == 0:
            return 0.0
        return self._total_mttf_checked / self._total_failures_checked

    @property
    def mc_skipped(self) -> int:
        return self._mc_skipped

    @property
    def paired_results(self) -> list[dict]:
        return list(self._paired_results)

    def run(self) -> dict:
        """Run the experiment until max_failures is reached. Returns a summary dict."""
        start = time.perf_counter()
        self._reset()
        mttf_conf = GeneratorConfig().mttf()
        prob_conf = GeneratorConfig().probability()

        print(f"Starting experiment. Target: {self.mttf_count} MTTF, {self.prob_count} Prob.")

        while self._total_failures_checked < self.max_failures:
            mttf_needed = self._total_mttf_checked < self.mttf_count
            prob_needed = self._total_prob_checked < self.prob_count

            if mttf_needed:
                conf = mttf_conf
                metric = Metric.MTTF
            elif prob_needed:
                conf = prob_conf
                metric = Metric.PROBABILITY
            else:
                raise ValueError("mttf and prob no need")

            depm = DEPMBuilder(conf).build()
            print(PrismConverter(depm).to_prism())
            goals = [CheckGoal(f, metric) for f in depm.failure_formulas]

            storm_results = self._run_storm(depm, goals)
            if not storm_results:
                print("  No valid Storm results from this model, regenerating...")
                continue

            mc_goals = [r.goal for r in storm_results if r.has_probability or r.has_mttf]
            if not mc_goals:
                print("  No valid Storm results from this model, regenerating...")
                continue

            mc_results = self._run_monte_carlo(depm, mc_goals)
            self._pair_and_collect(depm, storm_results, mc_results)

            print(f"  Progress: MTTF {self._total_mttf_checked}/{self.mttf_count} | "
                  f"Prob {self._total_prob_checked}/{self.prob_count}\n")

        self._total_elapsed = time.perf_counter() - start

        return self._build_summary()

    def _reset(self):
        self._paired_results = []
        self._total_failures_checked = 0
        self._total_mttf_checked = 0
        self._total_prob_checked = 0
        self._mc_skipped = 0

    def _run_storm(self, depm: DEPM, goals: list[CheckGoal]) -> CheckerResults:
        q = mp.Queue()

        def _target():
            try:
                checker = StormModelChecker(depm, self.storm_prob_precision, self.storm_mttf_precision)
                checker.build(goals)
                q.put("built")
                for g in goals:
                    q.put(checker.check(g))
            except Exception as e:
                q.put(e)

        proc = mp.Process(target=_target)
        proc.start()

        built = False
        results = []
        current_goal = None
        try:
            msg = q.get(timeout=self.storm_build_timeout)
            if isinstance(msg, Exception):
                raise msg
            built = True

            for g in goals:
                current_goal = g
                res = q.get(timeout=self.storm_check_timeout)
                if isinstance(res, Exception):
                    raise res
                results.append(res)

                metric_label = "MTTF" if res.has_mttf else "Prob"
                value = res.mttf if res.has_mttf else res.probability
                print(f"  Storm OK: {g.failure.name} | {metric_label} = {value:.6f}")
        except queue.Empty:
                if not built:
                    print(f"    Storm build TIMEOUT")
                else:
                    print(f"    Storm check TIMEOUT: {current_goal.failure.name}")
        finally:
            if proc.is_alive():
                proc.kill()
            proc.join()

        return CheckerResults(results)

    def _run_monte_carlo(self, depm: DEPM, goals: list):
        """Run Monte Carlo for the given goals and return results."""
        checker = MonteCarloChecker(
            depm, self.mc_prob_precision, self.mc_mttf_precision, self.mc_confidence
        )
        return checker.check_all(goals)

    def _pair_and_collect(self, depm: DEPM, storm_results: CheckerResults, mc_results: CheckerResults):
        """Compare Storm and MC results and append to paired_results."""
        for mc_result in mc_results:
            failure_name = mc_result.goal.failure.name
            metric = mc_result.goal.metric
            storm_r = storm_results.get(failure_name, metric)

            if not mc_result.converged:
                print(f"  MC did not converge for: {failure_name} — skipping comparison.")
                self._mc_skipped += 1
                continue

            is_mttf = metric == Metric.MTTF
            if is_mttf and mc_result.mttf == math.inf:
                print(f"  MC mttf value is inf. Skipping comparison.")
                self._mc_skipped += 1
                continue

            if is_mttf and self._total_mttf_checked >= self.mttf_count:
                continue
            if not is_mttf and self._total_prob_checked >= self.prob_count:
                continue

            if storm_r.has_mttf:
                storm_val = storm_r.mttf
                mc_val = mc_result.mttf
                storm_tol = self.storm_mttf_precision
                mc_tol = self.mc_mttf_precision
            else:
                storm_val = storm_r.probability
                mc_val = mc_result.probability
                storm_tol = self.storm_prob_precision
                mc_tol = self.mc_prob_precision

            is_close = self._is_close(storm_val, storm_tol, mc_val, mc_tol)

            self._total_failures_checked += 1
            if metric == Metric.MTTF:
                self._total_mttf_checked += 1
            else:
                self._total_prob_checked += 1

            self._paired_results.append({
                "metric": metric,
                "storm_val": storm_val,
                "mc_val": mc_val,
                "is_close": is_close,
            })

            print(f"  [{self._total_failures_checked}/{self.max_failures}] "
                  f"Compared: {failure_name} | {metric} | "
                  f"Storm={storm_val:.6f}, MC={mc_val:.6f}")

    def _is_close(self, a: float, a_tol: float, b: float, b_tol: float) -> bool:
        a_abs_tol = a * a_tol
        b_abs_tol = b * b_tol
        combined = math.sqrt(a_abs_tol**2 + b_abs_tol**2)
        return abs(a - b) <= combined

    def _build_summary(self) -> dict:
        results = self._paired_results
        total = len(results)
        mttf_count = self._total_mttf_checked
        prob_count = self._total_prob_checked
        close_count = sum(1 for r in results if r["is_close"])
        mttf_close = sum(1 for r in results if r["metric"] == Metric.MTTF and r["is_close"])
        prob_close = sum(1 for r in results if r["metric"] == Metric.PROBABILITY and r["is_close"])
        mismatches = [r for r in results if not r["is_close"]]

        summary = {
            "total": total,
            "mttf_count": mttf_count,
            "prob_count": prob_count,
            "close_count": close_count,
            "mttf_close": mttf_close,
            "prob_close": prob_close,
            "mc_skipped": self._mc_skipped,
            "mismatches": mismatches,
            "total_elapsed": self._total_elapsed,
        }
        self._print_summary(summary)
        return summary

    @staticmethod
    def _print_summary(s: dict):
        total = s["total"]
        print("\n" + "=" * 60)
        print("EXPERIMENT COMPLETE")
        print("=" * 60)
        print(f"Total compared       : {total}")
        print(f"MTTF results         : {s['mttf_count']}")
        print(f"Probability results  : {s['prob_count']}")
        print(f"MC skipped (no conv.): {s['mc_skipped']}")
        print(f"Total elapsed time   : {s['total_elapsed']:.6f}")
        print()

        def _pct(num, den):
            return f"{num}/{den} ({num / den:.1%})" if den else "N/A"

        print(f"Close (overall)      : {_pct(s['close_count'], total)}")
        print(f"Close (MTTF)         : {_pct(s['mttf_close'], s['mttf_count'])}")
        print(f"Close (Prob)         : {_pct(s['prob_close'], s['prob_count'])}")

        if s["mismatches"]:
            print(f"\nMismatches ({len(s['mismatches'])}):")
            for r in s["mismatches"]:
                print(f" [{r['metric']}]: "
                      f"Storm={r['storm_val']:.6f}, MC={r['mc_val']:.6f}")
        else:
            print("\nAll results matched within tolerance. ✓")

    def save_results(self, directory: str = "data"):
        import os
        os.makedirs(directory, exist_ok=True)
        fields = ["storm_val", "mc_val", "is_close"]
        for metric, filename in [(Metric.MTTF, "results_mttf.csv"),
                                 (Metric.PROBABILITY, "results_prob.csv")]:
            rows = [r for r in self._paired_results if r["metric"] == metric]
            with open(f"{directory}/{filename}", "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)

    def save_summary(self, directory: str = "data"):
        summary = {
            "total": self._total_failures_checked,
            "mttf_count": self._total_mttf_checked,
            "prob_count": self._total_prob_checked,
            "mc_skipped": self._mc_skipped,
            "close_count": sum(1 for r in self._paired_results if r["is_close"]),
            "mttf_close": sum(1 for r in self._paired_results if r["metric"] == Metric.MTTF and r["is_close"]),
            "prob_close": sum(1 for r in self._paired_results if r["metric"] == Metric.PROBABILITY and r["is_close"]),
            "mismatches": [
                {
                    "metric": str(r["metric"]),
                    "storm_val": r["storm_val"],
                    "mc_val": r["mc_val"],
                }
                for r in self._paired_results if not r["is_close"]
            ],
            "elapsed_time": self._total_elapsed,
        }
        with open(f"{directory}/summary.json", "w") as f:
            json.dump(summary, f, indent=2)
