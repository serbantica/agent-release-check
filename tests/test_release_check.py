import json
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "demo")]
import agents  # noqa: E402
import release_check as rc  # noqa: E402


def cli(*args, cwd=None):
    return subprocess.run([sys.executable, str(ROOT / "release_check.py"), *map(str, args)], capture_output=True, text=True, cwd=cwd)


def put(root, files):
    for n, t in files.items():
        (root / n).parent.mkdir(parents=True, exist_ok=True)
        (root / n).write_text(t, encoding="utf-8")
    return root


def whats(root):
    return {g["what"] for g in rc.look(root)["gaps"]}


@pytest.fixture
def demo(tmp_path):
    return pathlib.Path(shutil.copytree(ROOT / "demo", tmp_path / "demo", ignore=shutil.ignore_patterns("__pycache__")))


# ---- the numbers of the story on the page ----

def test_story_numbers():
    s = agents.load()
    old, new = agents.run(s, "old"), agents.run(s, "new")
    assert (round(agents.on_time(old) * 100), round(agents.on_time(new) * 100)) == (88, 96)
    assert round((1 - agents.cost(new) / agents.cost(old)) * 100, 1) == 3.6
    assert (agents.complete_sets(old), agents.complete_sets(new)) == (1, 0.68)


def test_on_time_does_not_move_when_a_part_is_five_days_late():
    s = agents.load()
    before = agents.on_time(agents.run(s, "new"))
    s["events"] = [{"part": "P12", "delay": 5}]
    late = agents.run(s, "new")
    assert agents.on_time(late) >= before and agents.complete_sets(late) == 0


def test_demo_report(demo):
    r = rc.check(demo)
    assert {c["id"]: c["status"] for c in r["criteria"]} == {"on time": "not proven", "cost": "proven", "complete sets": "fails"}
    p = cli(demo)
    assert p.returncode == 1 and p.stdout.startswith("# What is not proven") and "ready" not in p.stdout


# ---- running a proof ----

def test_the_project_is_not_changed(demo):
    before = {p: p.read_bytes() for p in demo.rglob("*") if p.is_file()}
    rc.check(demo)
    assert {p: p.read_bytes() for p in demo.rglob("*") if p.is_file()} == before


def test_exit_0_only_when_everything_is_proven(tmp_path):
    put(tmp_path, {"d.json": '{"n": 1}', "p.py": "import json\nassert json.load(open('d.json'))['n'] == 1\n", "validation.toml": '''
[intent]
beneficiary = "a"
benefit = "b"
owner = "c"
[[criterion]]
id = "C1"
statement = "n is 1"
serves = "benefit"
command = "python3 p.py"
[[criterion.break]]
file = "d.json"
set = "n"
to = 2
'''})
    p = cli(tmp_path)
    assert p.returncode == 0, p.stdout
    (tmp_path / "d.json").write_text('{"n": 2}')
    assert cli(tmp_path).returncode == 1
    (tmp_path / "validation.toml").write_text("not toml [")
    assert cli(tmp_path).returncode == 2


def test_a_break_outside_the_project_is_refused(tmp_path):
    with pytest.raises(rc.BadConfig):
        rc.plant(tmp_path, {"file": "../x", "find": "a", "replace": "b"})


@pytest.mark.parametrize("b", [{"file": "none.json", "set": "a", "to": 1}, {"file": "d.json", "set": "a.b.c", "to": 1}, {"file": "d.json", "set": "n", "to": 1}, {"file": "d.json", "find": "zzz", "replace": "y"}])
def test_an_error_that_changes_nothing_is_not_a_proof(tmp_path, b):
    put(tmp_path, {"d.json": '{"n": 1}'})
    r = rc.check_criterion(tmp_path, {"id": "x", "command": "true", "break": [b]}, 10)
    assert r["status"] == "not proven" and r["breaks"][0]["result"] == "not planted"


def test_a_crash_is_not_a_noticed_error_when_a_message_is_expected(tmp_path):
    put(tmp_path, {"p.py": "print('ok')\n"})
    b = {"name": "typo", "file": "p.py", "find": "print", "replace": "prnt", "expect": "too late"}
    assert rc.check_criterion(tmp_path, {"id": "x", "command": "python3 p.py", "break": [b]}, 10)["breaks"][0]["result"] == "other failure"


def crit(command, **b):
    return {"id": "x", "command": command, "break": [{"name": "e", "file": "d.json", "set": "n", **b}]}


