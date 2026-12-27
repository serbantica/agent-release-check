---
title: "New agent release: tests pass. Is the outcome as intended?"
summary: "Before a new version of an AI product goes out, the person who approves it needs to know what the passing tests do not show."
thread: "multi-agent-flows"
sector: "Manufacturing supply chain"
solution:
  need: "New agent release: is the outcome as intended?"
  does: "Tries the proof behind a release: it plants errors, and lists first what is not proven."
  agents: "A free tool that runs on your project. The supply chain in the example is simulated, with rules instead of AI models."
actions:
  - label: "Get the validator"
    url: "https://github.com/serbantica/agent-release-check#how-to-use-it"
declared_stage: concept
repo: "https://github.com/serbantica/agent-release-check"
intent_owner: "Serban (demo); the technical owner of the product at a real client"
publish_check:
  passed: false
  date: ""
---

# New agent release: tests pass. Is the outcome as intended?

> Before a new version of an AI product goes out, the person who approves it needs to know what the passing tests do not show.

## The problem

A manufacturer builds large industrial machines. At one assembly step, twelve subassemblies have to be there at the same time, in the right quantity and in versions that fit together. Each can come from several suppliers, with different prices, delivery times and versions. If one is missing, the other eleven wait, already paid for.

Four AI assistants run this supply: one plans what is needed and when, one chooses the suppliers, one places the orders, and one follows the deliveries and keeps the dates up to date. A new version is tested. All tests pass, purchase costs fall by almost 4%, and on-time deliveries rise from 88% to 96%. It goes out.

Three weeks later the assembly step stops. Eleven subassemblies are there. The twelfth comes from a cheaper supplier who needed five more days. The new date was written into the order, so the delivery still counts as "on time".

Each assistant did its task, and each number got better. But the numbers measured orders one by one, and the factory needs all twelve together. The person who approved the release saw passing tests and better numbers. Nothing told them that no test checked the one thing the factory needs.

*The company and its figures are an invented example.*

## What we propose

A check that runs before the release and lists what has no proof yet. Tools that score a repository, and tools that test an AI's answers, already exist. What we add is a **validation layer** over the proof itself: it asks whether a green result means what the person thinks it means.

1. **Start with the defaults.** The first run needs no setup and starts nothing. It separates the tests of the code from the tests of what the assistants actually do, and shows what nobody checks.
2. **Try the proof.** The owner lists the errors that would hurt. The tool plants them one at a time, in a copy, and looks whether the test or the number notices. In the example, it delays one of the twelve subassemblies by five days. "On time" stays green, so that number cannot show the problem. It also marks proof that belongs to an older version, and automatic scores that no person has checked.
3. **Suggest the next settings.** The report names the settings worth adding for this project and the file each one comes from, so that the setup grows only where it helps.

The report starts with what is not proven and gives no overall score. It does not say that the product is ready: that decision stays with the person.

C1, C2, C4 and C5 measure the product: how many hidden problems it finds, how often it complains for nothing, and how easy it is to start. C3 measures the validation layer: whether it can be made to accept bad proof.

## Where it stands

It works on the simulated supply chain. There, "on time" at 96% is reported as not proven. A check of the complete sets shows what the new version did: only 68% of the machines have all twelve parts on the day, against 100% before.

Of 20 hidden problems planted by us, it reported 18. The two it missed are a real limit, and we put them there on purpose: the tool tries only the errors that the owner listed. If nobody thinks of a delivery in the wrong version, a proof that ignores versions passes as good. It complained for nothing about 1 of 20 good proofs, and accepted none of 20 bad ones.

The first run finished in under a second on each of six public projects of other people. But some of what it said there was wrong: 6 of its first 12 findings. We corrected those cases, and a new project will still show others. [What was wrong, and why](docs/public-projects.md).

Nobody outside has used it yet. And we wrote both the tool and the problems planted to test it, so problems invented by someone else may be harder.

## How to use it

It is one file, [`release_check.py`](release_check.py). It needs Python 3.11 or later and nothing else.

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

With settings, the tool runs the commands written in `validation.toml`, on your machine. Read that file before you run it on somebody else's project. All settings: [docs/settings.md](docs/settings.md).

## P — Problem: benefit and beneficiary

### Discovery

**The product**

- **Who uses it, and in what situation:** the technical owner of an existing product with AI agents, when deciding whether a new version goes out. The engineer who will run the system reads the same report before taking it over.
- **What they do today without it, and what hurts:** the tests are green and the demo works, so everything looks right. The problem appears after delivery.
- **Who decides to adopt it, or pays:** the technical owner installs the free tool. The person who answers to the client, such as a CTO or a delivery manager, pays for what the tool cannot do alone: setting the benefit and the criteria.
- **What would make them abandon it after a month:** a report that stays green and becomes a formality, or a setup that is too complex at the start. For the first, the tool tries to break each proof. For the second, it runs on defaults and suggests the settings later.

**Where validation belongs**

- **Where the product could look fine while working against the beneficiary:** a "proven" that hides something. Four causes: a test that cannot fail, proof from an older version, an AI judge that nobody checked, and a gap that nobody sees.
- **Title test:** yes. It names the moment and the question that the technical owner has to answer. The word "agent" stays as a deliberate exception to the retell test, because the reader of this case works with agents.

**Beneficiary:** the technical owner of a product with AI agents, who decides whether a new version goes out.

**Intended benefit:** before the release, they see what is not proven about the product doing its job, instead of hearing it from a client.

### Intent

