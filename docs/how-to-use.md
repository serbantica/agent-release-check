# How to use the validator

The validator is a small, free program that you run on your computer, on the folder of a project that uses AI agents. You use it before you release a new version. Your tests tell you what works; the validator tells you what those tests do not prove.

In your project's folder, this one command starts it:

```bash
uvx agent-release-check
```

You use it before every release:

1. **Install uv,** once. It is the small, free program behind the `uvx` command.
2. **Run the validator.** You get a list of what is not proven.
3. **Read the list** and choose the lines that matter for your users.
4. **Write down what must be true** for them, and one error that would hurt.
5. **Run it again.** It makes that error on purpose, in a copy of your project, and shows whether your tests notice.
6. **Decide:** add the missing test, fix the problem, or release knowing the risk.

The validator does not use AI, does not fix anything and does not decide for you. The first list takes a few minutes. Step 4 takes longer, because you have to think about what your users need.

You can also [let your coding agent do this with you](skill.md): it runs the same program, asks the questions and writes the settings file.

## Step 1: install uv

You need a computer with your project on it: Linux, macOS or Windows. It does not run on a phone.

Follow [uv's installation page](https://docs.astral.sh/uv/getting-started/installation/): it is one command for each system. You do not install the validator itself, because `uvx` downloads it when you run it.

Would you rather not use uv? See [Without uv](#without-uv).

## Step 2: run it

Open a terminal in your project's folder:

```bash
uvx agent-release-check
```

The first run only reads: it starts nothing, changes nothing and sends nothing anywhere. You get a list like this one, shortened, from a public project where an AI writes research reports:

> **What is not proven**
>
> - **That the behaviour tests run on every change**: 6 evaluation files were found, but no workflow or script that starts them.
> - **That the recorded results belong to this version**: 3 of 3 recorded results do not say which version they were made from.
> - **What the user gains, and who answers for it**: no criterion is tied to a benefit and nobody is named.
>
> **Settings worth adding**
>
> - `prompts.py`: a result made with an older version of this prompt no longer proves anything.

## Step 3: read the list

Take each line as a question. In the list above, the first one asks: "Who runs the tests of the AI's answers, and when?" If nobody does, a new version can go out without them.

Some lines can be wrong, because the first run guesses from file names and contents. Most lines name a file, so you can look. Skip what does not matter for your project.

You can stop here, or go on with the lines that worry you.

## Step 4: write down what must be true

```bash
uvx agent-release-check init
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

## Step 5: run it again

```bash
uvx agent-release-check
```

The same command now runs your test, then plants each error in a copy of the project and runs the test again. For the factory, with two criteria:

> **What is not proven**
>
> - **on time: at least 95% of the orders arrive on time** (not proven). It stays green with this error: part P12 arrives five days later than planned.
> - **complete sets: every machine has all 12 parts on its assembly day** (fails). complete_sets is 68.0%, limit 100.0%.

From this step on, the tool runs the commands written in `validation.toml`, on your machine. On somebody else's project, read that file first. On Windows, these commands need [Git for Windows](https://git-scm.com/download/win).

## Step 6: decide

In this example, "on time" cannot warn you, and the complete sets are already broken. So this version should wait until the choice of suppliers is fixed. If you release it anyway, you know what you risk.

Everything proven means only this: your tests noticed the errors that you listed. When a client finds a problem that was not on the list, add it.

## If your test calls an AI model

Each run costs money, and the tool runs a test three times, and three times more for each planted error. So record the result once, together with the files it was made from:

```bash
uvx agent-release-check record results/answers.json --from prompts/ agent.py -- "python3 ask_the_model.py"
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

## Without uv

If you have Python 3.11 or later, install the validator with pip and run it by its name:

```bash
pip install agent-release-check
agent-release-check
```

The rest of this page stays the same, without `uvx` in front.

## More

- All settings: [settings.md](settings.md)
- Run it at every release, in a GitHub workflow: [action.yml](../action.yml)
- The case behind it: [New agent release: tests pass. Is the outcome as intended?](https://serbantica.github.io/cases/agent-release-check/)
- Something is unclear, or it was wrong about your project: [tell me](https://github.com/serbantica/agent-release-check/issues)
