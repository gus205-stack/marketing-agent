"""
Automatic knowledge base module.

Every document uploaded to the agent is stored here automatically.
When a new document comes in, the KB retrieves the most relevant
past material to enrich insight extraction and drafting.

Uses ChromaDB for semantic search — the more documents you add,
the richer the context the agent can draw from.
"""

import hashlib
import json
import time
from pathlib import Path
from typing import Optional

import chromadb

from config import KB_DIR, KB_RETRIEVAL_TOP_K, KB_CHUNK_SIZE, KB_CHUNK_OVERLAP

KB_PATH = Path(KB_DIR)
VECTOR_DIR = KB_PATH / "vector_store"
METADATA_FILE = KB_PATH / "documents.json"


class KnowledgeBase:
    """
    Automatic, cumulative knowledge base.

    - store(): Save a document. Called automatically after every upload.
    - retrieve(): Get the most relevant past material for a new document.
    - list_documents(): See what's in the KB (for the sidebar indicator).
    - document_count(): Quick count.
    """

    def __init__(self):
        KB_PATH.mkdir(parents=True, exist_ok=True)
        VECTOR_DIR.mkdir(parents=True, exist_ok=True)
        self._client = None
        self._collection = None
        self._metadata = self._load_metadata()

    # ------------------------------------------------------------------
    # ChromaDB setup
    # ------------------------------------------------------------------
    def _get_collection(self):
        if self._collection is None:
            self._client = chromadb.PersistentClient(path=str(VECTOR_DIR))
            self._collection = self._client.get_or_create_collection(
                name="linkedin_kb",
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    # ------------------------------------------------------------------
    # Metadata (lightweight JSON file tracking what's been added)
    # ------------------------------------------------------------------
    def _load_metadata(self) -> list[dict]:
        if METADATA_FILE.exists():
            return json.loads(METADATA_FILE.read_text())
        return []

    def _save_metadata(self):
        METADATA_FILE.write_text(json.dumps(self._metadata, indent=2))

    # ------------------------------------------------------------------
    # Store a document
    # ------------------------------------------------------------------
    def store(self, text: str, source_name: str) -> int:
        """
        Store a document in the knowledge base.

        Called automatically every time a user uploads a document.
        The document is chunked, embedded, and indexed for future retrieval.

        Args:
            text: The full document text.
            source_name: A label for the document (filename or user-provided name).

        Returns:
            Number of chunks indexed.
        """
        # Skip if empty
        if not text.strip():
            return 0

        # Create a unique doc ID based on content hash
        doc_hash = hashlib.sha256(text.encode()).hexdigest()[:12]

        # Check if already stored (avoid duplicates)
        for doc in self._metadata:
            if doc.get("hash") == doc_hash:
                return 0  # Already indexed

        # Chunk the document
        chunks = self._chunk_text(text)
        if not chunks:
            return 0

        collection = self._get_collection()

        ids = []
        documents = []
        metadatas = []

        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_hash}_{i}"
            ids.append(chunk_id)
            documents.append(chunk)
            metadatas.append({
                "source": source_name,
                "doc_hash": doc_hash,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "stored_at": time.strftime("%Y-%m-%d %H:%M"),
            })

        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

        # Track in metadata
        self._metadata.append({
            "source": source_name,
            "hash": doc_hash,
            "chunks": len(chunks),
            "chars": len(text),
            "stored_at": time.strftime("%Y-%m-%d %H:%M"),
        })
        self._save_metadata()

        return len(chunks)

    # ------------------------------------------------------------------
    # Retrieve relevant context
    # ------------------------------------------------------------------
    def retrieve(self, query_text: str, top_k: Optional[int] = None) -> str:
        """
        Retrieve the most relevant past document chunks for a given input.

        Args:
            query_text: The new document or a summary of it. Used as the
                        semantic search query.
            top_k: Number of chunks to retrieve. Defaults to config value.

        Returns:
            A formatted string of relevant past material, ready to inject
            into a prompt. Returns empty string if KB is empty.
        """
        if self.document_count() == 0:
            return ""

        top_k = top_k or KB_RETRIEVAL_TOP_K
        collection = self._get_collection()

        # Use the first ~1000 chars of the query as the search vector
        # (enough to capture the topic without being too noisy)
        search_text = query_text[:1000]

        results = collection.query(
            query_texts=[search_text],
            n_results=min(top_k, collection.count()),
        )

        if not results["documents"] or not results["documents"][0]:
            return ""

        # Format the retrieved chunks
        parts = []
        seen_sources = set()

        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            source = meta.get("source", "unknown")
            chunk_label = f"[{source}]"

            # Add source header on first occurrence
            if source not in seen_sources:
                seen_sources.add(source)

            parts.append(f"--- {chunk_label} ---\n{doc}")

        return "\n\n".join(parts)

    # ------------------------------------------------------------------
    # List & count
    # ------------------------------------------------------------------
    def list_documents(self) -> list[dict]:
        """Return metadata for all stored documents."""
        return list(self._metadata)

    def document_count(self) -> int:
        """Return total number of documents (not chunks) in the KB."""
        return len(self._metadata)

    def chunk_count(self) -> int:
        """Return total number of chunks in the vector store."""
        try:
            return self._get_collection().count()
        except Exception:
            return 0

    # ------------------------------------------------------------------
    # Bulk import
    # ------------------------------------------------------------------
    def bulk_store(self, documents: list[tuple[str, str]]) -> int:
        """
        Store multiple documents at once.

        Args:
            documents: List of (text, source_name) tuples.

        Returns:
            Total number of documents successfully added.
        """
        added = 0
        for text, name in documents:
            chunks = self.store(text, name)
            if chunks > 0:
                added += 1
        return added

    # ------------------------------------------------------------------
    # Chunking
    # ------------------------------------------------------------------
    @staticmethod
    def _chunk_text(text: str) -> list[str]:
        """
        Split text into overlapping chunks, respecting paragraph boundaries.
        """
        paragraphs = text.split("\n\n")
        chunks = []
        current_chunk = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            if (
                len(current_chunk) + len(para) + 2 > KB_CHUNK_SIZE
                and current_chunk
            ):
                chunks.append(current_chunk.strip())
                # Keep overlap
                if KB_CHUNK_OVERLAP > 0:
                    current_chunk = current_chunk[-KB_CHUNK_OVERLAP:] + "\n\n" + para
                else:
                    current_chunk = para
            else:
                current_chunk = (
                    current_chunk + "\n\n" + para if current_chunk else para
                )

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks if chunks else [text.strip()] if text.strip() else []