- **Initial request, as first stated:** "Agentic app/repo/project validator"
- **Clarified benefit:** not a score for a project, but a list of what its passing tests do not prove about the outcome.
- **How it was clarified:** in conversation, one question at a time, and with the supply chain example.
- **Long-term satisfaction signal:** OPEN
- **Intent owner:** Serban

**Intent change log:** [docs/intent-log.md](docs/intent-log.md) (explicit changes only)

## C — Criteria

| ID | Criterion | Traces to (intent) | Threshold | Checked in development (CI) | Checked in use (where the user sees it) |
|---|---|---|---|---|---|
| C1 | Silent problems, planted in the simulated project, that are reported as "not proven" | They see what is not proven | At least 18 of 20 | On every change | The report opens with them, and names the error that went unnoticed |
| C2 | Good proofs that are wrongly reported | Risk: a report full of false alarms is ignored | At most 2 of 20 | On every change | Each line gives its reason, so that a person can check it |
| C3 | Bad proofs that are accepted: invented, from an older version, or scored by an AI judge nobody checked | Risk: a "proven" that hides something | 0 of 20 | On every change | The report names what is missing or which file changed since |
| C4 | The first run on public projects of other people, on the defaults | Risk: the setup is too complex at the start | 3 projects, at most 10 minutes each, and every suggested setting names its file | At each release | The report itself |
| C5 | One person installs it without our help and finds a real problem in their own project | Before the release, instead of hearing it from a client | 1 person | Not in CI | Asked directly |

**Automated judges.** None. Every case has a known correct answer.

**Criteria change log:** [docs/criteria-log.md](docs/criteria-log.md). A threshold is never lowered silently.

## F — Flow and architecture

```mermaid
flowchart LR
  V[New version] --> D[Default check: reads the files]
  D --> S[Suggested settings]
  S --> C[Your criteria, proofs and errors]
  C --> B[Runs each proof, plants each error in a copy]
  B --> R[Report: not proven first]
  R --> P[Person who approves the release]
  classDef replaceable stroke-dasharray: 5 5
  class C replaceable
```

| Component | Role | Replaceable | Current choice |
|---|---|---|---|
| Default check | Finds tests, evaluations, prompts and model calls, and what is missing between them | no | Rules over file names and contents |
| Criteria, proofs and errors | Say what the product is for and how that is shown | yes | Yours, in `validation.toml` |
| Trial | Runs each proof twice, then once for each planted error | no | `release_check.py` |
| Record | Ties a result to the prompts, code and model settings it was made from | no | `release_check.py record` |

### Decision

- **Chosen:** try to break each proof, and list first what is not proven.
- **Rejected:** a score for the whole project.
- **Why:** a score of 87 looks the same whether or not the one missing proof is the one that matters.
- **What would reopen it:** a score that predicts, on real releases, which ones cause complaints.

### Applying this to your system

1. **Discovery with you:** who your product serves, what it must do for them, and which failures would look fine in your tests.
2. **Intent and criteria, written together:** we write the benefit in one line and the criteria that show it. The criteria are yours; what carries over from this case is the rule that each proof has to notice its planted errors.
3. **Where the check sits in your system:** in the workflow that runs before a release, next to your tests. It uses the commands you already have.
4. **Who approves:** the technical owner of the product owns the intent, and approves every change to a criterion.
5. **What CI computes, and what you see in use:** the report on every change, starting with what is not proven.

- **What I need from you:** access to the repository, the person who answers for the product, and a few problems that reached your clients.
- **What you get:** the settings file with your criteria, the errors worth planting, and the check in your workflow.
- **Real or simulated in this case:** the tool is real and runs on any project. The supply chain is simulated: its four assistants follow fixed rules, and no AI model runs. What it finds in a system with real models is not measured.

## R — Result

- **Stage:** computed by CI.
- **Criteria results:**

| ID | Threshold | Result | Measured where |
|---|---|---|---|
| C1 | At least 18 of 20 | 18 of 20 | CI |
| C2 | At most 2 of 20 | 1 of 20 | CI |
| C3 | 0 of 20 | 0 of 20 | CI |
| C4 | 3 projects | 6 of 6 projects, under one second each | `results/public-repos.json` |
| C5 | 1 person | Not measured | |

- **In-use validation (required):** the report gives the reason and the file for each line. It has not been observed at a real release.
- **Judge agreement:** no automated judge is used.
- **Drift observed:** none so far. The first measurement gave 17 of 20 on C1. One of the planted problems was not a silent one, so that case was corrected, not the threshold ([docs/criteria-log.md](docs/criteria-log.md)).
- **Limits:** the tool tries only the errors on the list. It cannot recognise a recorded result, or human labels, that somebody made up in full. A proof that asks git fails, because the copy it runs in has no git history. The default check guesses what a file is from its name and contents, so some of its findings are wrong. It does not say whether the criteria are the right ones. Only one project is checked at a time, and a change made by the model's provider shows up only when the proof runs again.

## O — Only if asked: technical detail

- In a GitHub workflow, the [Action](action.yml) adds the report to the summary. With `stop: "true"` it also stops the workflow while something is not proven:

  ```yaml
  - uses: serbantica/agent-release-check@main
    with:
      stop: "true"
  ```

- The simulated supply chain: `demo/`. Try it with `python3 release_check.py demo`
- Settings: [docs/settings.md](docs/settings.md)
- How to run: `npm run test`, `npm run eval`
- Tests: `tests/`
- Evals and thresholds: `eval.py`, the 60 cases in `evalset/cases.py`, results in `results/eval.json`
- C4: `evalset/public_repos.py` fetches fixed versions of six public projects and only reads them
- Data: invented, written by `demo/make_scenario.py`
- License: MIT for the code, CC BY-NC 4.0 for the text
