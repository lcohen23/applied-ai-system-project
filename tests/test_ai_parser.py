import json
import logging
from datetime import date

import pytest
from google.genai import errors

import ai_parser
from ai_parser import (
    LLMError,
    add_to_owner,
    build_task,
    find_conflicts,
    tasks_from_description,
)
from pawpal_system import Owner, Pet, Task

# Tests use fixed dates and a fake LLM, so they run offline and give the same result.
TODAY = date(2026, 11, 2)


class FakeClient:
    """Stands in for GeminiClient, returning queued replies and recording prompts."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, str) else json.dumps(reply)


def task_data(title="Walk", pet_name="Biscuit", **fields):
    data = {
        "pet_name": pet_name,
        "title": title,
        "category": "walk",
        "duration_minutes": 20,
        "priority": "high",
        "frequency": "daily",
        "preferred_time": "",
    }
    data.update(fields)
    return data


def draft(*tasks, pets=()):
    return {"pets": list(pets), "tasks": list(tasks)}


def make_owner():
    owner = Owner("Jordan", 120)
    owner.add_pet(Pet("Biscuit", "dog", 4))
    return owner


def test_valid_draft_is_accepted_without_a_retry():
    client = FakeClient(draft(task_data(), task_data("Dinner", category="feeding")))
    result = tasks_from_description(client, make_owner(), "Walk and feed Biscuit")
    assert [task.title for task in result.tasks] == ["Walk", "Dinner"]
    assert result.fixed == [] and result.dropped == []
    assert len(client.prompts) == 1


def test_new_pet_is_created_and_existing_pet_is_not_duplicated():
    pets = [{"name": "Mochi", "species": "cat", "age": 3}, {"name": "Biscuit"}]
    client = FakeClient(draft(task_data("Meds", "Mochi", category="meds"), pets=pets))
    result = tasks_from_description(client, make_owner(), "Mochi needs meds")
    assert [pet.name for pet in result.pets] == ["Mochi"]
    assert result.tasks[0].pet_name == "Mochi"


def test_unknown_species_and_bad_age_get_defaults():
    pets = [{"name": "Kiwi", "species": "parrot", "age": -2}]
    result = tasks_from_description(FakeClient(draft(pets=pets)), make_owner(), "Kiwi")
    assert (result.pets[0].species, result.pets[0].age) == ("other", 0)


def test_invalid_task_is_fixed_after_one_retry():
    client = FakeClient(draft(task_data(duration_minutes=0)), task_data(duration_minutes=20))
    result = tasks_from_description(client, make_owner(), "Walk Biscuit")
    assert result.tasks[0].duration_minutes == 20
    assert len(result.fixed) == 1 and result.dropped == []
    assert "duration_minutes must be 1 to 240" in client.prompts[1]


def test_task_still_invalid_after_retry_is_dropped():
    client = FakeClient(draft(task_data(category="nap")), task_data(category="sleep"))
    result = tasks_from_description(client, make_owner(), "Biscuit naps")
    assert result.tasks == []
    assert "Dropped 'Walk' for Biscuit" in result.dropped[0]
    assert len(client.prompts) == 2


def test_retry_reply_that_is_not_json_drops_the_task():
    client = FakeClient(draft(task_data(priority="urgent")), "sorry, I can't")
    result = tasks_from_description(client, make_owner(), "Walk Biscuit")
    assert result.tasks == []
    assert "not valid JSON" in result.dropped[0]


def test_retry_api_error_drops_the_task():
    client = FakeClient(draft(task_data(priority="urgent")), LLMError("rate limit"))
    result = tasks_from_description(client, make_owner(), "Walk Biscuit")
    assert result.dropped == ["Dropped 'Walk' for Biscuit: rate limit"]


def test_task_for_unknown_pet_is_sent_back_with_known_names():
    client = FakeClient(draft(task_data(pet_name="biscuit")), task_data())
    result = tasks_from_description(client, make_owner(), "Walk biscuit")
    assert result.tasks[0].pet_name == "Biscuit"
    assert "pet_name must be one of: Biscuit" in client.prompts[1]


def test_conflict_with_existing_task_is_retried_at_a_new_time():
    owner = make_owner()
    owner.pets[0].add_task(Task("Meds", "meds", 10, "high", preferred_time="09:00"))
    client = FakeClient(
        draft(task_data(preferred_time="09:05")), task_data(preferred_time="09:10")
    )
    result = tasks_from_description(client, owner, "Walk Biscuit at 9")
    assert result.tasks[0].preferred_time == "09:10"
    assert "Time conflict: Meds (Biscuit) at 09:00 overlaps Walk" in client.prompts[1]
    # The retry prompt gives end times, so the LLM can pick a slot that truly fits.
    assert "taken times (start-end): 09:00-09:10 Meds (Biscuit)" in client.prompts[1]


def test_conflict_between_two_drafted_tasks_retries_the_second():
    client = FakeClient(
        draft(task_data(preferred_time="09:00"), task_data("Brush", preferred_time="09:00")),
        task_data("Brush", preferred_time="09:20"),
    )
    result = tasks_from_description(client, make_owner(), "Walk and brush Biscuit at 9")
    assert [task.preferred_time for task in result.tasks] == ["09:00", "09:20"]


def test_conflict_that_is_not_fixed_drops_the_task():
    owner = make_owner()
    owner.pets[0].add_task(Task("Meds", "meds", 10, "high", preferred_time="09:00"))
    same_time = task_data(preferred_time="09:00")
    client = FakeClient(draft(same_time), same_time)
    result = tasks_from_description(client, owner, "Walk Biscuit at 9")
    assert result.tasks == []
    assert "Time conflict" in result.dropped[0]


def test_flexible_tasks_and_completed_tasks_never_conflict():
    done = Task("Old walk", "walk", 30, "high", preferred_time="09:00", due_date=TODAY)
    done.mark_complete()
    timed = Task("Walk", "walk", 30, "high", preferred_time="09:00", due_date=TODAY)
    flexible = Task("Brush", "grooming", 30, "low", due_date=TODAY)
    assert find_conflicts(flexible, [timed]) == []
    assert find_conflicts(timed, [flexible, done]) == []


@pytest.mark.parametrize(
    "fields, message",
    [
        ({"title": "  "}, "title must be a non-empty string"),
        ({"category": "nap"}, "category must be one of"),
        ({"duration_minutes": True}, "must be a whole number"),
        ({"duration_minutes": "20"}, "must be a whole number"),
        ({"duration_minutes": 300}, "must be 1 to 240"),
        ({"priority": "urgent"}, "Unknown priority"),
        ({"frequency": "monthly"}, "Unknown frequency"),
        ({"preferred_time": "9am"}, "Invalid time"),
        ({"preferred_time": 900}, "preferred_time must be a string"),
    ],
)
def test_build_task_rejects_values_the_app_would_reject(fields, message):
    with pytest.raises(ValueError, match=message):
        build_task(task_data(**fields), ["Biscuit"])


def test_build_task_rejects_non_object():
    with pytest.raises(ValueError, match="must be a JSON object"):
        build_task(["Walk"], ["Biscuit"])


def test_empty_or_too_long_description_is_rejected_before_calling_the_llm():
    client = FakeClient()
    with pytest.raises(ValueError, match="Describe your pets"):
        tasks_from_description(client, make_owner(), "   ")
    with pytest.raises(ValueError, match="under 2000 characters"):
        tasks_from_description(client, make_owner(), "x" * 2001)
    assert client.prompts == []


def test_draft_that_is_not_json_raises_llm_error():
    with pytest.raises(LLMError, match="not valid JSON"):
        tasks_from_description(FakeClient("not json"), make_owner(), "Walk Biscuit")


def test_draft_does_not_change_owner_until_added():
    owner = make_owner()
    pets = [{"name": "Mochi", "species": "cat", "age": 3}]
    meds = task_data("Meds", "Mochi", category="meds")
    client = FakeClient(draft(task_data(), meds, pets=pets))
    result = tasks_from_description(client, owner, "Walk Biscuit, Mochi needs meds")
    assert len(owner.pets) == 1 and owner.get_all_tasks() == []

    add_to_owner(owner, result)
    assert [pet.name for pet in owner.pets] == ["Biscuit", "Mochi"]
    assert [(task.title, task.pet_name) for task in owner.get_all_tasks()] == [
        ("Walk", "Biscuit"),
        ("Meds", "Mochi"),
    ]


def test_guardrail_logs_rejections_retries_and_drops(caplog):
    client = FakeClient(draft(task_data(category="nap")), task_data(category="nap"))
    with caplog.at_level(logging.INFO, logger="pawpal.ai"):
        tasks_from_description(client, make_owner(), "Biscuit naps")
    assert "Guardrail rejected 'Walk' for Biscuit" in caplog.text
    assert "Retrying 'Walk' for Biscuit" in caplog.text
    assert "Dropped 'Walk' for Biscuit" in caplog.text


def test_missing_api_key_disables_ai_entry(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert ai_parser.try_create_client() is None


def api_error(kind, code):
    return kind(code, {"error": {"code": code, "message": "busy", "status": "UNAVAILABLE"}})


def make_gemini(monkeypatch, *outcomes):
    """Build a real GeminiClient whose network call returns or raises queued outcomes."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(ai_parser.time, "sleep", lambda seconds: None)
    client = ai_parser.GeminiClient()
    queue = list(outcomes)

    def send(prompt):
        outcome = queue.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    client.send = send
    return client


def test_server_error_is_retried_once(monkeypatch):
    client = make_gemini(monkeypatch, api_error(errors.ServerError, 503), "{}")
    assert client.generate("hi") == "{}"


def test_second_server_error_raises_llm_error(monkeypatch):
    busy = api_error(errors.ServerError, 503)
    client = make_gemini(monkeypatch, busy, busy)
    with pytest.raises(LLMError, match=r"Gemini request failed \(503\)"):
        client.generate("hi")


def test_rate_limit_is_not_retried(monkeypatch):
    client = make_gemini(monkeypatch, api_error(errors.ClientError, 429), "{}")
    with pytest.raises(LLMError, match="rate limit"):
        client.generate("hi")
