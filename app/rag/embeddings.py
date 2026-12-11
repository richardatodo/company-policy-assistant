"""Generate semantic embeddings for company policy documents."""

from sentence_transformers import SentenceTransformer


class PolicyEmbedder:
    """Encode policy text and questions into vector representations."""

    MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

    def __init__(self):
        self.model = SentenceTransformer(self.MODEL_NAME)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate normalized embeddings for document chunks."""
        vectors = self.model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return vectors.tolist()

    def embed_query(self, question: str) -> list[float]:
        """Generate an embedding for a user question."""
        vector = self.model.encode(
            question,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return vector.tolist()
