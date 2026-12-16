"""Evaluate a dispatch policy locally, with the rules of the competition.

Runs the team's policy (``-a competition``, ``competition/<season>/policy.py``) on
public instances, one instance per process and one process at a time, in the setting
of the leaderboard: fully online, objective total profit, time window 180 s. Each
decision (call to ``solve()``) may take at most 1.5 s of wall-clock time and the
constructor 60 s; an instance over the budget, crashing or stopped by the safety net
(120 s + 3 s per request) counts as a 100 % gap to optimal, as on the leaderboard.
P* comes from ``data/Real_Instances/optima.json``.

Usage:
    python -m src.evaluate_local                      # Instance_1..Instance_10
    python -m src.evaluate_local --instances 1-20
    python -m src.evaluate_local --instances 3,5 --algorithm greedy
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from functools import partial
from typing import Any, Callable, Dict, List, Optional

from src.utilities import result_columns as col
from src.utilities.enums import Objectives
from src.utilities.optima import OPTIMA_FILE_NAME, lookup_optimum
from src.utilities.paths import COMPETITION_FOLDER, REAL_INSTANCES_FOLDER

OBJECTIVE = Objectives.TOTAL_PROFIT
SOLUTION_MODE = "fully_online"
TIME_WINDOW = 180
# Safety net of the evaluation: a base plus a time per request (wall-clock seconds).
GUARD_BASE_S = 120.0
GUARD_PER_REQUEST_S = 3.0
# The evaluation pins each instance to this many logical CPUs.
THREADS = 4
FAILED_GAP = 100.0
RESULT_MARKER = "@@RESULT@@"
SEASON_PATTERN = re.compile(r"^(hiver|ete|automne)-(\d{4})$")
SEASON_ORDER = {"hiver": 0, "ete": 1, "automne": 2}


@dataclass
class InstanceRun:
    """The outcome of one instance.

    Attributes:
        instance: The instance folder name.
        status: ``ok``, ``error`` (crash) or ``timeout`` (safety net).
        results: The simulator's results when the run finished.
        optimum: P* of the instance, if shipped.
        wall_s: The wall-clock time of the whole run (s).
    """

    instance: str
    status: str
    results: Dict[str, Any] = field(default_factory=dict)
    optimum: Optional[float] = None
    wall_s: float = 0.0

    @property
    def within_budget(self) -> bool:
        """Whether the run finished within the time budget."""
        return self.status == "ok" and bool(self.results.get(col.WITHIN_BUDGET))

    @property
    def profit(self) -> Optional[float]:
        """The total profit, or None for a failed run (crash, timeout, budget)."""
        if not self.within_budget:
            return None
        value = self.results.get(col.TOTAL_PROFIT)
        return float(value) if value is not None else None

    @property
    def gap(self) -> Optional[float]:
        """The gap to optimal (%), 100 for a failed run, None without P*."""
        if self.optimum is None or self.optimum == 0:
            return None
        if self.profit is None:
            return FAILED_GAP
        return 100.0 * (self.optimum - self.profit) / self.optimum


def latest_season() -> str:
    """Return the season to evaluate.

    Returns:
        ``MTH6602_SEASON`` if set, otherwise the latest ``competition/<season>/``
        folder that holds a ``policy.py``.

    Raises:
        FileNotFoundError: If no season folder holds a policy.
    """
    season = os.environ.get("MTH6602_SEASON")
    if season:
        return season
    seasons = []
    if os.path.isdir(COMPETITION_FOLDER):
        for name in os.listdir(COMPETITION_FOLDER):
            match = SEASON_PATTERN.match(name)
            policy = os.path.join(COMPETITION_FOLDER, name, "policy.py")
            if match and os.path.isfile(policy):
                key = (int(match.group(2)), SEASON_ORDER[match.group(1)])
                seasons.append((key, name))
    if not seasons:
        raise FileNotFoundError(f"No {COMPETITION_FOLDER}/<season>/policy.py found.")
    return max(seasons)[1]


def parse_instances(spec: str) -> List[str]:
    """Parse an instance list such as ``1-10``, ``3,5`` or ``Instance_2,7-9``.

    Args:
        spec: Comma-separated numbers, ranges ``a-b`` or folder names.

    Returns:
        The instance folder names, in the given order, without duplicates.

    Raises:
        ValueError: If an item cannot be parsed.
    """
    names: List[str] = []
    for item in filter(None, (part.strip() for part in spec.split(","))):
        item = item.removeprefix("Instance_")
        if re.fullmatch(r"\d+-\d+", item):
            first, last = (int(bound) for bound in item.split("-"))
            numbers = range(first, last + 1)
        elif item.isdigit():
            numbers = range(int(item), int(item) + 1)
        else:
            raise ValueError(f"Cannot parse instance '{item}' (use e.g. 1-10 or 3,5).")
        for number in numbers:
            name = f"Instance_{number}"
            if name not in names:
                names.append(name)
    return names


def count_requests(instance_path: str) -> int:
    """Return the number of requests of an instance.

    Args:
        instance_path: The instance folder (holds ``requests.csv``).

    Returns:
        The number of lines of ``requests.csv`` minus the header.
    """
    with open(os.path.join(instance_path, "requests.csv"), encoding="utf-8") as stream:
        return max(sum(1 for _ in stream) - 1, 0)


def run_child(instance_path: str, algorithm: str, nb_scenario: int) -> None:
    """Run one instance in this process and print its results (child mode).

    Args:
        instance_path: The instance folder.
        algorithm: The algorithm name, as for ``Run_Example -a``.
        nb_scenario: The number of scenarios, for ``consensus`` only.
    """
    import logging

    from src.simulation.run_simulation import run_taxi_simulation
    from src.utilities.config import ConsensusConfig, SimulationConfig
    from src.utilities.config_tools import (
        derive_consensus_params,
        match_enum,
        resolve_release_params,
    )
    from src.utilities.enums import Algorithm, ConsensusParams, SolutionMode

    logging.getLogger().setLevel(logging.WARN)
    algorithm_enum = match_enum(algorithm, Algorithm)
    mode = match_enum(SOLUTION_MODE, SolutionMode)
    known_portion, advance_notice = resolve_release_params(mode, 0)
    consensus = None
    if algorithm_enum == Algorithm.CONSENSUS:
        nb_requests, sim_time = derive_consensus_params(instance_path)
        consensus = ConsensusConfig(
            nb_scenario=nb_scenario,
            nb_requests=nb_requests,
            generation_sim_time=sim_time,
            consensus_param=ConsensusParams.QUANTITATIVE,
            seed=0,
        )
    config = SimulationConfig(
        objective=OBJECTIVE,
        algorithm=algorithm_enum,
        known_portion=known_portion,
        advance_notice=advance_notice,
        time_window=TIME_WINDOW,
        solution_mode=mode,
        weight=1,
        consensus=consensus,
    )
    info, output = run_taxi_simulation(instance_path, config=config)
    print(RESULT_MARKER + json.dumps({**info, **output}, default=str), flush=True)


def run_instance(
    instance: str, args: argparse.Namespace, env: Dict[str, str]
) -> InstanceRun:
    """Run one instance in a child process, with the safety net as time limit.

    Args:
        instance: The instance folder name.
        args: The parsed command-line arguments.
        env: The environment of the child process.

    Returns:
        The outcome of the run.
    """
    path = os.path.join(args.folder, instance)
    optimum = lookup_optimum(args.folder, instance, OBJECTIVE, TIME_WINDOW)
    if not os.path.isdir(path):
        print(f"  {instance}: folder {path} not found", flush=True)
        return InstanceRun(instance, "error", optimum=optimum)
    timeout = GUARD_BASE_S + GUARD_PER_REQUEST_S * count_requests(path)
    cmd = [sys.executable, "-m", "src.evaluate_local", "--child", path]
    cmd += ["--algorithm", args.algorithm, "--nb-scenario", str(args.nb_scenario)]
    cpus = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else []
    pin: Optional[Callable[[], None]] = None
    if len(cpus) > THREADS:
        # Like the evaluation: the instance gets THREADS logical CPUs (Linux only).
        pin = partial(os.sched_setaffinity, 0, set(cpus[:THREADS]))

    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
            preexec_fn=pin,
        )
        status = "ok" if proc.returncode == 0 else "error"
        output = proc.stdout + proc.stderr
    except subprocess.TimeoutExpired:
        status, output = "timeout", ""
    run = InstanceRun(instance, status, optimum=optimum)
    run.wall_s = round(time.monotonic() - start, 1)
    markers = [line for line in output.splitlines() if line.startswith(RESULT_MARKER)]
    if status == "ok" and markers:
        run.results = json.loads(markers[-1].removeprefix(RESULT_MARKER))
    elif status == "ok":
        run.status = "error"
    if run.status == "error" and args.verbose:
        print(output[-3000:], flush=True)
    return run


def format_value(value: Optional[float], digits: int = 2) -> str:
    """Format a number for the table.

    Args:
        value: The number, or None.
        digits: The number of decimals.

    Returns:
        The formatted number, or ``n/a``.
    """
    return "n/a" if value is None else f"{value:.{digits}f}"


def print_table(runs: List[InstanceRun], folder: str) -> None:
    """Print one row per instance, then the mean gap to optimal.

    Args:
        runs: The outcomes of the instances.
        folder: The folder of the instances and optima.json.
    """
    header = [
        "Instance",
        "Profit",
        "P*",
        "Gap (%)",
        "% service",
        "Mean dec. (s)",
        "Max dec. (s)",
        "Within budget",
        "Status",
    ]
    rows = []
    for run in runs:
        res = run.results
        rows.append(
            [
                run.instance,
                format_value(res.get(col.TOTAL_PROFIT)),
                format_value(run.optimum),
                format_value(run.gap),
                format_value(res.get(col.PCT_SERVICE), 1),
                format_value(res.get(col.DECISION_TIME_MEAN_S), 4),
                format_value(res.get(col.DECISION_TIME_MAX_S), 4),
                "yes" if run.within_budget else "no",
                run.status,
            ]
        )
    widths = [max(len(str(r[i])) for r in [header] + rows) for i in range(len(header))]
    print(" | ".join(h.ljust(w) for h, w in zip(header, widths)))
    print("-+-".join("-" * w for w in widths))
    for row in rows:
        print(" | ".join(str(v).ljust(w) for v, w in zip(row, widths)))

    gaps = [run.gap for run in runs if run.gap is not None]
    missing = [run.instance for run in runs if run.optimum is None]
    print()
    if gaps:
        print(
            f"Mean gap to optimal: {sum(gaps) / len(gaps):.2f} % over {len(gaps)} "
            "instance(s) (failed or over budget = 100 %)"
        )
    if missing:
        print(
            f"P* unavailable for {', '.join(missing)} (no entry in "
            f"{os.path.join(folder, OPTIMA_FILE_NAME)}): "
            "gap not computed."
        )


def parse_arguments() -> argparse.Namespace:
    """Parse the command-line arguments.

    Returns:
        The parsed arguments.
    """
    parser = argparse.ArgumentParser(
        description="Evaluate a policy locally with the competition's rules.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--instances",
        default="1-10",
        help="Public instances, e.g. 1-20 or 3,5. Default: 1-10",
    )
    parser.add_argument(
        "--algorithm",
        default="competition",
        help=(
            "Algorithm, as for Run_Example -a (greedy, ranking, consensus, ...).\n"
            "Default: competition (your TeamPolicy)"
        ),
    )
    parser.add_argument(
        "--nb-scenario",
        type=int,
        default=3,
        help="Number of scenarios, for --algorithm consensus only. Default: 3",
    )
    parser.add_argument(
        "--folder",
        default=REAL_INSTANCES_FOLDER,
        help=(
            "Folder of the instances and optima.json. "
            f"Default: {REAL_INSTANCES_FOLDER}"
        ),
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Print the end of failed runs."
    )
    parser.add_argument("--child", metavar="INSTANCE_PATH", help=argparse.SUPPRESS)
    return parser.parse_args()


def main() -> None:
    """Run every instance, one at a time, and print the results."""
    args = parse_arguments()
    if args.child:
        run_child(args.child, args.algorithm, args.nb_scenario)
        return

    try:
        instances = parse_instances(args.instances)
    except ValueError as exc:
        sys.exit(str(exc))
    env = dict(os.environ)
    title = f"algorithm {args.algorithm}"
    if args.algorithm.lower() == "competition":
        try:
            env["MTH6602_SEASON"] = latest_season()
        except FileNotFoundError as exc:
            sys.exit(str(exc))
        title = f"policy competition/{env['MTH6602_SEASON']}/policy.py"
    print(
        f"Evaluating {title} on {len(instances)} instance(s): {OBJECTIVE.value}, "
        f"{SOLUTION_MODE}, time window {TIME_WINDOW} s, one instance at a time.",
        flush=True,
    )
    runs = []
    for instance in instances:
        run = run_instance(instance, args, env)
        print(
            f"  {instance}: {run.status}, profit "
            f"{format_value(run.results.get(col.TOTAL_PROFIT))}, {run.wall_s} s",
            flush=True,
        )
        runs.append(run)
    print()
    print_table(runs, args.folder)


if __name__ == "__main__":
    main()
