# Competition, Winter 2027

Inscription, rules and leaderboard: <https://lab-core.github.io/mth6602-leaderboard/>

## What you submit

Only this folder, `competition/hiver-2027/`. It must contain `policy.py`, which defines a
class `TeamPolicy` derived from `Solver` (the template derives from `OnlineSolver`).
Put every helper and trained model your policy needs in this folder (50 MB in total at
most). The evaluator copies this folder into its own reference code: your changes
anywhere else in the repository are ignored, and the score is computed by the reference
simulator, not by your code.

Available packages: those of `requirements.txt` (numpy, scipy, torch, gurobipy, ...).
Gurobi is limited to 2 threads during the evaluation.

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

## Test locally

```bash
python -m src.Run_Example -a competition -m fully_online -i Instance_1
```
