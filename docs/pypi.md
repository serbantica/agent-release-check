# agent-release-check

You have a project with AI agents, and its tests pass. Before you release, this tool lists what those tests do **not** prove. It uses no AI, needs no account, and has no dependencies beyond Python 3.11.

## Try it

In your project's folder, with [uv](https://docs.astral.sh/uv/) and nothing to install:

```bash
uvx agent-release-check
```

Or `pipx run agent-release-check`, or `pip install agent-release-check` and then `agent-release-check`.

The first run only reads: it starts nothing, changes nothing and sends nothing anywhere. You get a list such as this one, shortened:

> **What is not proven**
>
> - **That the behaviour tests run on every change**: 6 evaluation files were found, but no workflow or script that starts them.
> - **That the recorded results belong to this version**: 3 of 3 recorded results do not say which version they were made from.

Some findings can be wrong, because this run guesses from the names and contents of the files. Each one names its file, so that you can check it.

## Try your proof

```bash
agent-release-check init
```

This writes `validation.toml`. There you say what must be true for your users, which command shows it, and which errors would hurt. The next run plants each error in a copy of the project and looks whether your command notices. A test that stays green while the error is there proves nothing.

The command can be anything that ends with 0 when all is well: pytest, promptfoo, DeepEval or your own script. From here on the tool runs the commands in `validation.toml`, so on somebody else's project read that file first. On Windows these commands need [Git for Windows](https://git-scm.com/download/win), which brings `bash`.

## Limits

- It tries only the errors on your list.
- "Proven" means that your tests noticed those errors. It does not mean that the product is ready; that decision stays with you.

More: [how to use it, step by step](https://github.com/serbantica/agent-release-check/blob/main/docs/how-to-use.md), [all settings](https://github.com/serbantica/agent-release-check/blob/main/docs/settings.md), and [the case behind it, with measured results](https://serbantica.github.io/cases/agent-release-check/).
