#!/usr/bin/env python3
"""Lists what the passing tests of an agentic project do not prove. Standard library only, Python 3.11 or later.

  release_check.py [folder]                 the check. Without validation.toml it runs on the defaults: it only reads, and starts nothing
  release_check.py init [folder]            writes a first validation.toml from what the default check found
  release_check.py record <result> --from <files...> -- <command>
                                            runs the command that makes a result, and ties the result to the files it was made from

With validation.toml, each criterion has a command that is its proof. The check runs it, then plants the errors that you listed,
one at a time, in a copy of the project. A proof that stays green while the error is there proves nothing. Everything runs several
times, because a proof that fails at random can look as if it noticed an error.

Exit code: 0 everything is proven, 1 something is not proven or fails, 2 the project or the settings cannot be read.
"""
import argparse
import csv
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import tomllib

__version__ = "0.1.0"
CONFIG = "validation.toml"
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "vendor", "dist", "build", "__pycache__", ".next", "target", "site-packages", "third_party"}
LINKED = {"node_modules", ".venv", "venv"}
MAX_BYTES, MAX_FILES = 400_000, 20_000
RUNS = 3  # of the command as it is, and again with each planted error
JUDGE_DEFAULTS = {"min_sample": 20, "min_agreement": 0.8}  # a choice, not a standard; set your own in validation.toml


# ---------- reading the project ----------

def files(root):
    """Relative paths of the project's own files. Git's view when there is one, so ignored files stay out."""
    root = pathlib.Path(root)
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "."], capture_output=True, timeout=60)
        names = [n for n in out.stdout.decode("utf-8", "replace").split("\0") if n] if out.returncode == 0 else []
    except (OSError, subprocess.TimeoutExpired):
        names = []
    if not names:
        names = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    keep = sorted(n for n in set(names) if not SKIP_DIRS & set(pathlib.PurePosixPath(n).parts) and (root / n).is_file() and not (root / n).is_symlink())
    return keep


def read(path):
    try:
        with path.open("rb") as f:
            data = f.read(MAX_BYTES)
    except OSError:
        return ""
    return "" if b"\0" in data[:4096] else data.decode("utf-8", "replace")


# ---------- the default check: reads, starts nothing ----------

CODE = re.compile(r"\.(py|js|mjs|cjs|ts|tsx|jsx|go|rs|java|kt|rb|cs|php|ipynb)$")
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+$|[._-](test|spec)s?\.[a-z]+$|_test\.[a-z]+$", re.I)
EVAL_FILE = re.compile(r"(^|/)(evals?|evaluations?|benchmarks?)(/|[._-])|[._-]evals?\.[a-z]+$|promptfoo", re.I)
MODEL_USE = re.compile(r"\b(import|from|require\(|using)\W+['\"]?@?(anthropic|openai|google\.generativeai|google-genai|mistralai|cohere|ollama|litellm|langchain\w*|langgraph|crewai|autogen\w*|llama_index|pydantic_ai|semantic_kernel|ai-sdk|smolagents|dspy)\b"
                       r"|\b(claude-(opus|sonnet|haiku|fable|\d)[\w.-]*|gpt-[345][\w.-]*|gemini-[\d][\w.-]*|mistral-(large|small|medium)[\w.-]*|llama-?[234][\w.-]*)", re.I)
