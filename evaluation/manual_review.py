"""Interactive manual review of Company Policy Q&A evaluation results."""

import csv
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
RESULTS_FILE = BASE_DIR / "results.csv"
PROGRESS_FILE = BASE_DIR / "manual_review_progress.csv"

FIELDNAMES = [
    "id",
    "question",
    "answered",
    "answer",
    "citations",
    "outcome",
    "notes",
]

PROGRESS_FIELDS = [
    "id",
    "question",
    "answer",
    "citations",
    "outcome",
    "notes",
]

OUTCOMES = {
    "1": "correct",
    "2": "partially_correct",
    "3": "incorrect",
    "4": "correct_refusal",
    "5": "wrong_refusal",
    "6": "missed_refusal",
}


def load_csv(path: Path) -> list[dict]:
    """Read CSV records."""
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def save_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    """Write CSV records."""
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def load_progress(results: list[dict]) -> dict:
    """Load saved judgements that still match the current API responses."""
    if not PROGRESS_FILE.exists():
        return {}

    saved_rows = load_csv(PROGRESS_FILE)
    current_by_id = {row["id"]: row for row in results}

    progress = {}

    for saved in saved_rows:
        question_id = saved["id"]
        current = current_by_id.get(question_id)

        if current is None:
            continue

        # Do not reuse a judgement if the underlying API response changed.
        same_response = (
            saved["question"] == current["question"]
            and saved["answer"] == current["answer"]
            and saved["citations"] == current["citations"]
        )

        if same_response and saved["outcome"] in OUTCOMES.values():
            progress[question_id] = {
                "outcome": saved["outcome"],
                "notes": saved["notes"],
            }

    return progress


def save_progress(results: list[dict], progress: dict) -> None:
    """Save manual judgements after every reviewed question."""
    rows = []

    for result in results:
        question_id = result["id"]

        if question_id not in progress:
            continue

        rows.append({
            "id": question_id,
            "question": result["question"],
            "answer": result["answer"],
            "citations": result["citations"],
            "outcome": progress[question_id]["outcome"],
            "notes": progress[question_id]["notes"],
        })

    save_csv(PROGRESS_FILE, rows, PROGRESS_FIELDS)


def display_result(result: dict, index: int, total: int) -> None:
    """Display one API response for manual inspection."""
    print("\n" + "=" * 75)
    print(f"QUESTION {index}/{total} — ID {result['id']}")
    print("=" * 75)

    print(f"\nQuestion:\n{result['question']}")
    print(f"\nAnswered: {result['answered']}")
    print(f"\nAPI answer:\n{result['answer']}")

    print("\nCitations:")
    if result["citations"].strip():
        for citation in result["citations"].split(";"):
            print(f"  - {citation}")
    else:
        print("  None")

    print("\nReview the answer against the original policy documents.")
    print("Check correctness, completeness, factual support and citations.")


def collect_judgement() -> tuple[str, str] | None:
    """Collect an outcome and notes from the reviewer."""
    print(
        """
Your judgement:
  1. correct
  2. partially_correct
  3. incorrect
  4. correct_refusal
  5. wrong_refusal
  6. missed_refusal

Commands:
  s = Skip this question for now
  q = Save progress and quit
"""
    )

    while True:
        choice = input("Enter judgement (1-6, s, q): ").strip().lower()

        if choice == "s":
            return None

        if choice == "q":
            raise KeyboardInterrupt

        if choice not in OUTCOMES:
            print("Invalid choice. Enter a number from 1 to 6, s or q.")
            continue

        outcome = OUTCOMES[choice]

        if outcome in {"correct", "correct_refusal"}:
            return outcome, ""

        while True:
            notes = input("Explain what went wrong: ").strip()

            if notes:
                return outcome, notes

            print("Notes are required for this outcome.")


def update_final_results(results: list[dict], progress: dict) -> None:
    """Apply completed manual judgements to the original results CSV."""
    for result in results:
        judgement = progress.get(result["id"])

        if judgement is None:
            continue

        result["outcome"] = judgement["outcome"]
        result["notes"] = judgement["notes"]

    save_csv(RESULTS_FILE, results, FIELDNAMES)


def print_summary(results: list[dict]) -> None:
    """Display final manually reviewed counts."""
    counts = {}

    for result in results:
        outcome = result["outcome"]
        counts[outcome] = counts.get(outcome, 0) + 1

    correct_answers = counts.get("correct", 0)
    correct_refusals = counts.get("correct_refusal", 0)
    failures = len(results) - correct_answers - correct_refusals

    print("\n" + "=" * 55)
    print("MANUAL EVALUATION SUMMARY")
    print("=" * 55)
    print(f"Total questions: {len(results)}")
    print(f"Correct answers: {correct_answers}")
    print(f"Correct refusals: {correct_refusals}")
    print(f"Failures: {failures}")

    print("\nOutcome breakdown:")
    for outcome, count in sorted(counts.items()):
        print(f"  {outcome}: {count}")

    print(f"\nFinal results saved to: {RESULTS_FILE}")


def main() -> None:
    if not RESULTS_FILE.exists():
        print(f"Results file not found: {RESULTS_FILE}")
        print("Run evaluation/run_evaluation.py first.")
        sys.exit(1)

    results = load_csv(RESULTS_FILE)

    if len(results) != 15:
        print(
            f"Expected exactly 15 questions, but found {len(results)}. "
            "Check results.csv before continuing."
        )
        sys.exit(1)

    for row in results:
        missing = set(FIELDNAMES) - set(row.keys())
        if missing:
            print(f"Missing CSV columns: {sorted(missing)}")
            sys.exit(1)

    progress = load_progress(results)

    print("=" * 75)
    print("COMPANY POLICY Q&A — MANUAL EVALUATION")
    print("=" * 75)
    print(f"Questions loaded: {len(results)}")
    print(f"Previously reviewed: {len(progress)}")
    print(f"Remaining: {len(results) - len(progress)}")
    print("\nYour judgement will determine the final outcome column.")
    print("Progress is saved after every reviewed question.")

    try:
        for index, result in enumerate(results, start=1):
            question_id = result["id"]

            if question_id in progress:
                continue

            display_result(result, index, len(results))

            judgement = collect_judgement()

            if judgement is None:
                print("Skipped. You can review this question later.")
                continue

            outcome, notes = judgement

            progress[question_id] = {
                "outcome": outcome,
                "notes": notes,
            }

            save_progress(results, progress)

            print(f"\nSaved judgement: {outcome}")

    except KeyboardInterrupt:
        save_progress(results, progress)
        print("\nReview interrupted. Your progress has been saved.")
        print(f"Progress file: {PROGRESS_FILE}")
        return

    pending = [
        row["id"]
        for row in results
        if row["id"] not in progress
    ]

    if pending:
        print(f"\nQuestions still awaiting review: {', '.join(pending)}")
        print("Run this script again to continue.")
        return

    update_final_results(results, progress)
    print_summary(results)

    print(
        "\nManual review is complete. "
        "The original API answers and citations were preserved."
    )


if __name__ == "__main__":
    main()
