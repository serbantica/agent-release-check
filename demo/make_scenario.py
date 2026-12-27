"""Writes scenario.json: 25 machines, 12 subassemblies each, three suppliers per subassembly. Invented and fixed (no randomness)."""
import json
import pathlib

PARTS = ["main frame", "gearbox", "drive motor", "hydraulic unit", "control cabinet", "cooling unit", "spindle", "tool changer", "guide rails", "sensor harness", "safety enclosure", "operator panel"]


def scenario():
    parts, suppliers = [], []
    for i, name in enumerate(PARTS, 1):
        pid = f"P{i:02}"
        parts.append({"id": pid, "name": name, "per_machine": 1 + (i % 3 == 0) * 3, "revision": "B"})
        base = 900 + 370 * ((i * 5) % 12)
        # steady: dearer, small delays often. cheap: cheaper for some parts, rarely late but by a lot. old stock: cheapest, wrong version.
        cheap = i not in (2, 5, 9, 12)
        suppliers += [
            {"id": f"{pid}-steady", "part": pid, "price": base, "revision": "B", "late_days": 1, "late_every": 8},
            {"id": f"{pid}-cheap", "part": pid, "price": round(base * (0.94 if cheap else 1.06)), "revision": "B", "late_days": 5, "late_every": 24},
            {"id": f"{pid}-oldstock", "part": pid, "price": round(base * 0.6), "revision": "A", "late_days": 0, "late_every": 1},
        ]
    machines = [{"id": f"M{m:02}", "assembly_day": 40 + 3 * m} for m in range(1, 26)]
    return {"note": "Invented data. No real company, supplier or price.", "buffer_days": 2, "machines": machines, "parts": parts, "suppliers": suppliers, "events": []}


if __name__ == "__main__":
    f = pathlib.Path(__file__).parent / "scenario.json"
    f.write_text(json.dumps(scenario(), indent=1) + "\n", encoding="utf-8")