PROMPT_FILE = re.compile(r"(^|/)(?![^/]*promptfoo)[^/]*(prompt|instructions)[^/]*\.(md|txt|ya?ml|json|j2|jinja2?|py|ts|js)$|(^|/)SKILL\.md$", re.I)
EVAL_LIB = re.compile(r"\b(deepeval|ragas|inspect_ai|promptfoo|langsmith|braintrust|trulens|openevals|agentevals)\b", re.I)
ASSERTS = re.compile(r"def test_\w*import|\bassert|\bexpect\s*\(|\.should\b|\bt\.(Error|Fatal|Fail)|\brequire\.\w+\(|\.fail\(|\braises\b|\bverify\(|pytest\.fail|\bpanic!|XCTAssert", re.I)
SKIPPED = re.compile(r"^\s*@(pytest\.mark\.skip\b|unittest\.skip\b|Disabled\b|Ignore\b)|^\s*(it|test|describe)\.skip\s*\(|^\s*xit\s*\(|^\s*t\.Skip\(", re.M)
SWALLOWED = re.compile(r"^(?!\s*#).*\b(test|tests|pytest|jest|vitest|eval|evals|tox|nox)\b[^|#;]*(\|\|\s*(true|:|exit 0)(?=\W|$)|--passWithNoTests\b)", re.I | re.M)
CONTINUES = re.compile(r"continue-on-error:\s*true")
TESTY = re.compile(r"\b(test|tests|pytest|jest|vitest|eval|evals|check|coverage|tox|nox)\b", re.I)
JUDGE = re.compile(r"\b(llm[_ -]?(as[_ -]?a[_ -]?)?judge|judge[_ -]?(model|prompt|llm)|model[_ -]?graded|grader[_ -]?(model|prompt)|GEval|llm-rubric)\b", re.I)
HUMAN = re.compile(r"\b(human|owner|expert|manual)[_ -]?(labels?|labell?ed|ratings?|agreement|annotations?|review(ed)?)\b|\bkappa\b|inter-?(rater|annotator)", re.I)
RESULT_FILE = re.compile(r"(^|/)([^/]*[_-])?(results?|runs|reports?)/([^/]+/)?[^/]+\.(json|jsonl|csv)$|(^|/)[^/]*(eval|benchmark)[-_]?(results?|report)[^/]*\.(json|jsonl|csv)$", re.I)
VERSIONED = re.compile(r"\"?(commit|sha|sha256|fingerprint|git_?rev|revision|made_from|prompt_hash)\"?\s*[:=,]", re.I)
PROMPTFOO = re.compile(r"(^|/)[^/]*promptfooconfig[^/]*\.ya?ml$", re.I)
# Errors of the program itself. ValueError, RuntimeError and a plain Error are left out: a check may raise them on purpose.
CRASH = re.compile(r"^(?:E\s+)?(?:Uncaught )?(?:[\w.]+\.)?(?:(?:Syntax|Indentation|Name|Type|Attribute|Key|Index|Import|ModuleNotFound|UnboundLocal|ZeroDivision|FileNotFound|JSONDecode|UnicodeDecode|Recursion|Reference|Range)Error"
                   r"|NullPointerException|ClassCastException|IndexOutOfBoundsException)(?=\s*(?::|\[|$)).*$|^panic: runtime error.*$|^.*Segmentation fault.*$", re.M)
CRITERIA = re.compile(r"\b(acceptance criteria|success criteria|must (not|never|always)|at (least|most) \d|no more than \d)", re.I)


def some(items, one, many):
    return f"{len(items)} {one if len(items) == 1 else many}"


def line_of(text, match):
    return text.count("\n", 0, match.start()) + 1


def first(pattern, texts, names=None):
    for n in names if names is not None else texts:
        m = pattern.search(texts[n])
        if m:
            return f"{n}:{line_of(texts[n], m)}"
    return None


