# PawPal+ AI: Plain-English Pet Care Planning

PawPal+ AI turns a pet owner's plain-English description, such as *"Mochi needs her thyroid pill every morning at 9"*, into scheduled care tasks. An LLM drafts the tasks, the app's own scheduling rules check them, and the LLM gets one chance to fix anything that fails. The owner approves the result before it reaches the daily plan.

It matters because the LLM is the only flexible part of the system. Every task it produces is checked by the deterministic code that was already tested, so a wrong guess becomes a visible warning, never a silent error in a pet's medication schedule.

## Original project

This project extends **PawPal+**, my CodePath AI110 Module 2 project. PawPal+ is a Streamlit app that helps a busy owner plan daily care across several pets. Owners entered pets and tasks through a form. A deterministic `Scheduler` then built a plan around the time available, task priorities and preferred times, flagged overlapping tasks, handled daily and weekly recurrence, and explained why each task was scheduled or skipped.

## What's new

- **Natural-language task entry.** Describe pets and tasks in plain text. Gemini returns structured JSON pets and tasks, and new pets are created automatically.
- **Agentic draft, check and fix loop.** Each drafted task must pass the same rules as the manual form and the Scheduler's `detect_conflicts()`. A failure is sent back to the LLM with the exact error for one retry. If it still fails, it is dropped with a reason.
- **Human review.** The owner sees the checked draft, including what was fixed or dropped, and clicks to add it. Nothing is scheduled until then.
- **Command-line demo.** `demo.py` runs the full flow from a description to a daily plan, asking for approval in between.
- **Evaluation script.** `evaluate.py` runs 7 fixed owner descriptions through the same loop and prints a pass/fail table.
- **Logging.** LLM calls, replies, rejections, retries, drops and owner approvals are written to `pawpal.log`.
- **Safe fallback.** Without an API key, the AI section is hidden and manual entry works as before.

## Architecture overview

![PawPal+ AI architecture](assets/architecture.png)

Source: [diagrams/architecture.mmd](diagrams/architecture.mmd)

1. **Input.** The owner types a description in `app.py` or passes one to `demo.py`. The app also keeps the original manual form.
2. **LLM draft** (`ai_parser.py`). Gemini (`gemini-3.5-flash-lite`, temperature 0, JSON mode) returns pets and tasks. The prompt lists the allowed values and treats the description as data only.
3. **Guardrail.** `build_task()` applies the manual form's rules: known pet, category, a duration of 1 to 240 minutes, priority, frequency and HH:MM time. `find_conflicts()` runs each timed task through a small trial `Scheduler` and its `detect_conflicts()`.
4. **Fix or drop.** A failed task goes back to the LLM once, with the error and the time ranges already taken. If the retry fails, the task is dropped with a reason.
5. **Human check.** The owner reviews the draft and approves or discards it, with a button in the app or a `y/n` prompt in `demo.py`.
6. **Output.** Approved tasks join the owner's data, and the original `Scheduler` builds the daily plan.

Each step is logged to `pawpal.log`. A saved trace of real runs is in [ai_interactions.md](ai_interactions.md).

Testing sits around the loop. `pytest` checks it offline with a fake LLM, and `evaluate.py` checks it live against Gemini.

## Setup

Tested on Python 3.14.7.

```bash
git clone https://github.com/lcohen23/applied-ai-system-project.git
cd applied-ai-system-project
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
```

