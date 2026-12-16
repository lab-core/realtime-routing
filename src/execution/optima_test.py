"""Unit tests of the shipped optima (``optima.json``) and of the gap to optimal.

Run with ``python -m unittest src.execution.optima_test``.
"""

import json
import os
import tempfile
import unittest

from src.simulation.run_simulation import gap_to_optimal_percent
from src.utilities.enums import Objectives
from src.utilities.optima import OPTIMA_FILE_NAME, load_optima, lookup_optimum


class OptimaTest(unittest.TestCase):
    """Reading P* from a temporary optima file."""

    def setUp(self) -> None:
        """Write a small optima file in a temporary folder."""
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        optima = {
            "total_profit": {"Instance_1": 2000.0},
            "waiting_time": {"Instance_1": 500.0},
            "multi_objective": {"Instance_1": 2000.0},
        }
        path = os.path.join(self.folder.name, OPTIMA_FILE_NAME)
        with open(path, "w", encoding="utf-8") as stream:
            json.dump(optima, stream)

    def test_lookup(self) -> None:
        """P* is found for a shipped instance, objective and time window."""
        value = lookup_optimum(
            self.folder.name, "Instance_1", Objectives.TOTAL_PROFIT, 180
        )
        self.assertEqual(value, 2000.0)

    def test_missing_entries(self) -> None:
        """Other instances, objectives, time windows or weights give None."""
        folder = self.folder.name
        self.assertIsNone(
            lookup_optimum(folder, "Instance_2", Objectives.TOTAL_PROFIT, 180)
        )
        self.assertIsNone(
            lookup_optimum(folder, "Instance_1", Objectives.TOTAL_CUSTOMERS, 180)
        )
        self.assertIsNone(
            lookup_optimum(folder, "Instance_1", Objectives.TOTAL_PROFIT, 120)
        )
        self.assertIsNone(
            lookup_optimum(
                folder, "Instance_1", Objectives.MULTI_OBJECTIVE, 180, weight=0.5
            )
        )

    def test_missing_file(self) -> None:
        """Without optima.json, there is no P* and no error."""
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(load_optima(os.path.join(empty, OPTIMA_FILE_NAME)), {})
            self.assertIsNone(
                lookup_optimum(empty, "Instance_1", Objectives.TOTAL_PROFIT, 180)
            )

    def test_gap_orientation(self) -> None:
        """The gap is positive for a worse value, maximized or minimized."""
        self.assertEqual(
            gap_to_optimal_percent(1800.0, 2000.0, Objectives.TOTAL_PROFIT), 10.0
        )
        self.assertEqual(
            gap_to_optimal_percent(600.0, 500.0, Objectives.WAIT_TIME), 20.0
        )


if __name__ == "__main__":
    unittest.main()