def look(root):
    """What can be seen without starting anything. Every finding and suggestion names the file it comes from."""
    root = pathlib.Path(root)
    names = files(root)
    texts = {n: read(root / n) for n in names[:MAX_FILES]}
    code = [n for n in texts if CODE.search(n)]
    evals = [n for n in texts if EVAL_FILE.search(n) and (CODE.search(n) or n.endswith((".yaml", ".yml", ".json", ".toml")))]
    tests = [n for n in code if TEST_FILE.search(n) and n not in evals]
    evals += [n for n in tests if EVAL_LIB.search(texts[n]) or re.search(r"(^|[/_.-])live(\.(spec|test))?\.[a-z]+$", n, re.I)]
    tests = [n for n in tests if n not in evals]
    prompts = [n for n in texts if PROMPT_FILE.search(n) and not TEST_FILE.search(n) and not re.search(r"(^|/)(\.[^/]+|docs?|examples?)/", n)]
    model = [n for n in code if n not in tests and n not in evals and MODEL_USE.search(texts[n])]
    ci = [n for n in texts if re.search(r"^\.github/workflows/.+\.ya?ml$|^\.gitlab-ci\.yml$|(^|/)(Makefile|package\.json|tox\.ini|noxfile\.py)$", n)]
    gaps, suggest = [], []

    def gap(what, why, where=None):
        gaps.append({"what": what, "why": why, "where": where})

    if model or prompts:
        where = first(MODEL_USE, texts, model) or prompts[0]
        if not evals:
            gap("What the agent answers or does", f"{some(tests, 'test file checks', 'test files check')} the code. None was recognised as a test of what the agent does with a real model." if tests else "No tests were found.", where)
        else:
            started = [n for n in ci if re.search(r"\beval|benchmark|\b(test|pytest)\S*[^\n]*\blive\b", texts[n], re.I)]
            if not started:
                gap("That the behaviour tests run on every change", f"{some(evals, 'evaluation file was', 'evaluation files were')} found, but no workflow or script that starts them.", evals[0])
        for p in prompts[:3]:
            suggest.append({"setting": "made_from", "value": p, "why": "a result made with an older version of this prompt no longer proves anything", "where": p})
        if model:
            suggest.append({"setting": "made_from", "value": model[0], "why": "this file names or calls the model; a new model needs new proof", "where": where})
    else:
        gap("That this is an agentic project", "No call to a language model and no prompt file was recognised, so only the general checks below apply.", None)

    for n in ci:
        m = SWALLOWED.search(texts[n])
        if m:
            gap("That a failing check stops the release", "the command goes on after its own failure, so the step stays green.", f"{n}:{line_of(texts[n], m) + m.group(0).count(chr(10))}")
        for step in re.split(r"(?m)^(?=\s*- )", texts[n]) if n.startswith(".github") else ():
            if CONTINUES.search(step) and TESTY.search(re.sub(r"(?m)#.*$", "", step)):
                gap("That a failing check stops the release", "`continue-on-error: true` on a test step: the workflow goes on when it fails.", f"{n}:{line_of(texts[n], CONTINUES.search(texts[n]))}")
                break
    empty = [n for n in tests if "conftest" not in n and texts[n].strip() and not ASSERTS.search(texts[n]) and re.search(r"def test_|\b(it|test)\s*\(|func Test", texts[n])]
    if empty:
        gap("That every test can fail", f"{some(empty, 'test file was', 'test files were')} found with no visible check inside.", empty[0])
    unchecked = [n for n in evals if PROMPTFOO.search(n) and no_assertion(texts[n])]
    if unchecked:
        gap("That the evaluation can fail", "its tests have no assertion, and promptfoo passes a test that has none.", unchecked[0])
    skipped = [n for n in tests + evals if SKIPPED.search(texts[n])]
    if skipped:
        gap("What the skipped tests would show", f"{some(skipped, 'test file skips', 'test files skip')} some tests.", first(SKIPPED, texts, skipped))
    results = [n for n in texts if RESULT_FILE.search(n) and texts[n]]
    loose = [n for n in results if not VERSIONED.search(texts[n]) and not (root / f"{n}.stamp.json").exists()]
    if loose:
        gap("That the recorded results belong to this version", f"{len(loose)} of {len(results)} recorded results do not say which version they were made from.", loose[0])
        suggest.append({"setting": "record", "value": loose[0], "why": "make it with `release_check.py record`, so that the check sees when it is out of date", "where": loose[0]})
    judges = [n for n in code + evals if JUDGE.search(texts[n])]
    if judges and not any(HUMAN.search(t) for t in texts.values()):
        gap("That the AI judge agrees with a person", "An AI judge was found, but no comparison with human labels.", first(JUDGE, texts, judges))
        suggest.append({"setting": "judge", "value": "a table with the columns human and judge", "why": "an AI judge is only as good as its agreement with a person", "where": first(JUDGE, texts, judges)})

    for n, cmd, i in commands(texts):
        suggest.append({"setting": "command", "value": cmd, "why": "already used by this project; it can become the proof of a criterion", "where": f"{n}:{i}"})
    for n in [x for x in texts if re.search(r"(^|/)(README|SPEC|REQUIREMENTS|CONTRIBUTING)[^/]*\.md$|^docs/[^/]+\.md$", x, re.I)]:
        if re.search(r"changelog|(^|[/_-])log\b", n, re.I):
            continue
        prose = re.sub(r"<!--.*?-->|^(```.*?^```|\|.*?|#.*?)$", lambda x: "\n" * x.group(0).count("\n"), texts[n], flags=re.M | re.S)
        m = CRITERIA.search(prose)
        if m:
            i = line_of(prose, m)
            suggest.append({"setting": "criterion", "value": " ".join(texts[n].split("\n")[i - 1].split())[:160], "why": "reads like a requirement; name the command that proves it", "where": f"{n}:{i}"})
        if sum(s["setting"] == "criterion" for s in suggest) == 3:
            break
    gap("What the user gains, and who answers for it", f"There is no {CONFIG}, so no criterion is tied to a benefit and nobody is named.", None)
    return {"mode": "defaults", "seen": {"files": len(names), "read": len(texts), "tests": len(tests), "behaviour_tests": len(evals), "prompts": len(prompts), "model_files": len(model)}, "criteria": [], "gaps": gaps, "suggestions": suggest}


