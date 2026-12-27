# The first run on public projects

C4 asks three things: the run finishes on the defaults, in at most ten minutes, and every suggested setting names the file it comes from. It does not ask whether the findings are right, so that was checked by reading the files. The reading was done by the AI assistant that built the tool, not by an independent person.

The six projects were chosen before looking at any result: open_deep_research, openai-cs-agents-demo and aider first, then gpt-researcher, magentic-ui and mini-swe-agent. The fixed versions are in `evalset/public_repos.py`. The check only reads files; nothing from these projects was started. A finding says what a default check could not see from outside. It is not a judgement of the project.

| | Findings, without the one that every project without settings gets | Wrong on reading |
|---|---|---|
| First three, first run | 6 | 4 |
| Next three, first run after the corrections | 6 | 2, and one count that was too high |
| All six, after all corrections | 8 | none seen, but no longer an independent measure |

What was wrong, and is now a test (`test_false_alarms_seen_on_public_projects`):

- a cleanup command with `|| true`, next to a test command, was read as a swallowed failure;
- a browser test with a real model was not recognised as a behaviour test;
- `self.fail(...)` was not recognised as a check;
- a comment about skipped tests was read as a skipped test;
- a unit test about "live browser" was taken for a test with a live model;
- a shared test setup file was read as a test without a check;
- a test that only imports the package was read as a test without a check.

So on a new project, expect some findings of the default check to be wrong. Each one names a file, so that a person can look.