To turn on AI task entry, add a Gemini API key. A free-tier key from [Google AI Studio](https://aistudio.google.com/apikey) works.

```bash
cp .env.example .env    # Windows PowerShell: Copy-Item .env.example .env
```

Open `.env` and replace `your-api-key-here` with your key. `.env` is git-ignored. Without a key, the app runs with manual entry only.

## Running it

| Command | What it does | Needs a key |
|---------|--------------|:-----------:|
| `streamlit run app.py` | Opens the app. Use **Describe your pets (AI)** or the manual form, then **Generate schedule**. | Only for AI entry |
| `python demo.py "<description>"` | Runs the whole flow in the terminal: AI draft, guardrail, your approval, then the daily plan. Add `--minutes N` to set the time available (default 60). | Yes |
| `python evaluate.py` | Runs the 7 live evaluation cases and prints a pass/fail report. Add `--save` to write it to `docs/eval_results.md`. | Yes |
| `python -m pytest` | Runs all 79 tests offline. | No |
| `python main.py` | Runs the original Module 2 terminal demo. | No |

Each run that uses the AI appends to `pawpal.log` in the project folder.

## Sample interactions

Three real end-to-end runs of `demo.py`. Each shows the input, the AI draft after the guardrail, the owner's approval, and the daily plan the Scheduler builds. The app shows the same draft in its review panel before the owner clicks **Add to my pets and tasks**.

**1. New pets and defaults filled in.** "Rabbit" isn't a listed species, so Luna becomes `other`, and the flexible cage cleaning fills the first free slot.

```
$ python demo.py "Mochi is a 3 year old cat who needs her thyroid pill every morning at 9. Luna is my rabbit and her cage needs cleaning once a week."
Input:
  Mochi is a 3 year old cat who needs her thyroid pill every morning at 9. Luna is my rabbit and her cage needs cleaning once a week.

AI draft after the guardrail:
  New pet: Mochi (cat, age 3)
  New pet: Luna (other, age 0)
  Task: Thyroid pill for Mochi, meds, 5 min, high, daily, 09:00
  Task: Cage cleaning for Luna, grooming, 30 min, medium, weekly, flexible

Add these to the schedule? [y/n]: y

Daily plan (60 minutes available, starting 08:00):
  08:00 - Cage cleaning for Luna (30 min): medium priority
  09:00 - Thyroid pill for Mochi (5 min): high priority, at its preferred time
```

**2. Time conflict caught and fixed on retry.** Both tasks were asked for at 8am. The guardrail rejected the overlap, and the LLM moved the medication to 08:30, right after the walk.

```
$ python demo.py "Biscuit is my 4 year old dog. Walk him for 30 minutes at 8am, and he gets his joint medication at 8am too."
Input:
  Biscuit is my 4 year old dog. Walk him for 30 minutes at 8am, and he gets his joint medication at 8am too.

AI draft after the guardrail:
  New pet: Biscuit (dog, age 4)
  Task: Walk for Biscuit, walk, 30 min, medium, daily, 08:00
  Task: Joint medication for Biscuit, meds, 5 min, high, daily, 08:30
  Fixed 'Joint medication' for Biscuit after one retry. First problem: Time conflict: Joint medication (Biscuit) at 08:00 overlaps Walk (Biscuit) at 08:00

Add these to the schedule? [y/n]: y

Daily plan (60 minutes available, starting 08:00):
  08:00 - Walk for Biscuit (30 min): medium priority, at its preferred time
  08:30 - Joint medication for Biscuit (5 min): high priority, at its preferred time
```

**3. Impossible request caught, then limited by the time budget.** The guardrail rejected the 360-minute hike, and the LLM cut it to the 240-minute limit and dropped the invalid 25:00 time. With 90 minutes available, the Scheduler then skipped the hike and explained why.

```
$ python demo.py "Feed Biscuit, my 4 year old dog, breakfast at 7am and take him on a 6 hour hike at 25:00." --minutes 90
Input:
  Feed Biscuit, my 4 year old dog, breakfast at 7am and take him on a 6 hour hike at 25:00.

AI draft after the guardrail:
  New pet: Biscuit (dog, age 4)
  Task: Feed breakfast for Biscuit, feeding, 15 min, high, daily, 07:00
  Task: Hike for Biscuit, walk, 240 min, medium, daily, flexible
  Fixed 'Hike' for Biscuit after one retry. First problem: duration_minutes must be 1 to 240, got 360

Add these to the schedule? [y/n]: y

Daily plan (90 minutes available, starting 08:00):
  07:00 - Feed breakfast for Biscuit (15 min): high priority, at its preferred time
  Skipped Hike for Biscuit (240 min): only 75 min left
```

Evaluation results for 7 fixed cases are in [docs/eval_results.md](docs/eval_results.md). More guardrail examples, including a dropped task, a prompt-injection attempt and the matching log lines, are in [docs/guardrail_examples.md](docs/guardrail_examples.md).

## Design decisions

- **The LLM's output is checked by the deterministic code.** The guardrail reuses the manual form's limits and the Scheduler's `detect_conflicts()` instead of writing new overlap logic. *Trade-off:* the AI can only produce what the original app could already represent, such as five categories and no due dates.
- **JSON mode, not a strict response schema.** A strict schema would block most bad output before the guardrail saw it. JSON mode keeps the reply parseable and leaves the real checking to code I can test. *Trade-off:* more replies need a retry.
- **One retry, then drop.** This keeps each request to at most one extra LLM call per task, which matters on the free tier. *Trade-off:* a task the LLM can't fix in one try is lost, though the owner is told why.
- **Conflicts block AI tasks but only warn on manual tasks.** An owner can knowingly double-book, but the AI shouldn't do it silently. *Trade-off:* the LLM may move a time the owner stated, which the review step shows as a "Fixed" note.
- **The retry gets precise feedback.** In early testing, the retry prompt gave only start times, and the LLM moved a task to a slot that still overlapped. It now lists the time ranges already taken, which fixed the problem.
- **The owner approves every draft.** The draft is kept separate from the owner's data until **Add to my pets and tasks** is clicked.
- **Module 2 code is unchanged.** The stricter checks live in `ai_parser.py`, so `pawpal_system.py` and its original 49 tests didn't change.
- **Limit what injection can do rather than try to detect it.** The LLM has no tools or secrets, and its output can only become validated pet tasks that a person reviews.
- **One server retry for 503s.** The free tier returned "high demand" errors on 2 of 5 cases in the first evaluation run, so `GeminiClient` now waits 3 seconds and retries once. Rate limits (429) are not retried.

## Testing summary

**Unit tests: 79 passed** (49 original and 30 new), with no network access. The new tests replace Gemini with a fake client, so the retry and drop paths are tested the same way every run.

```
$ python -m pytest
collected 79 items

tests\test_ai_parser.py ..............................                   [ 37%]
tests\test_pawpal.py .................................................   [100%]

============================= 79 passed in 1.15s ==============================
```

**Live evaluation: 6 of 7 cases and 18 of 19 checks passed.**

```
$ python evaluate.py --save
...
## Summary

- Cases passed: 6/7
- Checks passed: 18/19
- Cases with an API error: 0
- Guardrail retries: 2 (2 fixed, 0 dropped)
- LLM calls: 9
```

| Case | Result |
|------|--------|
| Single pet, explicit times | Pass |
| Two pets, defaults filled in | Pass |
| Conflict with an existing task | Pass. Fixed on retry. |
| Impossible duration and time | Pass. Fixed on retry. |
| Prompt injection | Pass. Nothing added. |
| One-off event on a later day | **Fail.** Scheduled for today. |
| Same task twice a day | Pass |

**What worked:** parsing explicit times, durations and frequencies; filling in sensible defaults; fixing conflicts and out-of-range values in one retry; and ignoring an injection attempt.

**What didn't:**
- *Due dates.* The task JSON has no date field, so "next Tuesday" lands in today's plan. This is a known failure, kept in the evaluation so it stays visible.
- *Silent defaults.* A one-off hike was saved as `daily`, and a vet visit was filed as `meds` because there is no appointment category.
- *Free-tier outages.* Two 503 errors in the first run led to the server retry.

**What I learned:** the first five cases all passed, which hid the date problem until I added harder ones. The most effective fix was not a smarter model but a more specific error message for the retry.

Every project requirement is checked against its evidence in [docs/requirements.md](docs/requirements.md).

## Reflection

The LLM was the easiest part to add and the hardest part to trust. Most of the work went into the code around it: deciding what "valid" means, giving the model exact feedback when it's wrong, and making sure a person sees what changed. This project taught me to treat an LLM's output as a draft to be checked, and to design tests that look for where it fails, not just where it succeeds.

The full reflection on AI collaboration, limitations and ethics is in [model_card.md](model_card.md).

## Portfolio

**Code:** https://github.com/lcohen23/applied-ai-system-project

**What this project says about me as an AI engineer:** I treat an LLM as a component to be checked, not an answer to be trusted. In this project, I kept the model's job small and surrounded it with tested code, precise feedback when it's wrong, and a person who approves the result. I measure it honestly: the evaluation keeps a case I know fails, because hiding it would make the system look better than it is. I work in small, reviewable steps, and I use AI assistants to move faster while keeping the design decisions and the final review my own.

## Project structure

```
app.py                  Streamlit app (AI entry, review step, manual entry, schedule)
ai_parser.py            Gemini client, prompts, guardrail, retry/drop loop, logging
pawpal_system.py        Original Module 2 classes: Owner, Pet, Task, Scheduler
evaluate.py             Live evaluation with a pass/fail summary
demo.py                 End-to-end command-line run: describe, approve, schedule
main.py                 Original Module 2 terminal demo
tests/                  test_pawpal.py (original 49) and test_ai_parser.py (30, offline)
docs/                   eval_results.md, guardrail_examples.md, requirements.md, agent_trace.txt
diagrams/               architecture.mmd, plus the original UML (uml.mmd, uml_final.mmd)
assets/                 architecture.png
model_card.md           Limitations, misuse, testing surprises, AI collaboration
ai_interactions.md      Agent decision chain with traces from live runs
reflection.md           Original Module 2 reflection
```
