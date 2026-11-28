# Requirements check

Each project requirement, with a testable acceptance criterion, the evidence that checks it, and its status. The criteria were agreed step by step during the build and written down here at the end. Status was checked against the repo on 2026-11-28.

**Status:** 48 Pass, 2 Caveat, 3 Open (53 requirements, plus 2 stretch features not attempted)

- **Pass:** the criterion is met and the evidence shows it.
- **Caveat:** met, with a known limit.
- **Open:** not done yet.

## Functionality

| Requirement | Acceptance criterion | Evidence | Status |
|---|---|---|---|
| Does something useful with AI | A plain-text description becomes scheduled pet care tasks | README sample interactions; eval cases 1, 2 and 7 | Pass |
| Advanced AI feature: agentic workflow | The LLM drafts tasks, code checks each one, and the LLM fixes failures once without the user stepping in | `tasks_from_description()` and `check_with_retry()` in `ai_parser.py`; eval cases 3 and 4 show "Fixed ... after one retry" | Pass |
| Fully integrated into the app | The app runs the same loop, and approved tasks change the plan the Scheduler builds | `app.py` calls `tasks_from_description()` and `add_to_owner()`; eval case 3 checks the real plan has no conflicts | Pass |
| Runs correctly and reproducibly | A fresh virtual environment from `requirements.txt` passes all tests; the LLM runs at temperature 0 | `python -m pytest`: 79 passed; `temperature=0` in `GeminiClient.send()` | Caveat: live replies still vary slightly (one task title changed between runs). Tested on Python 3.14.7 only. |
| Logging or guardrails | Invalid or conflicting tasks never reach the owner unflagged; calls, rejections, retries, drops and approvals are logged | `test_guardrail_logs_rejections_retries_and_drops`; [guardrail_examples.md](guardrail_examples.md) | Pass |
| Clear setup steps | The README lists install, key and run commands; the app works without a key | README **Setup** and **Running it**; headless run with no key: AI section shows an "off" notice and manual entry still builds a plan | Pass |

## Design and architecture

| Requirement | Acceptance criterion | Evidence | Status |
|---|---|---|---|
| Diagram shows components and data flow | Input, process and output are all shown | [architecture.mmd](../diagrams/architecture.mmd): owner, then the agentic loop, then the Scheduler, then the daily plan | Pass |
| Diagram shows where humans or testing check AI output | Human review and testing appear as nodes | "Human check" node; "Testing: pytest + evaluate.py" node | Pass |
| Diagram matches the implementation | Every entry point and step in the diagram exists in the code | Nodes name `app.py`, `demo.py`, `ai_parser.py` and `pawpal_system.py` | Pass |
| Mermaid source, not only an image | A `.mmd` file is tracked in `diagrams/` | `diagrams/architecture.mmd`, with the PNG export in `assets/` | Pass |

## Documentation (README)

| Requirement | Acceptance criterion | Evidence | Status |
|---|---|---|---|
| Names the original project with a 2–3 sentence summary | PawPal+ (Module 2) is named, and its goals and capabilities are summarized | README **Original project** | Pass |
| Title and summary | What it does and why it matters | README title and opening paragraphs | Pass |
| Architecture overview | The diagram is explained in a short walkthrough | README **Architecture overview**, 6 steps | Pass |
| Setup instructions | Someone can install and run it without guessing | README **Setup** and **Running it** | Pass |
| 2–3 sample interactions | Real inputs and outputs in fenced code blocks | README **Sample interactions**: 3 end-to-end `demo.py` runs | Pass |
| Design decisions | Each choice is listed with its trade-off | README **Design decisions**: 9 items | Pass |
| Testing summary | What worked, what didn't, what I learned | README **Testing summary** | Pass |
| Brief reflection | A short note on what the project taught me | README **Reflection** | Pass |

## Reliability and evaluation

| Requirement | Acceptance criterion | Evidence | Status |
|---|---|---|---|
| At least one way to measure reliability | Automated tests plus a live evaluation | 79 offline tests; `evaluate.py` with 7 live cases | Pass |
| Results summarized in a few lines | Pass counts and the main weakness are stated | README: "6 of 7 cases and 18 of 19 checks passed" | Pass |
| Results in a parseable format | A table or structured text | [eval_results.md](eval_results.md), a markdown table | Pass |
| Harder cases added once easy ones pass | New cases target likely weaknesses | Eval cases 6 and 7 | Caveat: case 6 fails because AI tasks have no due date. This is documented, not fixed. |

## Reflection and ethics (model_card.md)

