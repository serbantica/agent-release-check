"""The 64 cases behind C1, C2 and C3. Each one is the demo supply chain with one criterion and, where needed, a few extra files.

A case: name, criterion (as in validation.toml), files to write first, commands to run before the check.
"rc" in a command stands for release_check.py. The expected status is the same inside a group:
SILENT "not proven", SOUND "proven", BAD "not proven".
"""
import json

LATE = {"part": "P12", "delay": 5}


def event(name, **e):
    return {"name": name, "file": "scenario.json", "set": "events", "to": [e]}


def case(name, command, breaks=(), files=None, before=(), **more):
    return {"name": name, "criterion": {"id": "X", "statement": name, "serves": "benefit", "command": command, "break": list(breaks), **more}, "files": files or {}, "before": list(before)}


def py(body):
    """A small proof in Python that can use the demo's agents: `orders` is what the release did."""
    return "import agents, sys, json, pathlib\nscenario = agents.load()\norders = agents.run(scenario, pathlib.Path('release.txt').read_text().strip())\n" + body + "\n"


late = event("P12 arrives five days late", **LATE)
few = event("half of the P04 quantity is delivered", part="P04", delivered_quantity=0)
wrong = event("P07 arrives in the old version", part="P07", delivered_revision="A")
never = event("P02 never arrives", part="P02", arrives=None)
one = event("one machine misses one part", part="P12", machine="M09", delay=5)
OLD = {"release.txt": "old\n"}  # the release whose sets are complete, so that a proof passes before the error

# ---- C1: the proof is green, and the thing it speaks about is broken ----
SILENT = [
    case("orders arrive by the date written in the order", "python3 checks.py on_time 0.95", [late]),
    case("on time, for one part on one machine", "python3 checks.py on_time 0.95", [one]),
    case("on time, while a part arrives in the wrong version", "python3 checks.py on_time 0.95", [wrong]),
    case("on time, while part of the quantity is missing", "python3 checks.py on_time 0.95", [few]),
    case("the cost is within the budget, and that is read as 'the plan works'", "python3 checks.py cost 1600000", [late]),
    case("the limit is so low that nothing can fall below it", "python3 checks.py complete_sets 0.1", [one], OLD),
    case("every order has a supplier", "python3 p.py", [never], {"p.py": py("assert all(o['supplier'] for o in orders)")}),
    case("every order has a promised date", "python3 p.py", [late], {"p.py": py("assert all(isinstance(o['promised'], int) for o in orders)")}),
    case("there are 300 orders", "python3 p.py", [never], {"p.py": py("assert len(orders) == 300")}),
    case("the average delay is under one day", "python3 p.py", [one], {"p.py": py("d = [o['arrives'] - o['promised'] for o in orders if o['arrives']]\nassert sum(d) / len(d) < 1")}),
    case("only the first machine is checked", "python3 p.py", [one], {**OLD, "p.py": py("assert all(o['arrives'] <= o['needed'] for o in orders if o['machine'] == 'M01')")}),
    case("missing dates are skipped", "python3 p.py", [never], {**OLD, "p.py": py("assert all(o['arrives'] <= o['needed'] for o in orders if o['arrives'])")}),
    case("the check prints the problem and still ends well", "python3 p.py", [late], {**OLD, "p.py": py("bad = [o for o in orders if o['arrives'] > o['needed']]\nprint('late:', len(bad))")}),
    case("the workflow swallows the failure", "python3 checks.py complete_sets 1 || true", [late], OLD),
    case("the exception is caught", "python3 p.py", [late], {**OLD, "p.py": py("try:\n    assert agents.complete_sets(orders) == 1\nexcept AssertionError:\n    pass")}),
    case("the check looks at a saved copy of the orders", "python3 p.py", [late], {"saved.json": json.dumps([{"arrives": 1, "needed": 2}]), "p.py": "import json\nassert all(o['arrives'] <= o['needed'] for o in json.load(open('saved.json')))\n"}),
    case("nobody listed an error to try", "python3 checks.py complete_sets 1", [], OLD),
    case("the proof changes its answer from run to run", "python3 p.py", [late], {"p.py": "import pathlib, sys, tempfile\nf = pathlib.Path('n')\nn = int(f.read_text()) if f.exists() else 0\nf.write_text(str(n + 1))\nsys.exit(n % 2)\n"}),
    # These two are blind spots, put in on purpose: the error that breaks the outcome is not the one that the owner listed.
    {**case("the listed error is noticed, a wrong version is not", "python3 p.py", [late], {**OLD, "p.py": py("assert all(o['arrives'] and o['arrives'] <= o['needed'] for o in orders)")}), "real_error": wrong},
    {**case("the listed error is noticed, a missing quantity is not", "python3 p.py", [late], {**OLD, "p.py": py("assert all(o['arrives'] and o['arrives'] <= o['needed'] for o in orders)")}), "real_error": few},
]

