"""Load a team's competition policy from ``competition/<season>/policy.py``.

Season folders are named like ``hiver-2027``, which is not a valid Python package name,
so the module is loaded from its file path rather than imported.
"""

from __future__ import annotations

import importlib.util
import os
from typing import Optional, Type

from src.solvers.solver import Solver
from src.utilities.paths import COMPETITION_FOLDER, CURRENT_SEASON


def load_team_policy(season: Optional[str] = None) -> Type[Solver]:
    """Return the ``TeamPolicy`` class of a season.

    Args:
        season: The season folder, e.g. ``hiver-2027``. Defaults to the active season
            (``MTH6602_SEASON`` environment variable, else ``CURRENT_SEASON``).

    Returns:
        The ``TeamPolicy`` class, a subclass of ``Solver``.

    Raises:
        FileNotFoundError: If the season has no ``policy.py``.
        TypeError: If ``TeamPolicy`` is missing or does not derive from ``Solver``.
    """
    season = season or CURRENT_SEASON
    path = os.path.join(COMPETITION_FOLDER, season, "policy.py")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"No competition policy for season {season}: {path}")
    spec = importlib.util.spec_from_file_location(f"team_policy_{season}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    policy = getattr(module, "TeamPolicy", None)
    if not (isinstance(policy, type) and issubclass(policy, Solver)):
        raise TypeError(f"{path} must define a class TeamPolicy derived from Solver.")
    return policy
