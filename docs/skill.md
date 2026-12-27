# Get the skill

The skill lets your coding agent, such as Claude Code or Codex, use the validator together with you. It runs the same program, so with the same settings you get the same verdict as when you [run it yourself](how-to-use.md). You use it before you release a new version of a project that uses AI agents.

What the agent does for you:

- it explains each line of the report, with the file it comes from;
- it asks you a few short questions about what must be true for your users;
- it proposes errors that you may not have thought of, and writes the settings file after you agree.

You get it once, then you use it before every release:

1. **Get it:** one command puts it where your agent looks for skills.
2. **Ask for it,** in your project's folder.
3. **Answer the questions** and choose the errors that would hurt.
4. **Read the report and decide:** add the missing test, fix the problem, or release knowing the risk.

## Step 1: get it

You need Python 3.11 or later. For Claude Code:

```bash
mkdir -p ~/.claude/skills
curl -L https://github.com/serbantica/agent-release-check/archive/refs/heads/main.tar.gz | tar -xz -C ~/.claude/skills --strip-components=2 agent-release-check-main/skills
```

For Codex, write `~/.agents/skills` in both lines instead. You can also copy the folder [check-agent-release](../skills/check-agent-release) there by hand.

## Step 2: ask for it

Start your agent in your project's folder and write:

> Check what our tests do not prove before we release this version.

The first run only reads your project. The agent shows you the list as the program wrote it, then explains it.

## Step 3: answer the questions

The agent asks who uses the product, what must be true for them, and which command shows it. Then it proposes errors to plant. For the factory in the case, where twelve parts have to arrive together, these could be: a part comes five days late, a part comes in the old version, half of the quantity is delivered.

You choose. Nothing goes into the settings file, `validation.toml`, without your yes.

## Step 4: read the report and decide

The program plants each error in a copy of your project and looks whether your tests notice. The agent shows you the commands before it runs them, and tells you if one of them costs money or changes something outside the project.

The agent should not tell you that the project is ready. That decision is yours.

## What to know before you use it

- **Your project is read by the AI model behind your agent,** under the terms you have with its provider. The program alone sends nothing anywhere: if that matters, [run it yourself](how-to-use.md).
- **The skill is not measured yet.** The results on the case page are those of the program. How good the agent's questions and proposals are, nobody has tested.
- An agent can still get something wrong. The report comes from the program, so compare the two if you are in doubt.

## More

- The instructions the agent follows: [SKILL.md](../skills/check-agent-release/SKILL.md)
- The case behind it: [New agent release: tests pass. Is the outcome as intended?](https://serbantica.github.io/cases/agent-release-check/)
- Something is unclear, or it was wrong about your project: [tell me](https://github.com/serbantica/agent-release-check/issues)
