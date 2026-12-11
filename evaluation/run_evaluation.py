"""Evaluate the Company Policy Q&A Assistant against 15 questions."""

import csv
import re
import sys
from pathlib import Path

import httpx
import time


BASE_DIR = Path(__file__).resolve().parent
QUESTIONS_FILE = BASE_DIR / "test_questions.csv"
RESULTS_FILE = BASE_DIR / "results.csv"
API_URL = "http://127.0.0.1:8000/ask"


# Each fact group must have at least one matching phrase.
# Alternatives account for reasonable differences in wording.
ANSWER_KEY = {
    "1": {
        "facts": [
            ["20 working days", "20 days"],
        ],
        "citations": ["01_annual_leave_policy#3"],
    },
    "2": {
        "facts": [
            [
                "5 unused days",
                "5 unused leave days",
                "5 unused annual leave days",
                "up to 5 days",
            ],
            [
                "31 march",
            ],
        ],
        "citations": ["01_annual_leave_policy#5"],
    },
    "3": {
        "facts": [
            [
                "more than 2 consecutive working days",
                "more than two consecutive working days",
                "over 2 consecutive working days",
                "over two consecutive working days",
            ],
        ],
        "citations": ["02_sick_leave_policy#3"],
    },
    "4": {
        "facts": [
            ["tuesday"],
            ["thursday"],
        ],
        "citations": ["03_remote_and_hybrid_work_policy#1"],
    },
    "5": {
        "facts": [
            ["21 days", "21 days before", "21 days in advance"],
            ["international"],
        ],
        "citations": ["04_business_travel_policy#2"],
    },
    "6": {
        "facts": [
            ["30 days", "within 30 days"],
        ],
        "citations": ["05_expense_reimbursement_policy#2"],
    },
    "7": {
        "facts": [
            ["24 hours", "within 24 hours"],
            ["lock and wipe", "lock/wipe", "remotely lock"],
        ],
        "citations": ["06_it_equipment_and_security_policy#2"],
    },
    "8": {
        "facts": [
            ["400,000", "400000"],
        ],
        "citations": ["07_learning_and_development_policy#1"],
    },
    "9": {
        "facts": [
            ["10 working days", "10 days"],
            ["full pay", "fully paid"],
            ["3 months", "three months"],
        ],
        "citations": ["08_parental_leave_policy#2"],
    },
    "10": {
        "facts": [
            ["15,000", "15000"],
            ["compliance"],
            ["5 working days", "five working days"],
            ["returned", "donated", "may be kept"],
        ],
        "citations": ["09_code_of_conduct_gifts_policy#2"],
    },
    "11": {
        "facts": [
            ["70,000", "70000"],
            ["80,000", "80000"],
            ["line manager"],
            ["finance"],
        ],
        "citations": [
            "04_business_travel_policy#4",
            "05_expense_reimbursement_policy#3",
        ],
    },
    "12": {
        "facts": [
            ["150,000", "150000"],
            ["50%"],
            ["basic daily rate", "paid out"],
            ["final salary"],
        ],
        "citations": [
            "07_learning_and_development_policy#4",
            "01_annual_leave_policy#6",
        ],
    },
}

EXPECTED_REFUSALS = {"13", "14", "15"}


def normalize(value: str) -> str:
    """Normalize text for reliable phrase matching."""
    value = value.lower()
    value = re.sub(r"[*_`#]", "", value)
    value = re.sub(r"[^\w\s]", " ", value)
    return " ".join(value.split())