def no_assertion(config):
    """True when a promptfoo configuration lists its tests in the file itself and none of them, nor the default, checks anything."""
    t = re.sub(r"(?m)(^|\s)#.*$", "", config)
    tests = re.search(r"^tests\s*:\s*$(.*?)(?=^[A-Za-z]|\Z)", t, re.M | re.S)
    if not tests or not re.search(r"^\s*-\s*\w+\s*:", tests.group(1), re.M):
        return False
    return not re.search(r"\bassert|__expected|\$ref|^\s*<<|^(redteam|scenarios|extends)\s*:|^defaultTest\s*:\s*\S", t, re.M) and not re.search(r"^\s*-\s*['\"]?(\w+://|[\w./*-]+\.\w+\s*$)", tests.group(1), re.M)


def commands(texts):
    """Test and evaluation commands that the project already has: (file, command, line)."""
    out = []
    for n, t in texts.items():
        if n.endswith("package.json") and n.count("/") < 2:
            try:
                scripts = json.loads(t).get("scripts", {})
            except (ValueError, AttributeError):
                continue
            at = f"cd {os.path.dirname(n)} && " if "/" in n else ""
            for k in scripts if isinstance(scripts, dict) else ():
                if re.fullmatch(r"tests?|evals?|test:(unit|evals?)|evals?:.*", k) and "no test specified" not in str(scripts[k]):
                    m = re.search(rf'"{re.escape(k)}"\s*:', t)
                    out.append((n, f"{at}npm run {k}", line_of(t, m) if m else 1))
        elif n == "Makefile":
            out += [(n, f"make {m.group(1)}", line_of(t, m)) for m in re.finditer(r"^(tests?|evals?)\s*:", t, re.M)]
        elif n in ("pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini"):
            m = re.search(r"^\[(tool[:.])?pytest", t, re.M)
            if m:
                out.append((n, ("python" if os.name == "nt" else "python3") + " -m pytest -q", line_of(t, m)))
    return out[:6]


# ---------- the check with validation.toml ----------

class BadConfig(Exception):
    pass


