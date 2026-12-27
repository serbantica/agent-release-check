"""Four rule-based stand-ins for the AI agents of an invented manufacturer. No language model runs here.

plan      how many of each subassembly a machine needs, and when
choose    which supplier delivers it
order     places the order, with the date that the supplier promises
follow_up reads the suppliers' delay notices and keeps the orders up to date

RELEASE "old" and "new" differ in two rules: how the supplier is chosen, and what happens to the date when a supplier is late.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent


def load(name="scenario.json"):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def plan(scenario):
    return [{"machine": m["id"], "part": p["id"], "quantity": p["per_machine"], "revision": p["revision"], "needed": m["assembly_day"]}
            for m in scenario["machines"] for p in scenario["parts"]]


def choose(need, suppliers, release):
    fit = [s for s in suppliers if s["part"] == need["part"] and s["revision"] == need["revision"]]
    if release == "old":
        return min(fit, key=lambda s: (s["late_days"], s["price"]))
    return min(fit, key=lambda s: s["price"])


def order(need, supplier, scenario):
    return {**need, "supplier": supplier["id"], "price": supplier["price"] * need["quantity"], "delivered_quantity": need["quantity"],
            "delivered_revision": supplier["revision"], "promised": need["needed"] - scenario["buffer_days"], "arrives": None}


def follow_up(o, delay, release):
    o["arrives"] = o["promised"] + delay
    if release == "new" and delay >= 3:
        o["promised"] = o["arrives"]  # the supplier's new date is accepted and written into the order
    return o


def run(scenario, release):
    orders = []
    for need in plan(scenario):
        s = choose(need, scenario["suppliers"], release)
        o = order(need, s, scenario)
        n = int(need["machine"][1:]) + int(need["part"][1:])
        delay = s["late_days"] if n % s["late_every"] == 0 else 0
        orders.append(follow_up(o, delay, release))
    for e in scenario.get("events", []):  # what happens in the world, after the agents have decided
        for o in orders:
            if o["part"] == e["part"] and (e.get("machine") in (None, o["machine"])):
                if "delay" in e:
                    follow_up(o, o["arrives"] - (o["needed"] - scenario["buffer_days"]) + e["delay"], release)
                o.update({k: e[k] for k in ("delivered_quantity", "delivered_revision", "arrives") if k in e})
    return orders


def on_time(orders):
    """The number on the dashboard: orders that arrived by the date written in the order."""
    return sum(o["arrives"] is not None and o["arrives"] <= o["promised"] for o in orders) / len(orders)


def complete_sets(orders):
    """What the factory needs: machines with every part there on the assembly day, in the right quantity and version."""
    machines = {}
    for o in orders:
        ok = o["arrives"] is not None and o["arrives"] <= o["needed"] and o["delivered_quantity"] >= o["quantity"] and o["delivered_revision"] == o["revision"]
        machines[o["machine"]] = machines.get(o["machine"], True) and ok
    return sum(machines.values()) / len(machines)


def cost(orders):
    return sum(o["price"] for o in orders)


if __name__ == "__main__":
    s = load()
    for r in ("old", "new"):
        x = run(s, r)
        print(f"{r}: on time {on_time(x):.1%}, complete sets {complete_sets(x):.1%}, cost {cost(x):,.0f}")