def test_a_crash_is_not_confirmed_until_a_message_is_expected(tmp_path):
    put(tmp_path, {"d.json": '{"n": 1}', "p.py": "import json\nprint(json.load(open('d.json'))['n'] + 1)\n"})
    r = rc.check_criterion(tmp_path, crit("python3 p.py", to="late"), 10)
    assert r["status"] == "not proven" and r["breaks"][0]["result"] == "not confirmed" and "TypeError" in r["why"][0]
    assert rc.check_criterion(tmp_path, crit("python3 p.py", to="late", expect="TypeError"), 10)["status"] == "proven"


@pytest.mark.parametrize("check", ["assert n == 1", "if n != 1: raise ValueError('late')", "if n != 1: raise SystemExit('KeyError is handled, and n is late')"])
def test_a_check_that_fails_on_purpose_is_no_crash(tmp_path, check):
    put(tmp_path, {"d.json": '{"n": 1}', "p.py": f"import json\nprint('KeyError: handled')\nn = json.load(open('d.json'))['n']\n{check}\n"})
    r = rc.check_criterion(tmp_path, crit("python3 p.py", to=2), 10)
    assert r["status"] == "proven" and r["breaks"][0]["said"]


def test_a_failure_in_only_some_runs_is_not_noticing(tmp_path):
    put(tmp_path, {"d.json": '{"n": 1}', "p.sh": "echo x >> ../count; test $(wc -l < ../count) != 4\n"})
    assert rc.check_criterion(tmp_path, crit("bash p.sh", to=2), 10)["breaks"][0]["result"] == "unstable"


def test_runs_can_be_set_and_never_below_two(tmp_path):
    put(tmp_path, {"validation.toml": "runs = 5\n"})
    assert rc.load_config(tmp_path)[3] == 5
    put(tmp_path, {"validation.toml": "runs = 1\n"})
    with pytest.raises(rc.BadConfig):
        rc.load_config(tmp_path)


def test_a_command_that_hangs_is_stopped(tmp_path):
    r = rc.check_criterion(tmp_path, {"id": "x", "command": "sleep 30 & sleep 30"}, 1)
    assert r["status"] == "not proven" and "did not finish" in r["why"][0]


def test_record_needs_a_real_run(tmp_path):
    put(tmp_path, {"prompt.md": "a", "r.json": "{}"})
    assert cli("record", "r.json", "--from", "prompt.md", "--", "true", cwd=tmp_path).returncode == 2
    assert not (tmp_path / "r.json.stamp.json").exists()
    assert cli("record", "r.json", "--from", "prompt.md", "--", "echo '{}' > r.json; false", cwd=tmp_path).returncode == 2
    assert cli("record", "r.json", "--from", "prompt.md", "--", "echo '{}' > r.json", cwd=tmp_path).returncode == 0
    assert rc.check_record(tmp_path, {"file": "r.json", "made_from": ["prompt.md"]}) == []


def test_line_endings_do_not_make_a_result_old(tmp_path):
    put(tmp_path, {"prompt.md": "a\nb\n", "r.json": "{}"})
    rc.record(tmp_path, "r.json", ["prompt.md"], "echo '{}' > r.json", 10)
    (tmp_path / "prompt.md").write_bytes(b"a\r\nb\r\n")
    assert rc.check_record(tmp_path, {"file": "r.json", "made_from": ["prompt.md"]}) == []


def test_the_python_of_a_runner_such_as_uvx_is_not_used_for_the_project(monkeypatch, tmp_path):
    own = tmp_path / "tool" / ("Scripts" if os.name == "nt" else "bin")
    monkeypatch.setattr(sys, "prefix", str(tmp_path / "tool"))
    monkeypatch.setenv("PATH", os.pathsep.join([str(own), str(tmp_path)]))
    monkeypatch.delenv("VIRTUAL_ENV", raising=False)
    assert rc.environment()["PATH"] == str(tmp_path)
    monkeypatch.setenv("VIRTUAL_ENV", str(tmp_path / "tool"))  # the person's own environment stays
    assert rc.environment()["PATH"].startswith(str(own))


# ---- the default check ----

def test_the_default_check_starts_nothing(tmp_path):
    put(tmp_path, {"package.json": '{"scripts": {"test": "touch started"}}', "a.py": "import openai\n"})
    assert cli(tmp_path).returncode == 1
    assert not (tmp_path / "started").exists() and not (tmp_path / "validation.toml").exists()


