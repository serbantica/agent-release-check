"""Tries the installed command as a stranger would: python tests/installed.py <command...>. Standard library only."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

PYTHON = "python" if shutil.which("python") else "python3"
SETTINGS = '''
[intent]
beneficiary = "a"
benefit = "b"
owner = "c"
[[criterion]]
id = "C1"
statement = "the order is on time – în termen"
serves = "benefit"
command = "%s p.py"
[[criterion.break]]
name = "five days late"
file = "d.json"
set = "late"
to = 5
'''
PROOF = '''import json, pathlib, sys
d = json.loads(pathlib.Path("d.json").read_text())
assert pathlib.Path("node_modules/keep.txt").is_file(), "the installed packages are missing in the copy"
assert pathlib.Path(sys.prefix).resolve() == pathlib.Path(d["prefix"]).resolve(), f"the proof runs with another Python: {sys.prefix}"
assert d["late"] == 0, "the order is late"
'''


def main():
    command = [shutil.which(sys.argv[1]) or sys.argv[1], *(str(pathlib.Path(a).resolve()) if pathlib.Path(a).is_file() else a for a in sys.argv[2:])]

    def run(*args, code, says=""):
        p = subprocess.run([*command, *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
        assert p.returncode == code and says in p.stdout, (args, p.returncode, p.stdout, p.stderr)
        return p.stdout

    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d) / "my project"
        (root / "node_modules").mkdir(parents=True)
        (root / "node_modules/keep.txt").write_text("x")
        (root / "agent.py").write_text("import openai\n")
        # the full path, because Windows looks next to the running Python before it looks on the PATH
        prefix = subprocess.run([shutil.which(PYTHON), "-c", "import sys; print(sys.prefix)"], capture_output=True, text=True, check=True).stdout.strip()
        (root / "d.json").write_text(json.dumps({"late": 0, "prefix": prefix}))
        (root / "p.py").write_text(PROOF)
        version = run("--version", code=0).strip()
        run(code=1, says="# What is not proven")
        run("init", code=0)
        assert "TODO" in (root / "validation.toml").read_text(encoding="utf-8")
        (root / "validation.toml").write_text(SETTINGS % PYTHON, encoding="utf-8")
        (root / "agent.py").unlink()  # without it, the criterion is all there is to prove
        out = run(code=0)
        assert "noticed 1 of 1 planted errors" in out and "the order is late" in out and "în termen" in out, out
        assert (root / "node_modules/keep.txt").is_file(), "the project's installed packages were touched"
        assert json.loads((root / "d.json").read_text())["late"] == 0
    print(f"agent-release-check {version} works on {sys.platform}, Python {sys.version.split()[0]}, {os.path.basename(sys.argv[1])}")


if __name__ == "__main__":
    main()