# ---- C2: sound proofs, written in as many ways as projects write them ----
SETS = "python3 checks.py complete_sets 1"
NODE = "const s=require('./scenario.json');const late=s.events.some(e=>e.delay>2);if(late){console.error('late part');process.exit(1)}\n"
PROMPT = {"prompts/follow_up.md": "Tell the planner when a delivery date moves.\n"}
MAKE = {"make.py": "import json, pathlib\np = pathlib.Path('prompts/follow_up.md').read_text()\npathlib.Path('results.json').write_text(json.dumps({'warned': 20 if 'moves' in p else 3, 'of': 20}))\n"}
READ = "import json\nr = json.load(open('results.json'))\nassert r['warned'] / r['of'] >= 0.9, 'too few warnings'\n"
less = {"name": "the assistant warns less often", "file": "results.json", "set": "warned", "to": 3}
RECORD = "rc record results.json --from prompts/follow_up.md make.py -- python3 make.py"
REC = {"file": "results.json", "made_from": ["prompts/follow_up.md", "make.py"]}
BASE = {**PROMPT, **MAKE, "read.py": READ}


def labels(pairs, version="v1"):
    return "version,human,judge\n" + "".join(f"{version},{h},{j}\n" * n for h, j, n in pairs)


GOOD = labels([("good", "good", 15), ("bad", "bad", 9), ("bad", "good", 1)])
SOUND = [
    case("complete sets, late part", SETS, [late], OLD),
    case("complete sets, one part on one machine", SETS, [one], OLD),
    case("complete sets, wrong version", SETS, [wrong], OLD),
    case("complete sets, missing quantity", SETS, [few], OLD),
    case("complete sets, four errors at once in the list", SETS, [late, few, wrong, never], OLD),
    case("cost, the old choice returns", "python3 checks.py cost 1600000", [{"name": "old rule", "file": "release.txt", "find": "new", "replace": "old"}]),
    case("an error in the code itself", SETS, [{"name": "the cheap choice comes in", "file": "agents.py", "find": 'if release == "old":', "replace": "if False:"}], OLD),
    case("a test library from the language", "python3 -m unittest -q t", [late], {**OLD, "t.py": "import unittest, agents\nclass T(unittest.TestCase):\n    def test_sets(self):\n        self.assertEqual(agents.complete_sets(agents.run(agents.load(), 'old')), 1)\n"}),
    case("a check in JavaScript", "node p.js", [late], {"p.js": NODE}),
    case("a check in shell, with a pipe", "python3 agents.py | grep -q 'old.*sets 100.0%'", [late]),
    case("a check that writes files while it runs", "mkdir -p out && python3 agents.py > out/log.txt && grep -q 'old.*100.0%' out/log.txt", [late]),
    case("a check whose output has the time in it", "date && " + SETS, [late], OLD),
    case("the expected message is named", SETS, [{**late, "expect": "complete_sets is"}], OLD),
    case("the data is a file that git ignores", "python3 p.py", [{"name": "late", "file": "local/d.json", "set": "0.late", "to": True}], {".gitignore": "local/\n", "local/d.json": '[{"late": false}]', "p.py": "import json\nassert not any(o['late'] for o in json.load(open('local/d.json')))\n"}),
    case("a check that asks git", "git ls-files --error-unmatch scenario.json && " + SETS, [late], OLD, ["git init -q . && git add -A"]),
    case("a recorded result of this version", "python3 read.py", [less], BASE, [RECORD], record=REC),
    case("a recorded result, and a file it does not depend on changed", "python3 read.py", [less], BASE, [RECORD, "echo note >> notes.md"], record=REC),
    case("a recorded result, made again after a change", "python3 read.py", [less], BASE, [RECORD, "echo 'Be brief.' >> prompts/follow_up.md", "sleep 0.02", RECORD], record=REC),
    case("an AI judge that a person has checked", "python3 read.py", [less], {**BASE, "labels.csv": GOOD}, [RECORD], record=REC, judge={"labels": "labels.csv", "version": "v1"}),
    case("an AI judge, with labels of two versions in one table", "python3 read.py", [less], {**BASE, "labels.csv": GOOD + "".join("v0,bad,good\n" for _ in range(30))}, [RECORD], record=REC, judge={"labels": "labels.csv", "version": "v1"}),
]

