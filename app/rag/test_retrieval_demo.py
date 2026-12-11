"""Manually inspect semantic retrieval results."""

from app.rag.retriever import PolicyRetriever


def main():
    retriever = PolicyRetriever()

    questions = [
        "How many days can I carry over from my annual leave?",
        "What happens if my company laptop gets stolen?",
        "How much can I spend on a hotel during domestic travel?",
        "How long do I have to submit expense claims?",
        "What happens if I resign after receiving training sponsorship?",
    ]

    for question in questions:
        print("\n" + "=" * 70)
        print(f"QUESTION: {question}")

        results = retriever.retrieve(question, top_k=5)

        for rank, result in enumerate(results, start=1):
            print(f"\nRank: {rank}")
            print(f"Document: {result['doc_id']}")
            print(f"Section: {result['section']}")
            print(f"Distance: {result['distance']:.4f}")
            print(f"Content: {result['content']}")


if __name__ == "__main__":
    main()
