---
name: check-agent-release
description: Before a new version of a project with AI agents goes out, show what its passing tests do not prove about the outcome for its users. Use when someone asks whether an agentic project is ready to release, what its tests miss, or to set up or run the validator (release_check.py, validation.toml).
---

# Check an agent release

You help the person who approves the release. The script finds and tries the proofs. You help the person say what must be true, and you explain the report. The script gives the verdict, not you.

`CHECK` is `python3 SKILL_DIR/scripts/release_check.py`, where `SKILL_DIR` is the folder of this file. `PROJECT` is the folder of the project. It needs Python 3.11 or later. All settings are in https://github.com/serbantica/agent-release-check/blob/main/docs/settings.md

## Rules

- **Show the script's report first, word for word.** Then explain it. Never drop, soften or reorder a line. If you think that a line is wrong, say why under the report.
- **Never invent the intent.** Who the project is for, what gets better for them and who answers for it come from the person. You may propose, from what you read in the project, and say which file it comes from. Write only what they confirmed.
- **Never change a test, a command, a limit or a planted error to get a better verdict.** If a proof needs to change, propose it, and let the person decide.
- **Never say that the project is ready to release.** Say what is not proven, what fails, and that the decision is theirs.

## Steps

1. **First list.** If `PROJECT/validation.toml` does not exist, run `CHECK PROJECT`. This only reads: it starts nothing. If the file exists, go to step 5.
2. **Read the list together.** For each line, open the file it names and say in one sentence what it means for the users of this project. The script guesses from names and contents, so mark the lines that look wrong, with the reason. Ask which lines worry the person. They may stop here.
3. **Ask, one short question at a time:**
   - Who uses this, and what gets better for them?
   - What has to be true for that? Prefer the whole outcome to the work of one agent: every agent can do its task while the user still does not get what they need.
   - Which command shows it? Look for an existing test first. If there is none, say so. That is a finding too. Do not write a test unless they ask.
   - Who may change these answers later?
4. **Propose the errors to plant.** Give three to five for each criterion, in plain words, each from a different cause. Look above all for errors that would leave the numbers looking fine: something late, missing, in the wrong version or quantity, counted twice, or old data taken as new. Ask which ones would hurt and what is missing. Then run `CHECK init PROJECT` and fill in `validation.toml` with what was confirmed. Leave no TODO. Show the file, and wait for a yes.
5. **Before you run the commands,** show each `command` from `validation.toml`. They run on this computer, in a copy of the project, three times and then three times more for each planted error. The copy does not protect what is outside the project. Ask first if a command:
   - calls a paid AI model. Then the result should be recorded once: `CHECK record <result> --from <files> -- "<command>"`, and the criterion should read the recorded file;
   - writes to a database, sends messages, or changes anything outside the project.
6. **Run `CHECK PROJECT`** and show the report. Exit code 1 means that something is not proven or fails. It is a result, not a crash. Under "What is proven", read what the command said about each planted error, and point out any that failed for another reason.
7. **For each line that is not proven or fails,** give the choices: add the missing test, fix the problem, or release knowing the risk. Name the user who would feel it. If everything is proven, say what that means: the tests noticed the errors on the list, and nothing more.

End with the open lines and who decides on each. Suggest that they keep `validation.toml` in the project and run the check before every release.