def test_default_findings(tmp_path):
    put(tmp_path, {
        "app.py": "from openai import OpenAI\n", "prompts.py": "P = 'x'\n",
        "tests/test_a.py": "def test_a():\n    print(1)\n", "tests/test_b.py": "import pytest\n@pytest.mark.skip\ndef test_b():\n    assert 1\n",
        "results/run.json": '{"score": 1}', "grade.py": "llm_judge = 1\n",
        ".github/workflows/ci.yml": "jobs:\n  a:\n    steps:\n      - run: pytest || true\n",
    })
    assert {"What the agent answers or does", "That every test can fail", "What the skipped tests would show", "That the recorded results belong to this version", "That the AI judge agrees with a person", "That a failing check stops the release"} <= whats(tmp_path)
    for s in rc.look(tmp_path)["suggestions"]:
        assert (tmp_path / s["where"].split(":")[0]).is_file()


def test_false_alarms_seen_on_public_projects(tmp_path):
    """Found by hand on the first run over six public projects."""
    put(tmp_path, {
        "app.py": "import openai\n", "e2e/live.spec.ts": "test('x', () => { expect(1) })\n",
        "tests/test_fail.py": "def test_a(self):\n    self.fail('x')\n", "tests/test_imports.py": "def test_x_imports():\n    import x\n", "tests/conftest.py": '"""share it across the test (suite)"""\n',
        "tests/test_java.py": "# Remove @Disabled annotations\ndef test_a():\n    assert 1\n",
        ".github/workflows/live.yml": "jobs:\n  a:\n    steps:\n      - run: |\n          trap 'kill $b || true' EXIT\n          npm run test:live\n",
    })
    assert whats(tmp_path) == {"What the user gains, and who answers for it"}
    put(tmp_path, {"tests/test_live_browser_pool.py": "def test_a():\n    assert 1\n"})
    assert rc.look(tmp_path)["seen"]["behaviour_tests"] == 1


@pytest.mark.parametrize("tail, warns", [
    ("tests:\n  - vars: {a: 1}\n", True), ("tests:\n- vars: {a: 1}\n# assert later\n", True),
    ("tests:\n  - vars: {a: 1}\n    assert: [{type: is-json}]\n", False), ("defaultTest:\n  assert: [{type: is-json}]\ntests:\n  - vars: {a: 1}\n", False),
    ("tests: file://t.csv\n", False), ("tests:\n  - file://t.yaml\n", False), ("tests:\n  - vars: {a: 1}\ndefaultTest: file://d.yaml\n", False),
])
def test_promptfoo_settings_are_an_evaluation_and_not_a_prompt(tmp_path, tail, warns):
    put(tmp_path, {"promptfooconfig.yaml": "prompts: ['x {{a}}']\nproviders: [echo]\n" + tail})
    r = rc.look(tmp_path)
    assert (r["seen"]["prompts"], r["seen"]["behaviour_tests"]) == (0, 1)
    assert ("That the evaluation can fail" in {g["what"] for g in r["gaps"]}) == warns


def test_init_writes_settings_that_can_be_read(tmp_path):
    put(tmp_path, {"package.json": '{"scripts": {"test": "x \\"y\\""}}', "README.md": 'It must never say "yes" \\ to a refund.\n'})
    assert cli("init", tmp_path).returncode == 0
    intent, criteria, *_ = rc.load_config(tmp_path)
    assert criteria[0]["command"] == "npm run test" and 'say "yes"' in criteria[0]["statement"]
    assert cli("init", tmp_path).returncode == 2
    assert "Who the project is for" in {g["what"] for g in rc.check(tmp_path)["gaps"]}


def test_the_skill_runs_the_same_program():
    skill = ROOT / "skills/check-agent-release"
    assert (skill / "scripts/release_check.py").read_bytes() == (ROOT / "release_check.py").read_bytes(), "copy release_check.py into the skill"
    head = (skill / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    assert "name: check-agent-release\n" in head and len(head) < 1024


def test_eval_set_is_complete_and_public_run_is_recorded():
    e = json.loads((ROOT / "results/eval.json").read_text())
    assert {k: len(v) for k, v in e["cases"].items()} == {"silent": 20, "sound": 20, "bad": 24}
    assert e["stage"] == "runnable" and e["criteria"]["C5"]["pass"] is None
