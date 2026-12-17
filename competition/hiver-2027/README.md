# Competition, Winter 2027

Inscription, rules and leaderboard: <https://lab-core.github.io/realtime-routing-competition/>

## Time budget

A dispatcher works in real time, so your policy has a time budget, measured in
wall-clock time (`time.perf_counter`):

- **Initialization**: do all the set-up work (imports, loading models, building
  Gurobi environments, precomputations) in the constructor of `TeamPolicy`. It may take
  **60 s** and is not counted in the decisions.
- **Each decision** (each call to `solve()`) may take at most **1.5 s**.
- **Threads**: your policy may use up to **4 threads** (Gurobi `Threads`, a process
  or thread pool, ...). During the evaluation each instance is pinned to 4 logical
  CPUs (hyperthreads), so more threads only compete with each other.

**An instance that exceeds either limit fails** (100 % gap to optimal). `Run_Example`
prints `Init time (s)`, `Max decision time (s)`, `Mean decision time (s)` and `Within
time budget` so you can check before submitting. The evaluation machine is slower than
a recent laptop and shared with other jobs: the leaderboard shows the mean and maximum
time per decision of your submissions as measured there, so keep a margin. As a safety
net, an instance is also stopped after 120 s + 3 s per request (about 17 min for 300
requests).

## How you are ranked

The objective is the **total profit** (fully online, 180 s time window). The score is the
**gap to optimal**: the gap between your profit and the optimal offline profit (full
information, computed once with Gurobi by column generation, within 1 % of the true
optimum, certified by a bound; a profit above it counts as 0 %) on the same instance, in
%, averaged over the hidden instances. Lower is better; 0 % is the optimum. A failed or timed-out instance counts as
100 %. Every team is evaluated on the same hidden instances; Greedy and Consensus are
shown as references.

- **During the session**, the leaderboard uses 10 hidden instances drawn from the same
  distribution as the public ones (300 requests, 30 vehicles).
- **The final ranking** uses a second hidden set, evaluated once after the deadline on
  your best on-time submission (the one the leaderboard shows): 6 instances from the
  same distribution and 4 **outside it**, with 200 to 450 requests and 20 to 40
  vehicles. Use the instance generator (`task_type: create_instance`,
  `start_index` above 20) to test your policy on such instances.
- **A first submission is mandatory in week 10**, with any policy (even Greedy), to
  check that your submission chain works.

Locally, `Run_Example` prints `Gap to optimal (%)`: against TP1's offline results
when they exist for the instance (`python -m src.main -sn TP1`), otherwise against the P*
shipped in `data/Real_Instances/optima.json` (public instances, 180 s time window).

## What you submit

Only this folder, `competition/hiver-2027/`. It must contain `policy.py`, which defines a
class `TeamPolicy` derived from `Solver` (the template derives from `OnlineSolver`).
Put every helper and trained model your policy needs in this folder (50 MB in total at
most). The evaluator copies this folder into its own reference code: your changes
anywhere else in the repository are ignored, and the score is computed by the reference
simulator, not by your code.

Available packages: those of `requirements.txt` (numpy, scipy, torch, gurobipy, ...).
Gurobi and your own code share the 4 logical CPUs of the instance.

## Register your team (once)

1. Keep your team's repository **private** (a copy of this template).
2. Register on the competition page (link at the top): one member fills in the form with
   the team's pseudonym and the repository (`account/repository`); no names.
3. Within 15 minutes, the team's **deploy key** appears in the "Registered teams" table of
   the page. Add it in your repository's *Settings → Deploy keys → Add deploy key*,
   **checking** "Allow write access". The status turns to "connected" at the next check
   (10 minutes at most): turing can now read your tags and push your private reports
   (below).
4. Also check *Settings → Actions → General → Allow GitHub Actions to create and approve
   pull requests*, so that each report opens a pull request (otherwise, an issue).

## How to submit

Push a tag named `hiver-2027-<n>` on the commit to evaluate:

```bash
git tag hiver-2027-1
git push origin hiver-2027-1
```

- Turing checks for new tags every 10 minutes.
- **One evaluation per team per day** (Montréal time): the first new tag seen that day is
  evaluated; later tags of the same day are ignored. Use the public instances to test
  locally as often as you want.
- A submission is on time if turing has **seen** its tag before the deadline; the commit
  date does not matter.
- A tag name can be reused after deleting it (`git push --delete origin hiver-2027-1`):
  if it then points to another commit, it is a new submission (same daily limit); on the
  same commit, it is not evaluated again.

## Your private report

For **each** submission (each tag on a commit, including a tag moved to another
commit), turing pushes a branch `evaluation/<tag>-<sha7>` to your repository. It adds one
file, `evaluations/<tag>-<sha7>.md`, on top of the submitted commit, and the workflow
`.github/workflows/evaluation-report.yml` opens a pull request with it (keep this
workflow). The report gives the status of the submission (evaluated, ignored by the daily
limit, or invalid with the reason) and, per hidden instance, its status (ok, decision over
1.5 s, constructor over 60 s, timeout, killed, crash with the exception type), gap to
optimal and times. No log is returned (hidden instances): reproduce an error with
`python -m src.evaluate_local`. Close or merge the pull request as you like. The public
leaderboard only shows your best submission.

## Example: a random policy

The smallest valid policy assigns each request to a random vehicle that can still reach
it in time (it uses the helpers of `Solver`/`OnlineSolver`; the evaluator runs the
reference implementation of these helpers, locally you need yours from TP1):

```python
import random

class TeamPolicy(OnlineSolver):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.rng = random.Random(0)  # reproducible

    # online_solver() as in the template, then:
    def assign(self, requests, rejected_trips):
        assigned = []
        for trip in requests:
            self.determine_available_vehicles(trip)
            available = self.get_available_vehicles()
            if not available:
                rejected_trips.append(trip)
                continue
            vehicle_id = self.rng.choice(list(available))
            self.assign_trip_to_vehicle(available[vehicle_id], trip)
            assigned.append(trip)
        return assigned
```

## Test locally

One instance, with the full result table:

```bash
python -m src.Run_Example -a competition -m fully_online -o total_profit -i Instance_1
```

Several public instances, with the rules of the leaderboard (fully online, total profit,
180 s time window, 1.5 s per decision, 60 s for the constructor, one instance at a time
in its own process, safety net of 120 s + 3 s per request):

```bash
python -m src.evaluate_local                         # Instance_1 to Instance_10
python -m src.evaluate_local --instances 1-20        # or e.g. --instances 3,5
python -m src.evaluate_local --algorithm greedy      # a built-in algorithm, same rules
```

It prints, for each instance, the profit, P* (from `data/Real_Instances/optima.json`),
the gap to optimal (%), the % of service, the mean and maximum time per decision and
whether the run is within the time budget, then the mean gap. As on the leaderboard, an
instance that crashes or exceeds the budget counts as 100 %. The season is the latest
`competition/<season>/` folder (or `MTH6602_SEASON`). Your laptop is probably faster than
the evaluation machine: keep a margin on the time per decision. This command is also how
the jury reproduces your local results.
