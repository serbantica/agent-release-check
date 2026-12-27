#!/usr/bin/env python3
"""C4: the first run, on defaults, on public projects of other people. Fetches fixed versions, runs the check, writes results/public-repos.json.

Nothing from those projects is started or copied here; only the counts and the findings are kept.
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).parent.parent
FIRST = [("langchain-ai/open_deep_research", "1b7d2e80db9faa586165c60e09096dbbfd483a64"), ("openai/openai-cs-agents-demo", "0dc1c8c382e78bad1ac708bbd1ae73505847f9e5"), ("Aider-AI/aider", "5dc9490bb35f9729ef2c95d00a19ccd30c26339c")]
SECOND = [("assafelovic/gpt-researcher", "5a97acc4c0b66c6f5036210a5dfb7ccb4771303a"), ("microsoft/magentic-ui", "7904a8396e418295458cc0c8a51000c5e14e73a9"), ("SWE-agent/mini-swe-agent", "eea7bc9f9c5eed05a176203c4eb8734c95d26e1e")]

out = []
for name, commit in FIRST + SECOND:
    with tempfile.TemporaryDirectory() as d:
        git = ["git", "-C", d]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "fetch", "-q", "--depth", "1", f"https://github.com/{name}", commit], check=True)
        subprocess.run([*git, "-c", "filter.lfs.smudge=", "-c", "filter.lfs.required=false", "checkout", "-q", "FETCH_HEAD"], check=True)
        t = time.monotonic()
        p = subprocess.run([sys.executable, "-I", str(ROOT / "release_check.py"), d, "--json"], capture_output=True, text=True)
        seconds = round(time.monotonic() - t, 1)
        r = json.loads(p.stdout) if p.returncode in (0, 1) else {"seen": {}, "gaps": [], "suggestions": []}
        named = [s for s in r["suggestions"] if s["where"] and (pathlib.Path(d) / s["where"].split(":")[0]).is_file()]
        out.append({"repo": name, "commit": commit, "seconds": seconds, "finished": p.returncode in (0, 1), "seen": r["seen"], "suggestions": len(r["suggestions"]), "with_source": len(named), "gaps": r["gaps"]})
        print(name, seconds, "s", len(named), "of", len(r["suggestions"]), "suggestions name their file")
        for g in r["gaps"][:-1]:
            print("   ", g["what"], "|", g["why"], "|", g["where"])
(ROOT / "results/public-repos.json").write_text(json.dumps({"repos": out}, indent=1) + "\n", encoding="utf-8")
