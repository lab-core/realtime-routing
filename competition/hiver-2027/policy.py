"""Your team's dispatch policy for the Winter 2027 competition.

Only this folder (``competition/hiver-2027/``) is copied into the evaluation
environment: everything your policy needs (helpers, trained weights, ...) must live
here. The rest of your repository is ignored, including your changes to ``src/``.

Test locally with:
    python -m src.Run_Example -a competition -m fully_online -i Instance_1
"""

from __future__ import annotations

from typing import List

from src.solvers.online_solver import OnlineSolver
from src.utilities.types import TripLike, VehicleLike


class TeamPolicy(OnlineSolver):
    """Dispatch policy called by the simulator each time new requests arrive.

    You inherit the helpers of ``Solver`` (``calc_reach_time``,
    ``assign_trip_to_vehicle``, ``self.vehicle_request_assign``, ``self.durations``,
    ``self.costs``, ...). The evaluator uses its own reference implementation of
    ``Solver`` for feasibility checks and scoring.
    """

    def online_solver(
        self,
        K: List[VehicleLike],
        P_not_assigned: List[TripLike],
        rejected_trips: List[TripLike],
    ) -> None:
        """Assign the pending requests, then check and score the plan.

        Args:
            K: The vehicles.
            P_not_assigned: The requests waiting for an assignment.
            rejected_trips: Append here the requests you decide not to serve.

        Raises:
            ValueError: If the resulting plan is infeasible.
        """
        requests = sorted(P_not_assigned, key=lambda trip: trip.ready_time)
        assigned = self.assign(requests, rejected_trips)
        self.create_online_solution()
        if not self.verify_constraints(K, assigned):
            raise ValueError("The team policy produced an infeasible plan.")
        self.calc_objective_value(K, requests)

    def assign(
        self, requests: List[TripLike], rejected_trips: List[TripLike]
    ) -> List[TripLike]:
        """Choose a vehicle for each request, or reject it.

        Args:
            requests: The pending requests, sorted by ready time.
            rejected_trips: Append here the requests you reject.

        Returns:
            The requests you assigned (each with ``assign_trip_to_vehicle``).
        """
        raise NotImplementedError("Implement your team's policy here.")