| Requirement | Acceptance criterion | Evidence | Status |
|---|---|---|---|
| Limitations and biases | Specific, with evidence | [model_card.md](../model_card.md) **Limitations and biases** | Pass |
| Misuse and prevention | Each risk is paired with what prevents it | **Misuse and prevention** | Pass |
| Testing surprises | Real findings from this build | **What surprised me in testing** | Pass |
| How AI was used in development | Prompting, debugging and design are each described with an example | **AI collaboration** bullets | Pass |
| AI collaboration | One accepted and one rejected suggestion, each with a reason | **AI collaboration** | Pass |

## Project-specific requirements

| Requirement | Acceptance criterion | Evidence | Status |
|---|---|---|---|
| Gemini, reusing the DocuBot client pattern | Same wrapper shape, key from the environment, same model | `GeminiClient` in `ai_parser.py`, `gemini-3.5-flash-lite` | Pass |
| Guardrail with one retry, then drop | A failed task is retried once with the error, then dropped with a warning | `test_invalid_task_is_fixed_after_one_retry`, `test_task_still_invalid_after_retry_is_dropped` | Pass |
| Evaluation script with a pass/fail summary | About 5 cases with expected results, and a summary at the end | `evaluate.py`: 7 cases with a **Summary** section | Pass |
| Python logging to a file | LLM calls, validation failures, retries and drops are written to a log file | `setup_logging()` writes to `pawpal.log` | Pass |
| Dependencies and env config | `google-genai` and `python-dotenv` in requirements; `.env.example` committed | `requirements.txt`, `.env.example` | Pass |
| Secrets and logs kept out of git | `.env`, `*.env` and `*.log` are ignored; no key in tracked files | `git check-ignore .env pawpal.log`; searching tracked files for a key pattern finds nothing | Pass |
| Manual entry works without a key | The app runs and plans with no `GEMINI_API_KEY` | Headless run without a key (see Functionality) | Pass |
| Module 2 work left intact | `reflection.md`, `pawpal_system.py`, `test_pawpal.py` and `main.py` are unchanged | `git diff 3f9465b HEAD` on those files is empty | Pass |

## Presentation and portfolio

| Requirement | Acceptance criterion | Evidence | Status |
|---|---|---|---|
| 5–7 minute presentation | The system, a demo and what I learned are presented | Given live, outside the repo | Open |
| Portfolio artifact: GitHub link | The README links to the public repo | README **Portfolio** | Pass |
| Portfolio artifact: reflection paragraph | A short paragraph on what the project says about me as an AI engineer | README **Portfolio** | Pass |
| README evidence: sample command executions | Commands are shown with their real output | README blocks for `python demo.py`, `python -m pytest` and `python evaluate.py --save` | Pass |
| README evidence: end-to-end run with 2–3 inputs | Each run goes from a description to a daily plan | README **Sample interactions**: 3 `demo.py` runs | Pass |
| README evidence: AI feature behavior | The agentic fix step is visible in the output | Runs 2 and 3 show "Fixed ... after one retry" | Pass |
| README evidence: reliability and guardrail results | Test, evaluation and guardrail outcomes are shown | README **Testing summary**; [eval_results.md](eval_results.md); [guardrail_examples.md](guardrail_examples.md) | Pass |
| README evidence: clear outputs for each case | Every input has its output directly below it | README **Sample interactions** | Pass |

## Stretch features (bonus)

| Requirement | Acceptance criterion | Evidence | Status |
|---|---|---|---|
| Test harness or evaluation script | Runs on several predefined inputs and prints a pass/fail summary | `evaluate.py`: 7 cases, **Summary** section | Pass |
| Agentic workflow enhancement | A decision chain runs, and its intermediate traces are saved in `ai_interactions.md` or a committed log linked from it | Draft, check, fix or drop, approve; traces in [ai_interactions.md](../ai_interactions.md), linked to [agent_trace.txt](agent_trace.txt) | Pass |
| RAG enhancement | Not attempted | None | Not attempted |
| Fine-tuning or specialization | Not attempted | None | Not attempted |

## Submission

| Requirement | Acceptance criterion | Evidence | Status |
|---|---|---|---|
| Pushed to the correct repository | `main` matches `origin/main` on `lcohen23/applied-ai-system-project` | In sync through the model card commit | Pass |
| Repository is public | GitHub reports it as public | GitHub API: `"visibility": "public"` | Pass |
| Required files present | Code, README, model card and the Mermaid diagram in `diagrams/` | All are tracked by git | Pass |
| Execution evidence as text, not screenshots | Command output and logs in markdown or `.txt` | `docs/eval_results.md`, `docs/guardrail_examples.md`, README output blocks | Pass |
| Multiple meaningful commits | One commit per step | 11 commits since the Module 2 submission, 25 in total | Pass |
| Demo evidence in the README | 2–3 inputs and outputs in fenced code blocks | README **Sample interactions**: 3 `demo.py` transcripts | Pass |
| Loom walkthrough (optional) | A link in the README | None | Open (optional) |
| Final changes pushed before the deadline | All work is committed and pushed | Done when the final commit is pushed | Open |
