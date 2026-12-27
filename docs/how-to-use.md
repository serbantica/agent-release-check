# Try it on your project

You run one command in your project's folder. In a few seconds you get a list, in plain sentences, of what your tests do not prove.

- **You need:** a computer with your project on it, and Python 3.11 or later. It does not run on a phone, but you can read below what you would get.
- **The first run only reads.** It starts nothing, changes nothing and sends nothing anywhere.
- **It is free**, and it is a single file: [release_check.py](../release_check.py).

## What you get

This is a shortened first report, from a public project where an AI writes research reports:

> **What is not proven**
>
> - **That the behaviour tests run on every change**: 6 evaluation files were found, but no workflow or script that starts them.
> - **That the recorded results belong to this version**: 3 of 3 recorded results do not say which version they were made from.
> - **What the user gains, and who answers for it**: no criterion is tied to a benefit and nobody is named.
>
> **Settings worth adding**
>
> - `prompts.py`: a result made with an older version of this prompt no longer proves anything.

Each line is a question to answer before the release. Some lines can be wrong, because the first run guesses from file names and contents. Each finding about a file names that file, so you can look.

## Step 1: get the first list

Download the file into your project's folder:

```bash
curl -O https://raw.githubusercontent.com/serbantica/agent-release-check/main/release_check.py
```

Run it:

```bash
python3 release_check.py
```

You can stop here. The list is already useful, and nothing in your project has changed.

## Step 2: say what must be true

```bash
python3 release_check.py init
```

This writes a file, `validation.toml`, with what it found in your project. You fill in the rest, by hand:

- who the project is for, and what gets better for them;
- one thing that must be true for that, and the command that shows it. It can be a test you already have;
- one error that would hurt, so that the tool can check that your test notices it.

This is how it looks for the factory in the case, where twelve parts have to arrive together:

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

The last part says: pretend that part P12 comes five days late, and see whether the test notices.

## Step 3: try to break the proof

```bash
python3 release_check.py
```

The same command now runs your test, then plants each error in a copy of the project and runs the test again. For the factory, with two criteria:

> **What is not proven**
>
> - **on time: at least 95% of the orders arrive on time** (not proven). It stays green with this error: part P12 arrives five days later than planned.
> - **complete sets: every machine has all 12 parts on its assembly day** (fails). complete_sets is 68.0%, limit 100.0%.

So "on time" cannot warn you, and the complete sets are already broken. You decide what to do before the release.

From this step on, the tool runs the commands written in `validation.toml`, on your machine. On somebody else's project, read that file first.

## If your test calls an AI model

Each run costs money, and the tool runs a test at least twice. So record the result once, together with the files it was made from:

```bash
python3 release_check.py record results/answers.json --from prompts/ agent.py -- "python3 ask_the_model.py"
```

In `validation.toml`, inside the criterion:

```toml
record = { file = "results/answers.json", made_from = ["prompts/", "agent.py"] }
```

Let the criterion's command read the recorded file, and plant the error in that file. When a prompt changes, the report says that the result belongs to an older version.

If an AI judge gives the scores, add a table where a person rated the same answers, with the columns `version`, `human` and `judge`:

```toml
judge = { labels = "labels.csv", version = "v2" }
```

## More

- All settings: [settings.md](settings.md)
- Run it at every release, in a GitHub workflow: [action.yml](../action.yml)
- The case behind it: [New agent release: tests pass. Is the outcome as intended?](https://serbantica.github.io/cases/agent-release-check/)
- Something is unclear, or it was wrong about your project: [tell me](https://github.com/serbantica/agent-release-check/issues)
