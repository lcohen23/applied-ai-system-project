"""Run AI task entry end to end from the command line: describe, review, then schedule."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

from ai_parser import (
    DraftResult,
    LLMError,
    add_to_owner,
    logger,
    setup_logging,
    tasks_from_description,
    try_create_client,
)
from pawpal_system import Owner, Scheduler


def print_draft(result: DraftResult) -> None:
    """Print the checked draft the way the app's review panel shows it."""
    print("AI draft after the guardrail:")
    for pet in result.pets:
        print(f"  New pet: {pet.name} ({pet.species}, age {pet.age})")
    for task in result.tasks:
        print(
            f"  Task: {task.title} for {task.pet_name}, {task.category}, "
            f"{task.duration_minutes} min, {task.priority}, {task.frequency}, "
            f"{task.preferred_time or 'flexible'}"
        )
    for message in result.fixed + result.dropped:
        print(f"  {message}")
    if not (result.pets or result.tasks or result.fixed or result.dropped):
        print("  Nothing found")


def approve() -> bool:
    """Ask the owner to approve the draft, echoing the answer when input is piped in."""
    answer = input("Add these to the schedule? [y/n]: ")
    if not sys.stdin.isatty():
        print(answer)
    return answer.strip().lower() in ("y", "yes")


def main() -> None:
    """Draft tasks from a description, ask for approval, and print the daily plan."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("description", help="plain-text description of pets and care tasks")
    parser.add_argument(
        "--minutes", type=int, default=60, help="time available today (default 60)"
    )
    args = parser.parse_args()

    load_dotenv(Path(__file__).with_name(".env"))
    setup_logging()
    client = try_create_client()
    if client is None:
        raise SystemExit("Set GEMINI_API_KEY in a .env file to use AI task entry.")

    owner = Owner("Demo owner", args.minutes)
    print(f"Input:\n  {args.description}\n")
    try:
        result = tasks_from_description(client, owner, args.description)
    except (ValueError, LLMError) as error:
        raise SystemExit(f"Error: {error}")
    print_draft(result)
    print()
    if not (result.pets or result.tasks):
        return

    # The human check: nothing is scheduled until the owner approves the draft.
    if not approve():
        logger.info("Owner discarded the draft")
        print("Discarded. Nothing was scheduled.")
        return
    add_to_owner(owner, result)

    scheduler = Scheduler(owner)
    scheduler.generate_plan()
    print(f"\nDaily plan ({args.minutes} minutes available, starting 08:00):")
    for line in scheduler.explain_plan().splitlines():
        print(f"  {line}")


if __name__ == "__main__":
    main()
