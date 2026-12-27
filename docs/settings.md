# Settings: validation.toml

`release_check.py init` writes a first version. Every command runs in a copy of the project, with `bash`.

| Setting | Meaning |
|---|---|
| `timeout_seconds` | Time allowed for one run of a command. 600 if missing |
| `[intent]` `beneficiary`, `benefit`, `owner` | Who the project is for, what gets better for them, and who may change these lines |
| `[[criterion]]` `id`, `statement` | A short name, and what has to be true |
| `serves` | `"benefit"`, or `"risk: ..."` with the risk it guards against |
| `command` | The proof. It ends with 0 when the statement is true |
| `[[criterion.break]]` | An error that the command has to notice |
| `break.name` | The error in plain words, for the report |
| `break.file`, `set`, `to` | Changes a value in a JSON file. The path has dots: `orders.0.arrives` |
| `break.file`, `find`, `replace` | Changes text in any other file |
| `break.expect` | Text that has to be in the output, so that a crash does not count as noticed |
| `record.file`, `record.made_from` | A recorded result, and the files or folders it depends on |
| `judge.labels`, `judge.version` | A CSV with the columns `human` and `judge`, and `version` if there are several |
| `judge.min_sample`, `judge.min_agreement` | 20 and 0.8 if missing. A choice of this tool, not a standard. Agreement is counted for each label of the person, and the lowest one counts |

A criterion is **proven** when its command passes twice and notices every planted error, its record belongs to this version, and its AI judge was compared with a person. It **fails** when the command itself fails. Everything else is **not proven**, with the reason.

Exit code: 0 everything is proven, 1 something is not proven or fails, 2 the project or the settings cannot be read.
