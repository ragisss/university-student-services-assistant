"""Persistent policy retrieval for the assistant's RAG segment."""

import os
import re
import threading
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


POLICY_DIRECTORY = Path(__file__).resolve().parents[1] / "data" / "policies"
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_SIZE_WORDS = 180
CHUNK_OVERLAP_WORDS = 30


class PolicyRetriever:
    """Index synthetic policy text and return relevant chunks with citations."""

    def __init__(self) -> None:
        self._client = None
        self._collection = None
        self._embedding_model = None
        self._seeded = False
        self._lock = threading.RLock()

    def _get_collection(self):
        if self._collection is None:
            with self._lock:
                if self._collection is None:
                    persist_directory = Path(os.getenv("CHROMA_PATH", "chroma_data"))
                    persist_directory.mkdir(parents=True, exist_ok=True)
                    self._client = chromadb.PersistentClient(path=str(persist_directory))
                    self._collection = self._client.get_or_create_collection(
                        name="university_policy_chunks",
                        metadata={"hnsw:space": "cosine"},
                    )
        return self._collection

    def _get_embedding_model(self):
        if self._embedding_model is None:
            with self._lock:
                if self._embedding_model is None:
                    model_name = os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
                    self._embedding_model = SentenceTransformer(model_name)
        return self._embedding_model

    @staticmethod
    def _split_into_chunks(text: str) -> list[str]:
        words = re.sub(r"\s+", " ", text).strip().split()
        if not words:
            return []
        stride = max(1, CHUNK_SIZE_WORDS - CHUNK_OVERLAP_WORDS)
        return [
            " ".join(words[start : start + CHUNK_SIZE_WORDS])
            for start in range(0, len(words), stride)
            if words[start : start + CHUNK_SIZE_WORDS]
        ]

    def add_document(self, source: str, title: str, text: str) -> int:
        """Chunk and upsert a text document. Reusing a source replaces its chunks."""
        chunks = self._split_into_chunks(text)
        if not chunks:
            return 0

        safe_source = Path(source.replace("\\", "/")).name
        embeddings = self._get_embedding_model().encode(
            chunks,
            normalize_embeddings=True,
        ).tolist()
        collection = self._get_collection()
        collection.delete(where={"source": safe_source})
        collection.upsert(
            ids=[f"{safe_source}:{index}" for index in range(len(chunks))],
            documents=chunks,
            metadatas=[
                {"source": safe_source, "title": title, "chunk": index}
                for index in range(len(chunks))
            ],
            embeddings=embeddings,
        )
        return len(chunks)

    def _ensure_seed_policies(self) -> None:
        with self._lock:
            if self._seeded:
                return
            collection = self._get_collection()
            if collection.count() == 0:
                for policy_file in sorted(POLICY_DIRECTORY.glob("*.md")):
                    title = policy_file.stem.replace("_", " ").title()
                    self.add_document(
                        source=policy_file.name,
                        title=title,
                        text=policy_file.read_text(encoding="utf-8"),
                    )
            self._seeded = True

    def search(self, question: str, top_k: int = 4) -> list[dict[str, str]]:
        """Return passage citations ranked by Chroma similarity."""
        self._ensure_seed_policies()
        collection = self._get_collection()
        count = collection.count()
        if count == 0:
            return []

        query_embedding = self._get_embedding_model().encode(
            [question],
            normalize_embeddings=True,
        ).tolist()
        result = collection.query(
            query_embeddings=query_embedding,
            n_results=min(max(1, top_k), count),
        )

        ids = (result.get("ids") or [[]])[0]
        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        citations = []
        for index, document in enumerate(documents):
            metadata = metadatas[index] or {}
            citations.append(
                {
                    "id": ids[index],
                    "title": metadata.get("title", "University policy"),
                    "source": metadata.get("source", "unknown"),
                    "snippet": document[:700],
                }
            )
        return citations


policy_retriever = PolicyRetriever()
