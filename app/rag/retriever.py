"""Coordinate policy loading, chunking, indexing and retrieval."""

from pathlib import Path

from app.rag.loader import load_policies
from app.rag.chunker import chunk_policies
from app.rag.embeddings import PolicyEmbedder
from app.rag.vector_store import PolicyVectorStore


class PolicyRetriever:

    def __init__(self, policy_dir="policies"):
        self.policy_dir = Path(policy_dir)

        self.embedder = PolicyEmbedder()

        self.vector_store = PolicyVectorStore(
            embedder=self.embedder
        )

    def build_index(self):
        """Load policies, create chunks and index them."""

        documents = load_policies(self.policy_dir)

        chunks = chunk_policies(documents)

        self.vector_store.index_chunks(chunks)

        return {
            "documents": len(documents),
            "chunks": len(chunks),
            "indexed": self.vector_store.collection.count(),
        }

    def retrieve(self, question: str, top_k: int = 5):
        """Retrieve relevant policy evidence."""

        return self.vector_store.search(
            query=question,
            top_k=top_k,
        )
