# How to use it

It is one file, [`release_check.py`](../release_check.py). It needs Python 3.11 or later and nothing else.

```bash
curl -O https://raw.githubusercontent.com/serbantica/agent-release-check/main/release_check.py
python3 release_check.py            # the first run: reads your project, starts nothing
python3 release_check.py init       # writes a first validation.toml from what it found
python3 release_check.py            # now runs your proofs, and tries to break them
```

A criterion names its proof and the errors that the proof has to notice:

```toml
[intent]
beneficiary = "the assembly shop"
benefit = "every machine finds its whole set of 12 subassemblies on the assembly day"
owner = "the technical owner of the product"

[[criterion]]
id = "complete sets"
statement = "every machine has all 12 parts on its assembly day"
serves = "benefit"
command = "python3 checks.py complete_sets 1"

[[criterion.break]]
name = "part P12 arrives five days later than planned"
file = "scenario.json"
set = "events"
to = [{ part = "P12", delay = 5 }]
```

A proof that calls a model costs money at each run: it runs twice, and once more for each planted error. So record its result once, let the command read the record, and plant the error in the record. The tool then reports when the record is out of date:

```bash
python3 release_check.py record results/answers.json --from prompts/ agent.py -- "python3 ask_the_model.py"
```

```toml
record = { file = "results/answers.json", made_from = ["prompts/", "agent.py"] }
judge = { labels = "labels.csv", version = "v2" }   # an AI judge: the columns version, human and judge
```

With settings, the tool runs the commands written in `validation.toml`, on your machine. Read that file before you run it on somebody else's project. All settings: [settings.md](settings.md).
