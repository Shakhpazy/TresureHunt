"""Run a Bayesian hunt in the terminal: python -m bayesian.play --help."""
import argparse
import json

from bayesian.environment import CONFIGURATIONS, NOISE_LEVELS
from bayesian.inference import SensorModel
from bayesian.session import BayesianSession


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--configuration", choices=CONFIGURATIONS, default="mixed")
    parser.add_argument("--noise", choices=NOISE_LEVELS, default="medium")
    parser.add_argument("--fp", type=float)
    parser.add_argument("--fn", type=float)
    parser.add_argument("--max-moves", type=int, default=800)
    parser.add_argument("--plots", help="optional plot output directory")
    parser.add_argument("--quiet", action="store_true")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    preset = NOISE_LEVELS[args.noise]
    sensor = SensorModel(preset.false_positive if args.fp is None else args.fp,
                         preset.false_negative if args.fn is None else args.fn)
    session = BayesianSession(args.seed, args.configuration, sensor, args.max_moves)
    while session.step():
        if not args.quiet:
            print(f"{session.last_action} | entropy {session.belief.entropy():.3f} nats")
    print(json.dumps(session.result(), indent=2))
    if args.plots:
        from bayesian.plots import save_plots
        save_plots(session, args.plots)


if __name__ == "__main__":
    main()
