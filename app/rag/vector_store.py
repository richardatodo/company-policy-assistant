"""Persistent ChromaDB storage for policy embeddings."""

from pathlib import Path

import chromadb

from app.rag.chunker import PolicyChunk
from app.rag.embeddings import PolicyEmbedder


class PolicyVectorStore:

    COLLECTION_NAME = "company_policies"

    def __init__(
        self,
        embedder: PolicyEmbedder,
        persist_directory: str = "storage/chroma",
    ):
        self.embedder = embedder

        Path(persist_directory).mkdir(
            parents=True,
            exist_ok=True,
        )

        self.client = chromadb.PersistentClient(
            path=persist_directory
        )

        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def index_chunks(self, chunks: list[PolicyChunk]) -> None:
        """Embed and store policy chunks."""

        if not chunks:
            raise ValueError("No policy chunks supplied.")

        embeddings = self.embedder.embed_documents(
            [chunk.content for chunk in chunks]
        )

        self.collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            embeddings=embeddings,
            documents=[chunk.content for chunk in chunks],
            metadatas=[
                {
                    "doc_id": chunk.doc_id,
                    "section": chunk.section,
                    "section_title": chunk.section_title,
                    "source": chunk.source,
                }
                for chunk in chunks
            ],
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict]:
        """Retrieve the most semantically relevant chunks."""

        if not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        total = self.collection.count()

        if total == 0:
            return []

        query_embedding = self.embedder.embed_query(query)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, total),
            include=["documents", "metadatas", "distances"],
        )

        retrieved = []

        for index, document in enumerate(results["documents"][0]):
            metadata = results["metadatas"][0][index]

            retrieved.append({
                "content": document,
                "doc_id": metadata["doc_id"],
                "section": metadata["section"],
                "section_title": metadata["section_title"],
                "source": metadata["source"],
                "distance": results["distances"][0][index],
            })

        return retrieved
