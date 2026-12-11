from app.rag.retriever import PolicyRetriever


TEST_CASES = [
    {
        "question": "How many days can I carry over from my annual leave?",
        "expected": [("01_annual_leave_policy", "5")],
    },
    {
        "question": "What happens if my company laptop gets stolen?",
        "expected": [("06_it_equipment_and_security_policy", "2")],
    },
    {
        "question": "How much can I spend on a hotel during domestic travel?",
        "expected": [("04_business_travel_policy", "4")],
    },
    {
        "question": "How long do I have to submit expense claims?",
        "expected": [("05_expense_reimbursement_policy", "2")],
    },
    {
        "question": "What happens if I resign after receiving training sponsorship?",
        "expected": [("07_learning_and_development_policy", "4")],
    },
]


def main():
    retriever = PolicyRetriever()

    total = len(TEST_CASES)
    successful = 0

    for case in TEST_CASES:
        results = retriever.retrieve(
            case["question"],
            top_k=5,
        )

        retrieved = {
            (item["doc_id"], item["section"])
            for item in results
        }

        expected = set(case["expected"])
        passed = expected.issubset(retrieved)

        if passed:
            successful += 1

        print("\n" + "=" * 65)
        print(f"Question: {case['question']}")
        print(f"Expected: {expected}")
        print(f"Retrieved: {retrieved}")
        print(f"Result: {'PASS' if passed else 'FAIL'}")

    print("\n" + "=" * 65)
    print(f"Retrieval Recall@5: {successful}/{total}")
    print(f"Percentage: {successful / total * 100:.2f}%")


if __name__ == "__main__":
    main()
