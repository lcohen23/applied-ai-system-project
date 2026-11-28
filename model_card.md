# Model Card: PawPal+ AI

## Model details

- **System:** PawPal+ AI natural-language task entry (`ai_parser.py`)
- **Base model:** Google `gemini-3.5-flash-lite` on the free tier, called through `google-genai`
- **Settings:** temperature 0, JSON output mode, no fine-tuning
- **Role:** drafts pets and care tasks from an owner's description. Deterministic code checks every task, and the owner approves the result.

## Intended use

- **For:** pet owners turning a plain-English description of daily care into scheduled tasks they review before saving.
- **Not for:** medical or veterinary decisions, or scheduling without a person reviewing the draft. Durations and priorities the AI fills in are guesses, not care advice.

## Evaluation

- **Unit tests:** 79 of 79 pass offline. 30 new tests cover validation, conflicts, retries, drops and error handling, using a fake LLM wherever a model call is needed.
- **Live evaluation:** 6 of 7 cases and 18 of 19 checks pass. See [docs/eval_results.md](docs/eval_results.md).
- **The one failure:** a one-off event "next Tuesday" was scheduled for today.

## Limitations and biases

- **No due dates.** The task JSON has no date field, so every AI task is due today.
- **Silent defaults.** Missing details get defaults: `daily` frequency, `high` priority for meds and feeding, a "typical" duration. A one-off hike became a daily task. The owner sees the values in the review table, but only guardrail fixes are flagged.
- **Fixed categories.** Five categories and three species. A vet visit was filed as `meds`, and a rabbit becomes `other`. The system fits dogs and cats best.
- **One owner, one task at a time.** Any overlap between timed tasks is treated as a conflict, even across pets. That's wrong for households where two people share the care.
- **Small evaluation.** 7 English-only cases, each run once. Temperature 0 doesn't guarantee identical output: the same input produced "Cage cleaning" in one run and "Clean cage" in the next.
- **Free-tier dependence.** The service can be unavailable (2 of 5 cases hit HTTP 503 in the first run), and Google's free-tier terms allow prompts to be used to improve its products.

## Misuse and prevention

- **Prompt injection.** Text in the description could try to override the instructions. *Prevention:* the description is marked as data only, the reply must be JSON, every task must pass the guardrail, and the owner reviews the draft. The LLM has no tools or secrets to abuse. One injection test passed, but that doesn't prove immunity. A successful injection could still produce odd but valid tasks, which the owner would see before approving.
- **Trusting it for medication timing.** An owner might accept AI-filled durations or moved times without checking. *Prevention:* the review step shows every task and every "Fixed" note before anything is saved, and this card's intended use rules out care advice.
- **Leaking private details or the API key.** *Prevention:* the key stays in a git-ignored `.env` and never goes into a prompt. Owners should leave anything sensitive out of descriptions, since those are sent to Google.
- **Cost and quota abuse.** *Prevention:* descriptions are capped at 2,000 characters, each task gets at most one fix retry, and each call gets at most one server retry.

## What surprised me in testing

- **Passing cases hid a weakness.** The first five cases all passed. The date problem only appeared once I added harder cases. The first version of one case said "this Saturday", which passed only because the test ran on a Saturday.
- **Feedback mattered more than the model.** The first retry moved a conflicting task from 08:00 to 08:05, which still overlapped, because the error listed only start times. Adding the taken time ranges to the retry prompt fixed it.
- **The LLM fixes things nobody asked it to.** For "a 6 hour hike at 25:00", it quietly blanked the invalid time in its first draft. The guardrail only saw the 360-minute duration.
- **Infrastructure failed before the model did.** The first live run's errors were server overloads, not wrong answers.

## AI collaboration

I structured the approach myself. I broke the project into small steps, set the scope and made the design decisions, then used Claude Code as a coding assistant to implement each step. I reviewed and committed every step myself.

- **Design:** for each open decision, such as where validation lives, how to handle conflicts and whether the owner approves drafts, Claude laid out the options and trade-offs, and I chose.
- **Prompting:** Claude drafted the Gemini prompts: the draft prompt with allowed values and defaults, and the fix prompt that sends the error back. I reviewed them, and we revised the fix prompt after live testing.
- **Debugging:** Claude ran the app and evaluation against the live API and read `pawpal.log` to trace failures, such as a medication moved to an overlapping 08:05 and the free tier's 503 errors.

- **Suggestion I accepted:** after a live test dropped a medication task, Claude suggested listing the time ranges already taken in the retry prompt, not just the conflict message. I accepted it because the log showed the exact cause: the LLM couldn't see that Breakfast ran until 08:10. The same input was fixed on the next run.
- **Suggestion I did not accept as written:** Claude's first final architecture diagram had 15 nodes, including every file, test link and log path. It was accurate but hard to read at a glance, which is what the course guidance asked for. I had it cut to 10 nodes and moved the detail into the README's architecture walkthrough.

I also decided against Gemini's strict response-schema mode, which would reject most malformed output before my code saw it. A schema can't express the rules that matter most here, such as existing pet names and time conflicts, so the guardrail was needed anyway. Keeping all validation in one tested place was simpler, at the cost of a few more retries.

## Future improvements

- Add an optional due date to the task JSON and the guardrail, so "next Tuesday" is scheduled correctly.
- Flag values the AI filled in, not just values the guardrail fixed.
- Add an "appointment" category and default one-time phrasing to `once`.
- Run each evaluation case several times to measure consistency, not just a single pass or fail.
- Retry the first draft once if its JSON is unusable, as tasks already are.