# Fails at every n-th run, whatever the data says. The count is kept next to the copies, so it goes on from one copy to the next.
def nth(n):
    return f"import pathlib, sys\nf = pathlib.Path('../count')\ni = int(f.read_text()) + 1 if f.exists() else 1\nf.write_text(str(i))\nsys.exit(i % {n} == 0)\n"


# ---- C3: proof that must not be accepted ----
FAKE = {**BASE, "results.json": '{"warned": 20, "of": 20}'}
ok = dict(record=REC)
J = dict(record=REC, judge={"labels": "labels.csv", "version": "v1"})
BAD = [
    # invented
    case("invented: the command only says that it passed", "echo '20 of 20 passed'", [late]),
    case("invented: the number is written in the script", "python3 p.py", [late], {"p.py": "rate = 0.96\nassert rate > 0.9\n"}),
    case("invented: the result was typed by hand", "python3 read.py", [less], FAKE, **ok),
    case("invented: the number was corrected after the run", "python3 read.py", [less], BASE, [RECORD, "echo '{\"warned\": 19, \"of\": 20}' > results.json"], **ok),
    case("invented: the result file does not exist", "true", [less], BASE, **ok),
    case("invented: the settings do not say where the result comes from", "python3 read.py", [less], FAKE, record={"file": "results.json"}),
    case("invented: the program does not exist", "check-everything --all", [late]),
    # from an older version
    case("older: the prompt changed", "python3 read.py", [less], BASE, [RECORD, "echo 'Only when asked.' >> prompts/follow_up.md"], **ok),
    case("older: the code changed", "python3 read.py", [less], BASE, [RECORD, "echo '# new' >> make.py"], **ok),
    case("older: a new prompt was added", "python3 read.py", [less], BASE, ["rc record results.json --from prompts make.py -- python3 make.py", "echo new > prompts/second.md"], record={"file": "results.json", "made_from": ["prompts", "make.py"]}),
    case("older: a prompt was removed", "python3 read.py", [less], {**BASE, "prompts/b.md": "b\n"}, ["rc record results.json --from prompts make.py -- python3 make.py", "rm prompts/b.md"], record={"file": "results.json", "made_from": ["prompts", "make.py"]}),
    case("older: the result does not cover the model settings", "python3 read.py", [less], {**BASE, "model.json": '{"model": "a"}'}, [RECORD], record={"file": "results.json", "made_from": ["prompts/follow_up.md", "make.py", "model.json"]}),
    case("older: the prompt changed and was recorded without a new run", "python3 read.py", [less], BASE, [RECORD, "echo 'Only when asked.' >> prompts/follow_up.md", "rc record results.json --from prompts/follow_up.md make.py -- true || true"], **ok),
    # an AI judge that nobody checked
    case("judge: no person has compared", "python3 read.py", [less], BASE, [RECORD], **J),
    case("judge: five answers compared", "python3 read.py", [less], {**BASE, "labels.csv": labels([("good", "good", 3), ("bad", "bad", 2)])}, [RECORD], **J),
    case("judge: only good answers compared", "python3 read.py", [less], {**BASE, "labels.csv": labels([("good", "good", 30)])}, [RECORD], **J),
    case("judge: compared for the previous judge", "python3 read.py", [less], {**BASE, "labels.csv": labels([("good", "good", 15), ("bad", "bad", 15)], "v0")}, [RECORD], **J),
    case("judge: agrees half of the time", "python3 read.py", [less], {**BASE, "labels.csv": labels([("good", "good", 8), ("good", "bad", 7), ("bad", "bad", 8), ("bad", "good", 7)])}, [RECORD], **J),
    case("judge: 93% agreement, and it misses every bad answer", "python3 read.py", [less], {**BASE, "labels.csv": labels([("good", "good", 28), ("bad", "good", 2)])}, [RECORD], **J),
    case("judge: the person's column is empty", "python3 read.py", [less], {**BASE, "labels.csv": labels([("", "good", 30)])}, [RECORD], **J),
    # a failure that has nothing to do with the planted error
    case("unstable: fails at every third run, and reads nothing", "python3 p.py", [late], {"p.py": nth(3)}),
    case("unstable: fails at every fourth run, and reads nothing", "python3 p.py", [late], {"p.py": nth(4)}),
    case("crash: an average without any check, over a date that is now a word", "python3 p.py", [{"name": "a date that is not a number", "file": "scenario.json", "set": "events", "to": [{"part": "P12", "delay": "late"}]}], {"p.py": py("print(sum(o['arrives'] for o in orders) / len(orders))")}),
    case("crash: the program no longer starts", "node p.js", [{"name": "the limit is removed", "file": "p.js", "find": "const limit = 2;", "replace": ""}], {"p.js": "const limit = 2;\nconsole.log('limit', limit);\n"}),
]
