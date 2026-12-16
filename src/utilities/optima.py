"""Offline optima (P*) shipped with the public instances.

``data/Real_Instances/optima.json`` holds the offline optimum (full information,
offline MIP) of every public instance, for a time window of 180 s, as
``{objective: {instance: P*}}``, e.g. ``{"total_profit": {"Instance_1": 2581.4}}``.
It lets ``Run_Example`` print the gap to optimal without running TP1 first.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Dict, Optional

from src.utilities.enums import Objectives

logger = logging.getLogger(__name__)

OPTIMA_FILE_NAME = "optima.json"
# The shipped optima were computed for this time window only.
OPTIMA_TIME_WINDOW = 180
# multi_objective optima were computed with this profit weight (pure profit).
OPTIMA_WEIGHT = 1.0


def load_optima(path: str) -> Dict[str, Dict[str, float]]:
    """Read an optima file.

    Args:
        path: The path of the JSON file ``{objective: {instance: P*}}``.

    Returns:
        The optima, or an empty dictionary if the file is missing or unreadable.
    """
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, ValueError) as exc:
        logger.warning("Ignoring %s: %s", path, exc)
        return {}
    if not isinstance(data, dict):
        logger.warning("Ignoring %s: not a JSON object.", path)
        return {}
    return {
        objective: values
        for objective, values in data.items()
        if isinstance(values, dict)
    }


def lookup_optimum(
    instances_folder: str,
    instance: str,
    objective: Objectives,
    time_window: int,
    weight: float = OPTIMA_WEIGHT,
) -> Optional[float]:
    """Return the shipped P* of an instance, if there is one for these settings.

    Args:
        instances_folder: The folder holding the instances and ``optima.json``.
        instance: The instance folder name, e.g. ``Instance_1``.
        objective: The objective of the run.
        time_window: The time window of the run (s); only 180 s is shipped.
        weight: The profit weight of the run, used by ``multi_objective`` only.

    Returns:
        P*, or None if the file, the objective or the instance is missing, or if the
        settings differ from those the optima were computed with, or if P* is 0.
    """
    if time_window != OPTIMA_TIME_WINDOW:
        return None
    if objective == Objectives.MULTI_OBJECTIVE and weight != OPTIMA_WEIGHT:
        return None
    optima = load_optima(os.path.join(instances_folder, OPTIMA_FILE_NAME))
    value = optima.get(objective.value, {}).get(instance)
    try:
        optimum = float(value) if value is not None else None
    except (TypeError, ValueError):
        return None
    # A zero optimum (total_cost, total_empty_travel_time: serve nobody) has no
    # relative gap.
    return optimum or None
