"""Reproduce the nine configuration/noise groups, ten seeds per group."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from bayesian.environment import CONFIGURATIONS, NOISE_LEVELS
from bayesian.session import BayesianSession


def summary_table(results):
    lines = ["| Grid | Noise | Runs | Found / total | All-found | Moves | Scans | First moves | First scans | First H | Initial H | Final H | Traps | Seconds | Score |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for configuration in CONFIGURATIONS:
        for noise in NOISE_LEVELS:
            group = [row for row in results if row["configuration"] == configuration and row["noise"] == noise]
            if not group:
                continue
            first = [row["first_detection"] for row in group if row["first_detection"] is not None]
            first_values = [f"{mean(row[key] for row in first):.2f}" if first else "n/a"
                            for key in ("moves", "scans", "entropy")]
            values = [configuration, noise, str(len(group)),
                      f"{mean(row['accuracy'] for row in group):.1%}",
                      f"{mean(row['success'] for row in group):.1%}",
                      *[f"{mean(row[key] for row in group):.2f}" for key in ("moves", "scans")],
                      *first_values,
                      *[f"{mean(row[key] for row in group):.3f}" for key in
                        ("initial_entropy", "final_entropy", "traps", "seconds", "score")]]
            lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def noise_table(results):
    """The assignment's layout: one row per noise level, pooling the grid configurations.

    Detection is the first treasure collected, with entropy read just before that move.
    Accuracy is the share of treasures collected, over every run. The other columns
    can only average the runs that detected something.
    """
    lines = ["| Noise Level | Avg Steps to Detect Treasure | Avg Number of Scans | Avg Entropy at Detection | Detection Accuracy |",
             "|---|---|---|---|---|"]
    for noise in NOISE_LEVELS:
        group = [row for row in results if row["noise"] == noise]
        if not group:
            continue
        first = [row["first_detection"] for row in group if row["first_detection"] is not None]
        values = [f"{mean(row[key] for row in first):.{digits}f}" if first else "n/a"
                  for key, digits in (("moves", 1), ("scans", 1), ("entropy", 2))]
        accuracy = f"{mean(row['accuracy'] for row in group):.1%}"
        lines.append("| " + " | ".join([f"{noise.capitalize()} Noise", *values, accuracy]) + " |")
    return "\n".join(lines)


def run_experiments(seeds, output, max_moves=800, plots=True):
    seeds = list(seeds)
    if not seeds:
        raise ValueError("at least one seed is required")
    directory = Path(output)
    directory.mkdir(parents=True, exist_ok=True)
    results, history = [], []
    for configuration in CONFIGURATIONS:
        for noise, sensor in NOISE_LEVELS.items():
            for seed in seeds:
                session = BayesianSession(seed, configuration, sensor, max_moves)
                result = session.run()
                result["noise"] = noise
                result["max_moves"] = max_moves
                results.append(result)
                history.extend(dict(configuration=configuration, noise=noise, seed=seed, **row)
                               for row in session.entropy_history)
                if seed == seeds[0]:
                    example = directory / f"{configuration}_{noise}"
                    example.mkdir(exist_ok=True)
                    snapshots = {name: [[row, col, value] for (row, col), value in posterior.items()]
                                 for name, posterior in session.snapshots.items()}
                    (example / "trace.json").write_text(json.dumps(dict(
                        snapshots=snapshots, events=session.events, path=session.path), indent=2), encoding="utf-8")
                    if plots:
                        from bayesian.plots import save_plots
                        save_plots(session, example)
            print(f"Finished {configuration} / {noise}", flush=True)
    (directory / "runs.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    with (directory / "entropy.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["configuration", "noise", "seed", "scan", "moves", "entropy"])
        writer.writeheader()
        writer.writerows(history)
    table = noise_table(results) + "\n\n" + summary_table(results)
    (directory / "summary.md").write_text(table + "\n", encoding="utf-8")
    print(table)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=10, help="number of seeds, starting at --start-seed")
    parser.add_argument("--start-seed", type=int, default=0)
    parser.add_argument("--max-moves", type=int, default=800)
    parser.add_argument("--output", default="results/bayesian")
    parser.add_argument("--no-plots", action="store_true")
    args = parser.parse_args(argv)
    if args.seeds < 1:
        parser.error("--seeds must be positive")
    run_experiments(range(args.start_seed, args.start_seed + args.seeds),
                    args.output, args.max_moves, not args.no_plots)


if __name__ == "__main__":
    main()
