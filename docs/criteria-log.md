# Criteria change log

Every change to a criterion or a threshold, with the level at which it was made (charter §6). A threshold is never lowered silently.

| Date | Criterion | Before → after | Level (implementation / criteria / intent) | Reason |
|---|---|---|---|---|
| 2026-12-27 | C1-C5 | none → first version | criteria | Agreed with the intent owner before anything was built |
| 2026-12-27 | C1 | first measurement 17 of 20 → 18 of 20 | implementation | One of the 20 cases was wrong: its planted error was not silent, the proof did notice it. The case now uses a smaller error, and `eval.py` checks that every planted problem is really silent. The other two misses are blind spots, put in on purpose |
| 2026-12-27 | C2 | first measurement 2 of 20 → 1 of 20 | implementation | A proof with a shell pipe was reported as changing its answer, because of the way the tool started commands. The tool now starts them as they are written. The remaining one is a proof that asks git |
| 2026-12-27 | C4 | measured on 3 public projects → measured on 6 | implementation | The first three were used to correct the default check, so three more were added. See [public-projects.md](public-projects.md) |
| 2027-01-01 | C3 | 20 cases → 24 cases. The threshold stays at zero accepted | criteria | The set had no proof that fails at random and no program that crashes, which could both look as if they noticed the planted error. Two cases of each were added |
