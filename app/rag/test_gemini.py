"""Manual Gemini integration test."""

from app.rag.generator import GeminiGenerator


def main():
    generator = GeminiGenerator()

    question = (
        "How many unused annual leave days "
        "can an employee carry over?"
    )

    evidence = [
        {
            "doc_id": "01_annual_leave_policy",
            "section": "5",
            "section_title": "Carrying over leave",
            "content": (
                "Up to 5 unused days may be carried over "
                "into the next calendar year. "
                "Carried-over days must be used by 31 March."
            ),
            "source": "01_annual_leave_policy.md",
        }
    ]

    response = generator.generate(
        question=question,
        evidence=evidence,
    )

    print("\nGemini response")
    print("--------------------------")
    print("Answered:", response.answered)
    print("Answer:", response.answer)
    print("Citations:")

    for citation in response.citations:
        print(citation.model_dump())


if __name__ == "__main__":
    main()