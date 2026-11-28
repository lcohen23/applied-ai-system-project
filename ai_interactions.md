# AI Interactions Log

## Agentic workflow: intermediate traces

For each description, PawPal+ AI runs a decision chain in `ai_parser.py`:

1. **Draft.** The LLM turns the description into JSON pets and tasks.
2. **Check.** The guardrail validates each task against the app's rules and the Scheduler's `detect_conflicts()`.
3. **Decide.** A passing task is accepted. A failing task is sent back with the exact error and the time ranges already taken.
4. **Fix.** The LLM returns a corrected task, which is checked again. If it still fails, it is dropped with a reason.
5. **Approve.** The owner approves or discards the checked draft before anything is scheduled.

Every step is written to `pawpal.log`. Because that file grows with every run, it is git-ignored. The full trace of two live runs, with each command, its terminal output and every log line it wrote, is committed at **[docs/agent_trace.txt](docs/agent_trace.txt)**. Excerpts are below. LLM replies are condensed to one line, and all other lines are verbatim.

### Trace 1: time conflict resolved on retry

```
$ python demo.py "Biscuit is my 4 year old dog. Walk him for 30 minutes at 8am, and he gets his joint medication at 8am too."
```

| Step | Trace |
|------|-------|
| Draft | `LLM reply: {... "Walk", 30 min, "08:00" ...}, {... "Joint medication", 5 min, "08:00" ...}` |
| Check | `WARNING Guardrail rejected 'Joint medication' for Biscuit: Time conflict: Joint medication (Biscuit) at 08:00 overlaps Walk (Biscuit) at 08:00` |
| Decide | `INFO Retrying 'Joint medication' for Biscuit with the error sent back to the LLM` |
| Fix | `LLM reply: {"pet_name": "Biscuit", "title": "Joint medication", ..., "preferred_time": "08:30"}` |
| Accept | `INFO Fixed 'Joint medication' for Biscuit after one retry. ...` then `INFO Guardrail result: 2 accepted, 1 fixed, 0 dropped` |
| Approve | `INFO Owner approved the draft: 1 pet(s), 2 task(s)` |

**Outcome:** the medication moved to 08:30, right after the 30-minute walk, and the plan has no overlap.

### Trace 2: invalid duration fixed, then limited by the time budget

```
$ python demo.py "Feed Biscuit, my 4 year old dog, breakfast at 7am and take him on a 6 hour hike at 25:00." --minutes 90
```

| Step | Trace |
|------|-------|
| Draft | `LLM reply: {... "Breakfast", 15 min, "07:00" ...}, {... "Hike", "duration_minutes": 360, "preferred_time": "" ...}` |
| Check | `WARNING Guardrail rejected 'Hike' for Biscuit: duration_minutes must be 1 to 240, got 360` |
| Decide | `INFO Retrying 'Hike' for Biscuit with the error sent back to the LLM` |
| Fix | `LLM reply: {"pet_name": "Biscuit", "title": "Hike", ..., "duration_minutes": 240, ..., "preferred_time": "07:15"}` |
| Accept | `INFO Guardrail result: 2 accepted, 1 fixed, 0 dropped` |
| Approve | `INFO Owner approved the draft: 1 pet(s), 2 task(s)` |

**Outcome:** the Scheduler kept Breakfast at 07:00 and skipped the hike with "only 75 min left".

**What the trace reveals:** in its first draft, the LLM blanked the invalid `25:00` by itself. On the retry, it then added a `07:15` start the owner never asked for. The guardrail accepts this because the time is valid. The owner sees it in the review step, but it isn't flagged as a change. This is the "silent defaults" limitation in [model_card.md](model_card.md).