def evaluate_answer(question_id: str, response: dict):
    """Assign an outcome using expected facts and citation coverage."""

    answered = response["answered"]
    answer = normalize(response["answer"])

    citation_values = {
        f"{item['doc_id']}#{item['section']}"
        for item in response.get("citations", [])
    }

    if question_id in EXPECTED_REFUSALS:
        if not answered:
            return "correct_refusal", ""

        return (
            "missed_refusal",
            "The policy documents do not cover this question, "
            "but the assistant generated an answer.",
        )

    if not answered:
        return (
            "wrong_refusal",
            "The policy documents contain relevant information, "
            "but the assistant refused to answer.",
        )

    expected = ANSWER_KEY[question_id]

    matched_facts = []
    missing_facts = []

    for index, alternatives in enumerate(expected["facts"], start=1):
        if any(normalize(term) in answer for term in alternatives):
            matched_facts.append(index)
        else:
            missing_facts.append(index)

    missing_citations = [
        citation
        for citation in expected["citations"]
        if citation not in citation_values
    ]

    all_facts_present = not missing_facts
    all_citations_present = not missing_citations

    if all_facts_present and all_citations_present:
        return "correct", ""

    if matched_facts:
        problems = []

        if missing_facts:
            problems.append(
                f"Missing expected fact groups: {missing_facts}"
            )

        if missing_citations:
            problems.append(
                f"Missing citations: {missing_citations}"
            )

        return "partially_correct", "; ".join(problems)

    return (
        "incorrect",
        "The answer did not contain the expected key facts. "
        f"Missing fact groups: {missing_facts}. "
        f"Missing citations: {missing_citations}.",
    )

def call_api_with_retry(client, question, max_attempts=3):
    """Retry temporary API failures with exponential backoff."""

    for attempt in range(1, max_attempts + 1):
        try:
            response = client.post(
                API_URL,
                json={"question": question},
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 500:
                raise

            if attempt == max_attempts:
                raise

            delay = 3 * (2 ** (attempt - 1))
            print(
                f"  API returned HTTP 500. "
                f"Retrying in {delay} seconds "
                f"({attempt}/{max_attempts})..."
            )
            time.sleep(delay)

    raise RuntimeError("API retry attempts exhausted.")


def main():
    fieldnames = [
    "id",
    "question",
    "answered",
    "answer",
    "citations",
    "outcome",
    "notes",
    ]

    if not QUESTIONS_FILE.exists():
        print(f"Question file not found: {QUESTIONS_FILE}")
        sys.exit(1)

    results = []

    with QUESTIONS_FILE.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        questions = list(csv.DictReader(file))

    print(f"Starting evaluation of {len(questions)} questions...\n")

    try:
        with httpx.Client(timeout=60.0) as client:
            for item in questions:
                question_id = item["id"]
                question = item["question"]

                print(f"Evaluating question {question_id}...")

                data = call_api_with_retry(client, question)

                outcome, notes = evaluate_answer(
                    question_id,
                    data,
                )

                citations = ";".join(
                    f"{citation['doc_id']}#{citation['section']}"
                    for citation in data.get("citations", [])
                )

                results.append({
                    "id": question_id,
                    "question": question,
                    "answered": str(data["answered"]).lower(),
                    "answer": data["answer"],
                    "citations": citations,
                    "outcome": outcome,
                    "notes": notes,
                })

                # Save progress after every successful question.
                with RESULTS_FILE.open(
                    "w", encoding="utf-8", newline=""
                ) as file:
                    writer = csv.DictWriter(file, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(results)

                print(f"  Outcome: {outcome}\n")

    except httpx.HTTPError as exc:
        print(f"\nAPI request failed: {exc}")
        print("No complete evaluation file was generated.")
        sys.exit(1)

    fieldnames = [
        "id",
        "question",
        "answered",
        "answer",
        "citations",
        "outcome",
        "notes",
    ]

    with RESULTS_FILE.open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    counts = {}

    for result in results:
        outcome = result["outcome"]
        counts[outcome] = counts.get(outcome, 0) + 1

    correct_answers = counts.get("correct", 0)
    correct_refusals = counts.get("correct_refusal", 0)
    failures = len(results) - correct_answers - correct_refusals

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total questions: {len(results)}")
    print(f"Correct answers: {correct_answers}")
    print(f"Correct refusals: {correct_refusals}")
    print(f"Failures: {failures}")
    print("\nOutcome breakdown:")

    for outcome, count in sorted(counts.items()):
        print(f"  {outcome}: {count}")

    print(f"\nResults saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
