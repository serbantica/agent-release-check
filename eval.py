#!/usr/bin/env python3
"""Measures C1 to C3 on evalset/cases.py and writes results/eval.json. C4 is read from results/public-repos.json, C5 is not measured."""
import concurrent.futures
import datetime
import json
import pathlib
import shlex
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).parent
sys.path[:0] = [str(ROOT), str(ROOT / "evalset")]
import cases  # noqa: E402
import release_check as rc  # noqa: E402


def run(group, c):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "p"
        shutil.copytree(ROOT / "demo", p, ignore=shutil.ignore_patterns("validation.toml", "__pycache__"))
        for name, body in c["files"].items():
            (p / name).parent.mkdir(parents=True, exist_ok=True)
            (p / name).write_text(body, encoding="utf-8")
        for cmd in c["before"]:
            if cmd.startswith("rc "):
                cmd = f"{shlex.quote(sys.executable)} {shlex.quote(str(ROOT / 'release_check.py'))} {cmd[3:]}"
            subprocess.run(["bash", "-c", cmd], cwd=p, check=True, capture_output=True)
        if group == "silent":  # is the problem really silent? The proof has to stay green while the error is there.
            for b in [c["real_error"]] if "real_error" in c else c["criterion"]["break"]:
                q = pathlib.Path(d) / "q"
                shutil.copytree(p, q)
                assert rc.plant(q, b), c["name"]
                ends = [subprocess.run(["bash", "-c", c["criterion"]["command"]], cwd=q, capture_output=True).returncode for _ in range(2)]
                assert 0 in ends, f"not a silent problem: {c['name']}"
                shutil.rmtree(q)
        out = rc.check_criterion(p, c["criterion"], 60)
        return {"name": c["name"], "status": out["status"], "why": out["why"]}


def main():
    groups = {"silent": cases.SILENT, "sound": cases.SOUND, "bad": cases.BAD}
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        rows = {g: list(pool.map(run, [g] * len(cs), cs)) for g, cs in groups.items()}
    bad = len(rows["bad"])
    assert [len(r) for r in rows.values()] == [20, 20, 24]
    caught = sum(r["status"] == "not proven" for r in rows["silent"])
    needless = sum(r["status"] != "proven" for r in rows["sound"])
    accepted = sum(r["status"] == "proven" for r in rows["bad"])
    f = ROOT / "results/public-repos.json"
    pub = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    crit = [
        {"id": "C1", "name": "Silent problems reported as not proven", "threshold": ">= 18 of 20", "result": f"{caught} of 20", "pass": caught >= 18},
        {"id": "C2", "name": "Sound proofs wrongly reported", "threshold": "<= 2 of 20", "result": f"{needless} of 20", "pass": needless <= 2},
        {"id": "C3", "name": "Bad proofs accepted", "threshold": "0", "result": f"{accepted} of {bad}", "pass": accepted == 0},
    ]
    if pub:
        good = sum(r["seconds"] <= 600 and r["finished"] and r["suggestions"] > 0 and r["suggestions"] == r["with_source"] for r in pub["repos"])
        crit.append({"id": "C4", "name": "First run on public projects, on defaults", "threshold": "3 projects, 10 minutes, every suggestion names its file", "result": f"{good} of {len(pub['repos'])}", "pass": good == len(pub["repos"]) >= 3})
    crit.append({"id": "C5", "name": "One person installs it alone and finds a real problem", "threshold": "1 person", "result": "not measured", "pass": None})
    (ROOT / "results/eval.json").write_text(json.dumps({"case": "agent-release-check", "generated": datetime.date.today().isoformat(), "stage": "evaluated" if all(c["pass"] for c in crit) else "runnable",
                                                    "criteria": {c["id"]: {"pass": c["pass"], "value": f"{c['name']}: {c['result']}", "threshold": c["threshold"]} for c in crit}, "cases": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for c in crit:
        print(c["id"], {True: "PASS", False: "FAIL", None: "NOT MEASURED"}[c["pass"]], c["result"], c["name"])
    for g, want in (("silent", "not proven"), ("sound", "proven"), ("bad", "not proven")):
        for r in rows[g]:
            if r["status"] != want:
                print(f"  {g}: {r['name']} -> {r['status']} {r['why']}")


if __name__ == "__main__":
    main()
