"""Put the final exams of several runs side by side, as tables for the README.

    python scripts/report.py reports/final/*/exam.jsonl > reports/final.md"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fullerene.tasks import (JOB_STOPS, KEPT_BACK, KEPT_BACK_FAR, KEPT_BACK_NEAR,  # noqa: E402
                             OUT_OF_REACH, SCHOOL, TWINS)

Rights = Dict[str, float]
SETS = (("taught", SCHOOL), ("kept back, close", KEPT_BACK_NEAR), ("kept back, far", KEPT_BACK_FAR),
        ("kept back, all", KEPT_BACK))
LATER = ("on_the_job", "fresh")
ON_THE_JOB = sorted((kind, group, stop) for stop in JOB_STOPS for kind, group in (
    ("on_the_job", "kept"), ("on_the_job", "school"), ("fresh", "kept")))


def read(files: Sequence[str]) -> List[Dict[str, Any]]:
    return [json.loads(line) for f in files for line in Path(f).read_text("utf-8").splitlines()]


def score(right: Rights, names: Sequence[str]) -> float:
    return float(np.mean([right[n] for n in names]))


def spread(values: Sequence[float]) -> str:
    """The mean over runs, and how far runs lie from it."""
    mean = f"{100 * np.mean(values):.1f}"
    return f"{mean} ± {100 * np.std(values, ddof=1):.1f}" if len(values) > 1 else mean


def _name(row: Dict[str, Any]) -> str:
    """A pupil and how it was changed, so that two kinds are never averaged together."""
    shown = f", shown {row['shows']} times" if row.get("shows") else ""
    return row["learner"] + shown + (f" {json.dumps(row['cfg'])}" if row["cfg"] else "")


def first_sight(rows: Sequence[Dict[str, Any]]) -> Dict[str, Dict[int, Rights]]:
    """For each pupil and seed, its share of jobs done right on every task it sat."""
    out: Dict[str, Dict[int, Rights]] = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        if r["kind"] == "first_sight":
            sat = out[_name(r)][r["seed"]]
            if set(sat) & set(r["right"]):
                raise ValueError(f"{_name(r)}, seed {r['seed']}: the same exam is there twice")
            sat.update(r["right"])
    return out


def whole_benchmark(right: Rights) -> Tuple[float, int]:
    """Every page of the benchmark counts, the ones out of reach as failures."""
    if set(right) != {*SCHOOL, *KEPT_BACK, *TWINS}:
        raise ValueError("this pupil has not sat every exam")
    return sum(right.values()) / (len(right) + len(OUT_OF_REACH)), len(right) + len(OUT_OF_REACH)


def check(rows: Sequence[Dict[str, Any]]) -> None:
    """Refuse pupils who did not have the same school, or whose run was cut short."""
    schooled = [r for r in rows if r["kind"] == "schooled"]
    for r in schooled:
        if r["lived"] < r["moments"]:
            raise ValueError(f"{_name(r)}, seed {r['seed']}: school was cut short")
    if len({r["moments"] for r in schooled}) > 1 or len({r["jobs"] for r in rows}) > 1:
        raise ValueError("these pupils did not have the same school or the same exam")
    seeds: Dict[str, set] = defaultdict(set)
    for r in schooled:
        name, seed = _name(r), r["seed"]
        seeds[name].add(seed)
        mine = [m for m in rows if (_name(m), m["seed"]) == (name, seed)]
        if {m["group"] for m in mine if m["kind"] == "first_sight"} != {"school", "kept", "twins"}:
            raise ValueError(f"{name}, seed {seed} has not sat every exam")
        if sorted((m["kind"], m["group"], _stop(m)) for m in mine if m["kind"] in LATER) != ON_THE_JOB:
            raise ValueError(f"{name}, seed {seed} did not finish learning on the job")
    if len(set(map(frozenset, seeds.values()))) > 1:
        raise ValueError("these pupils were not run with the same seeds")


def _stop(row: Dict[str, Any]) -> int:
    """The planned stop: the last job of a stretch always runs a little over."""
    return min(JOB_STOPS, key=lambda s: abs(s - row["lived"]))


def main() -> None:
    rows = read(sys.argv[1:])
    check(rows)
    sat = first_sight(rows)
    print("| tasks | " + " | ".join(sat) + " |\n|---|" + "---|" * len(sat))
    for name, names in SETS:
        cells = [spread([score(r, names) for r in seeds.values() if set(names) <= set(r)])
                 for seeds in sat.values()]
        print(f"| {name} ({len(names)}) | " + " | ".join(cells) + " |")
    wholes = [[whole_benchmark(r) for r in seeds.values()] for seeds in sat.values()]
    print(f"| whole benchmark ({wholes[0][0][1]}) | "
          + " | ".join(spread([w for w, _ in ws]) for ws in wholes) + " |")
    lived = defaultdict(list)
    for r in rows:
        if r["kind"] == "schooled":
            lived[_name(r)].append(r["lived"])
    for name, many in lived.items():
        print(f"\n{name}: {', '.join(f'{m:,}' for m in many)} moments of school")
    print("\n| learning on the job | group | moments lived | right |\n|---|---|---|---|")
    jobs: Dict[Tuple[str, str, str, int], List[float]] = defaultdict(list)
    for r in rows:
        if r["kind"] in LATER:
            jobs[_name(r), r["kind"], r["group"], _stop(r)].append(
                float(np.mean(list(r["right"].values()))))
    for (learner, kind, group, stop), values in sorted(jobs.items()):
        print(f"| {learner}, {'schooled' if kind == 'on_the_job' else 'newborn'} | {group} | "
              f"{stop} | {spread(values)} |")
    print("\n| task | " + " | ".join(sat) + " |\n|---|" + "---|" * len(sat))
    for name in (*SCHOOL, *KEPT_BACK):
        print(f"| {name} | " + " | ".join(
            f"{100 * np.mean([r[name] for r in seeds.values() if name in r]):.0f}"
            for seeds in sat.values()) + " |")


if __name__ == "__main__":
    main()
