"""The proofs of the demo. checks.py <measure> <at least>; for cost: at most. The release comes from release.txt."""
import sys

import agents

MEASURES = {"on_time": agents.on_time, "complete_sets": agents.complete_sets, "cost": agents.cost}

if __name__ == "__main__":
    name, limit = sys.argv[1], float(sys.argv[2])
    value = MEASURES[name](agents.run(agents.load(), (agents.HERE / "release.txt").read_text().strip()))
    ok = value <= limit if name == "cost" else value >= limit
    print(f"{name} is {value:,.0f}, limit {limit:,.0f}" if name == "cost" else f"{name} is {value:.1%}, limit {limit:.1%}")
    sys.exit(not ok)
