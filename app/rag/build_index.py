
"""Build the searchable company policy knowledge base."""

from app.rag.retriever import PolicyRetriever


def main():
    retriever = PolicyRetriever()

    result = retriever.build_index()

    print("\nPolicy indexing completed.")
    print(f"Documents loaded: {result['documents']}")
    print(f"Chunks created:   {result['chunks']}")
    print(f"Chunks indexed:   {result['indexed']}")


if __name__ == "__main__":
    main()