def load_config(root):
    try:
        c = tomllib.loads((root / CONFIG).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise BadConfig(f"{CONFIG}: {e}") from e
    intent, criteria = c.get("intent", {}), c.get("criterion", [])
    if not isinstance(intent, dict) or not isinstance(criteria, list) or not all(isinstance(x, dict) for x in criteria):
        raise BadConfig(f"{CONFIG}: it needs one [intent] and one [[criterion]] for each criterion")
    ids = [x.get("id") for x in criteria]
    if None in ids or len(set(ids)) != len(ids):
        raise BadConfig(f"{CONFIG}: every criterion needs its own id")
    runs = c.get("runs", RUNS)
    if type(runs) is not int or runs < 2:
        raise BadConfig(f"{CONFIG}: runs has to be a whole number, 2 or more")
    return intent, criteria, int(c.get("timeout_seconds", 600)), runs


def bash():
    """On Windows, the bash that comes with Git. The one in System32 starts a Linux machine, where the project's tools are missing."""
    if os.name != "nt":
        return "bash"
    git = shutil.which("git")
    near = [p / "bin" / "bash.exe" for p in pathlib.Path(git).resolve().parents] if git else []
    on_path = shutil.which("bash")
    found = next((p for p in near if p.is_file()), None) or (on_path if on_path and "system32" not in on_path.lower() and "windowsapps" not in on_path.lower() else None)
    if not found:
        raise BadConfig("the commands in validation.toml run with bash. On Windows, install Git for Windows, which brings it")
    return str(found)


def environment():
    """The caller's environment. A runner such as uvx puts its own Python first on the PATH, and the project's commands would then miss the project's packages."""
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    active = env.get("VIRTUAL_ENV")
    if sys.prefix != sys.base_prefix and not (active and pathlib.Path(active).resolve() == pathlib.Path(sys.prefix).resolve()):
        own = pathlib.Path(sys.prefix, "Scripts" if os.name == "nt" else "bin").resolve()
        env["PATH"] = os.pathsep.join(d for d in env.get("PATH", "").split(os.pathsep) if not d or pathlib.Path(d).resolve() != own)
    return env


def start(command, cwd, timeout):
    """(exit code, output). None as the exit code when it had to be stopped."""
    p = subprocess.Popen([bash(), "-c", command], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                         env=environment())
    try:
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        return None, ""


def link(at, target):
    try:
        at.symlink_to(target, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        import _winapi  # Windows asks for special rights for a symbolic link, and for none for a junction
        _winapi.CreateJunction(str(target), str(at))


def copy(root, to):
    """The whole folder, so that a proof runs there as it does here. Git's own folder stays out; installed tools are linked."""
    linked = []

    def leave_out(folder, names):
        out = [n for n in names if n in LINKED and (pathlib.Path(folder) / n).is_dir()]
        linked.extend(pathlib.Path(folder) / n for n in out)
        return out + [n for n in names if n in (".git", "__pycache__")]

    shutil.copytree(root, to, symlinks=True, ignore=leave_out)
    for d in linked:
        link(to / d.relative_to(root), d.resolve())


def inside(root, name):
    p = (root / str(name)).resolve()
    if not p.is_relative_to(root.resolve()):
        raise BadConfig(f"{name} is outside the project")
    return p


def plant(at, b):
    """Changes one file, as described by a [[criterion.break]]. Returns False when nothing changed."""
    f = inside(at, b.get("file", ""))
    if not f.is_file():
        return False
    old = f.read_text(encoding="utf-8")
    if "set" in b:
        doc = json.loads(old)
        *path, last = [int(k) if k.isdigit() else k for k in str(b["set"]).split(".")]
        node = doc
        for k in path:
            node = node[k]
        node[last] = b.get("to")
        new, changed = json.dumps(doc, indent=1), json.loads(old) != doc
    else:
        new = old.replace(str(b.get("find", "")), str(b.get("replace", ""))) if b.get("find") else old
        changed = new != old
    f.write_text(new, encoding="utf-8")
    return changed


def sha(path):
    """Line endings do not count: git may change them between Windows and the other systems."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def digest(root, patterns):
    names = files(root)
    out = {}
    for p in patterns:
        hit = [n for n in names if n == p or fnmatch.fnmatch(n, p) or n.startswith(p.rstrip("/") + "/")]
        if not hit:
            raise BadConfig(f"made_from: nothing matches {p}")
        out |= {n: sha(root / n) for n in hit}
    return dict(sorted(out.items()))


def record(root, result, patterns, command, timeout):
    """Runs the command that makes a result and writes <result>.stamp.json next to it."""
    f = inside(root, result)
    before, old = digest(root, patterns), f.stat().st_mtime_ns if f.is_file() else None
    code, out = start(command, root, timeout)
    if code != 0:
        raise BadConfig(f"the command failed, so nothing was recorded\n{out[-600:]}")
    if not f.is_file() or f.stat().st_mtime_ns == old:
        raise BadConfig(f"the command did not write {result}, so nothing was recorded")
    if digest(root, patterns) != before:
        raise BadConfig("the files it is made from changed while the command ran")
    data = {"result_sha256": sha(f), "command": command, "made_from": before}
    f.with_name(f.name + ".stamp.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def check_record(root, r):
    """Reasons not to accept a recorded result: no stamp, changed by hand, or made from another version."""
    f = inside(root, r.get("file", ""))
    st = f.with_name(f.name + ".stamp.json")
    if not f.is_file():
        return [f"the recorded result {r.get('file')} does not exist"]
    if not r.get("made_from"):
        return ["the settings do not say what the recorded result was made from"]
    if not st.is_file():
        return ["the recorded result has no stamp, so nobody can tell which version it belongs to"]
    s = json.loads(st.read_text(encoding="utf-8"))
    if s.get("result_sha256") != sha(f):
        return ["the recorded result was changed after it was recorded"]
    now, then = digest(root, r["made_from"]), s.get("made_from", {})
    other = sorted(n for n in set(now) | set(then) if now.get(n) != then.get(n))
    return [f"it belongs to an older version: {', '.join(other[:3])} changed since"] if other else []


def check_judge(root, j):
    """Reasons not to trust an AI judge: no table, too few rows, only one kind of label, another version, or too little agreement."""
    want = {**JUDGE_DEFAULTS, **j}
    f = inside(root, j.get("labels", ""))
    if not f.is_file():
        return ["nobody has compared the AI judge with a person"]
    with f.open(encoding="utf-8", newline="") as h:
        rows = [{k: (v or "").strip().lower() for k, v in r.items() if isinstance(k, str) and not isinstance(v, list)} for r in csv.DictReader(h)]
    if j.get("version"):
        rows = [r for r in rows if r.get("version") == str(j["version"]).lower()]
    rows = [r for r in rows if r.get("human") and r.get("judge")]
    if len(rows) < want["min_sample"]:
        return [f"the AI judge was compared with a person on {len(rows)} answers" + (" of this version" if j.get("version") else "") + f", and {want['min_sample']} are needed"]
    if len({r["human"] for r in rows}) < 2:
        return ["the person gave the same label to every answer, so the comparison cannot show a wrong judge"]
    worst = min((sum(r["judge"] == r["human"] for r in rows if r["human"] == h) / sum(r["human"] == h for r in rows), h) for h in {r["human"] for r in rows})
    if worst[0] < want["min_agreement"]:
        return [f"on answers that the person labelled \"{worst[1]}\", the AI judge agrees in {worst[0]:.0%} of cases, and {want['min_agreement']:.0%} are needed"]
    return []


def last_line(out):
    lines = [x.strip() for x in re.sub(r"\x1b\[[\d;]*m", "", out).split("\n") if x.strip()]
    return lines[-1][:160] if lines else ""


def crash(out, clean):
    """The line that says the program itself broke, or None. A failed assertion, or a line that is also there without the error, is no crash."""
    if "AssertionError" in out:
        return None
    return next((m.group(0).strip()[:160] for m in CRASH.finditer(re.sub(r"\x1b\[[\d;]*m", "", out)) if m.group(0) not in clean), None)


def try_error(c, b, at, timeout, runs, clean):
    """Runs the proof where the error is planted: (result, reason not to accept it, what the command said)."""
    name = b["name"]
    for i in range(runs):
        code, out = start(c["command"], at, timeout)
        if code == 0:
            return ("not noticed", f"it stays green with this error: {name}", None) if i == 0 else ("unstable", f"with the error \"{name}\" it failed in one run and passed in another, so it may fail at random", None)
        if code is None or code in (126, 127) or (b.get("expect") and b["expect"].lower() not in out.lower()):
            return "other failure", f"with the error \"{name}\" the command fails for another reason", last_line(out)
        broke = None if b.get("expect") else crash(out, clean)
        if broke or (code >= 128 and not b.get("expect")):
            return "not confirmed", f"with the error \"{name}\" the command crashed ({broke or f'exit code {code}'}), which does not show that it checks for it. If that is how it should notice it, add `expect`", broke
    return "noticed", None, last_line(out)


def check_criterion(root, c, timeout, runs=RUNS):
    """One criterion: proven, not proven (with the reasons) or fails."""
    row = {"id": c["id"], "statement": c.get("statement", ""), "serves": c.get("serves", ""), "breaks": [], "why": []}

    def end(status, *why):
        return {**row, "status": status, "why": [*row["why"], *why]}

    if not c.get("command"):
        return end("not proven", "it has no command, so there is no proof to run")
    if c.get("record"):
        row["why"] += check_record(root, c["record"])
    if c.get("judge"):
        row["why"] += check_judge(root, c["judge"])
    with tempfile.TemporaryDirectory() as d:
        clean = pathlib.Path(d) / "clean"
        copy(root, clean)
        codes = []
        for _ in range(runs):  # a proof that changes its answer cannot be read
            code, out = start(c["command"], clean, timeout)
            codes.append(code)
            if code is None or (code == 0) != (codes[0] == 0):
                break
        if None in codes:
            return end("not proven", f"the command did not finish in {timeout} seconds")
        if set(codes) & {126, 127}:
            return end("not proven", "the command could not be started: " + (out.strip().split("\n")[-1][:160] or "not found"))
        if (codes[0] == 0) != (codes[-1] == 0):
            return end("not proven", "the same command passed in one run and failed in another")
        if codes[0] != 0:
            return end("fails", "its own command fails: " + out.strip().split("\n")[-1][:200])
        if not c.get("break"):
            return end("not proven", "it passes, but no error was planted to see whether it can fail")
        for i, b in enumerate(c["break"]):
            name = b.get("name", f"error {i + 1}")
            at = pathlib.Path(d) / f"b{i}"
            copy(root, at)
            try:
                changed = plant(at, b)
            except (KeyError, IndexError, ValueError, TypeError, AttributeError):
                changed = False
            if not changed:
                result, why, said = "not planted", f"the error \"{name}\" could not be planted, so it was not tried", None
            else:
                result, why, said = try_error(c, {**b, "name": name}, at, timeout, runs, out)
            row["breaks"].append({"name": name, "result": result, "said": said})
            if why:
                row["why"].append(why)
            shutil.rmtree(at, ignore_errors=True)
    return end("not proven" if row["why"] else "proven")


def check(root):
    root = pathlib.Path(root)
    intent, criteria, timeout, runs = load_config(root)
    report = look(root)
    rows = [check_criterion(root, c, timeout, runs) for c in criteria]
    gaps = [g for g in report["gaps"] if g["what"] not in ("What the user gains, and who answers for it", "That this is an agentic project")]
    for key, what in (("beneficiary", "Who the project is for"), ("benefit", "What they gain"), ("owner", "Who may change the intent")):
        if not str(intent.get(key, "")).strip() or "TODO" in str(intent[key]):
            gaps.insert(0, {"what": what, "why": f"[intent] has no {key}", "where": CONFIG})
    if not any(r["serves"] == "benefit" and r["status"] == "proven" for r in rows):
        gaps.insert(0, {"what": "The benefit itself", "why": "no proven criterion says that it serves the benefit" if rows else "there are no criteria yet", "where": CONFIG})
    for r in rows:
        if not r["serves"]:
            gaps.append({"what": f"Why {r['id']} is there", "why": "it does not say whether it serves the benefit or guards against a risk", "where": CONFIG})
    return {**report, "mode": CONFIG, "intent": intent, "criteria": rows, "gaps": gaps}


# ---------- output ----------

def text(r):
    out = ["# What is not proven", ""]
    if r.get("intent", {}).get("benefit"):
        out += [f"The benefit to prove: {r['intent']['benefit']}", ""]
    groups = [("not proven", [c for c in r["criteria"] if c["status"] == "not proven"]), ("fails", [c for c in r["criteria"] if c["status"] == "fails"])]
    for name, cs in groups:
        for c in cs:
            out.append(f"- **{c['id']}: {c['statement']}** ({name})")
            out += [f"  - {w}" for w in c["why"]]
    for g in r["gaps"]:
        out.append(f"- **{g['what']}**: {g['why']}" + (f" ({g['where']})" if g["where"] else ""))
    if len(out) == 2 or (not r["gaps"] and not any(cs for _, cs in groups)):
        out.append("Nothing was found by this check. It looks only at the criteria and errors that you listed.")
    ok = [c for c in r["criteria"] if c["status"] == "proven"]
    if ok:
        out += ["", "# What is proven", ""]
        for c in ok:
            out.append(f"- **{c['id']}: {c['statement']}**: passes, and noticed {len(c['breaks'])} of {len(c['breaks'])} planted errors")
            out += [f"  - {b['name']}: " + (f"the command said \"{b['said']}\"" if b["said"] else "the command failed without a message") for b in c["breaks"]]
    if r["suggestions"]:
        out += ["", "# Settings worth adding", ""] + [f"- `{s['setting']}`: {s['value']}" + ("" if s["where"] == s["value"] else f" ({s['where']})") + f". Why: {s['why']}." for s in r["suggestions"]]
    s = r["seen"]
    out += ["", f"Read {s['read']} of {s['files']} files: test files {s['tests']}, evaluation files {s['behaviour_tests']}, prompt files {s['prompts']}, files that use a model {s['model_files']}. "
            + ("Nothing was started. The kinds of files are guessed from their names and contents." if r["mode"] == "defaults" else "The commands ran in a copy of the project.")]
    return "\n".join(out) + "\n"


def draft(r):
    q = json.dumps
    cmd = next((s for s in r["suggestions"] if s["setting"] == "command"), None)
    crit = next((s for s in r["suggestions"] if s["setting"] == "criterion"), None)
    return "\n".join([
        "# Written by release_check.py init. Replace every TODO.", "", "[intent]", 'beneficiary = "TODO: who the project is for"', 'benefit = "TODO: what gets better for them"', 'owner = "TODO: who may change the two lines above"', "",
        "[[criterion]]", 'id = "C1"', *([f"# from {crit['where']}"] if crit else []), f"statement = {q(crit['value'], ensure_ascii=False) if crit else q('TODO: what has to be true for the benefit to be there')}",
        'serves = "benefit"  # or "risk: ..."', *([f"# from {cmd['where']}"] if cmd else []), f"command = {q(cmd['value'], ensure_ascii=False) if cmd else q('TODO: the command that proves it')}", "",
        "# An error that this command must notice. Add one for each way in which the benefit could get lost.", "# [[criterion.break]]", '# name = "a delivery is five days late"', '# file = "data/orders.json"', '# set = "orders.0.arrives"   # or: find = "...", replace = "..."', "# to = 45", ""])


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    name = pathlib.Path(sys.argv[0]).name.removesuffix(".exe")
    for s in (sys.stdout, sys.stderr):
        if os.name == "nt" and hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    if argv[:1] == ["record"]:
        if "--" not in argv or "--from" not in argv[:argv.index("--")] or argv.index("--from") != 2:
            print(f"use: {name} record <result> --from <files...> -- <command>", file=sys.stderr)
            return 2
        cut = argv.index("--")
        command = argv[cut + 1] if len(argv) == cut + 2 else shlex.join(argv[cut + 1:])
        try:
            record(pathlib.Path.cwd(), argv[1], argv[3:cut], command, 3600)
        except (OSError, BadConfig) as e:
            print(e, file=sys.stderr)
            return 2
        print(f"recorded {argv[1]}")
        return 0
    init = argv[:1] == ["init"]
    p = argparse.ArgumentParser(prog=name, description=__doc__.replace("release_check.py", name), formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", nargs="?", default=".")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--json", action="store_true", help="print the report as JSON")
    o = p.parse_args(argv[1:] if init else argv)
    root = pathlib.Path(o.folder).resolve()
    if not root.is_dir():
        print(f"{o.folder} is not a folder", file=sys.stderr)
        return 2
    try:
        if init:
            if (root / CONFIG).exists():
                raise BadConfig(f"{CONFIG} already exists")
            (root / CONFIG).write_text(draft(look(root)), encoding="utf-8")
            print(f"wrote {root / CONFIG}")
            return 0
        r = check(root) if (root / CONFIG).exists() else look(root)
    except (BadConfig, OSError, ValueError) as e:
        print(f"cannot check this project: {e}", file=sys.stderr)
        return 2
    print(json.dumps(r, indent=1, ensure_ascii=False) if o.json else text(r), end="" if not o.json else "\n")
    return int(bool(r["gaps"]) or any(c["status"] != "proven" for c in r["criteria"]))


if __name__ == "__main__":
    sys.exit(main())
