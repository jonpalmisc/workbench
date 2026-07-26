#!/usr/bin/env python3

import argparse
import random


def simulate(trials: int, seed: int | None = None) -> tuple[float, float]:
    rng = random.Random(seed)

    keep_highest_total = 0
    d20_plus_d4_total = 0

    for _ in range(trials):
        keep_highest_total += max(rng.randint(1, 20), rng.randint(1, 20))
        d20_plus_d4_total += rng.randint(1, 20) + rng.randint(1, 4)

    return keep_highest_total / trials, d20_plus_d4_total / trials


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-n",
        "--trials",
        type=int,
        default=1_000_000,
        help="number of trials for each strategy (default: 1m)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="random seed for reproducible results",
    )
    args = parser.parse_args()

    keep_highest, d20_plus_d4 = simulate(args.trials, args.seed)
    difference = keep_highest - d20_plus_d4

    print(f"Trials per strategy:    {args.trials:,}")
    print(f"Highest of 2xD20:       {keep_highest:.4f}")
    print(f"1xD20 + 1xD4:           {d20_plus_d4:.4f}")
    print(f"Difference:             {difference:+.4f}")

    if difference > 0:
        print("Winner: Highest of 2xD20")
    else:
        print("Winner: 1xD20 + 1xD4")


if __name__ == "__main__":
    main()
