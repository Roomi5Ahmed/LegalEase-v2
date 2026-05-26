import traceback

import chromadb
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer

from app.config import settings


class RAGService:
    def __init__(self):
        self._chroma_client = None
        self._embedding_model = None
        self._splitter = None

    @property
    def chroma_client(self):
        if self._chroma_client is None:
            if settings.chroma_mode == "embedded":
                self._chroma_client = chromadb.PersistentClient(
                    path=settings.chroma_path,
                )
            else:
                self._chroma_client = chromadb.HttpClient(
                    host=settings.chroma_host,
                    port=settings.chroma_port,
                )
        return self._chroma_client

    @property
    def embedding_model(self):
        if self._embedding_model is None:
            print("Loading sentence-transformers model (this may take a minute on first run)...")
            self._embedding_model = SentenceTransformer(settings.embedding_model)
            print("Model loaded successfully.")
        return self._embedding_model

    @property
    def splitter(self):
        if self._splitter is None:
            self._splitter = RecursiveCharacterTextSplitter(
                chunk_size=settings.chunk_size,
                chunk_overlap=settings.chunk_overlap,
            )
        return self._splitter

    def _embed_fn(self, texts: list[str]) -> list[list[float]]:
        embeddings = self.embedding_model.encode(texts, show_progress_bar=False)
        return embeddings.tolist()

    def index_document(self, session_id: str, document_text: str) -> bool:
        try:
            collection_name = f"session_{session_id}"
            collection = self.chroma_client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"},
            )

            chunks = self.splitter.split_text(document_text)

            if not chunks:
                return False

            embeddings = self._embed_fn(chunks)
            ids = [f"chunk_{i}" for i in range(len(chunks))]

            collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=chunks,
                metadatas=[{"index": i, "session_id": session_id} for i in range(len(chunks))],
            )

            return True
        except Exception as e:
            print(f"RAG Indexing Error for {session_id}: {e}")
            traceback.print_exc()
            return False

    def query(self, session_id: str, question: str, top_k: int = 5) -> list[dict]:
        try:
            collection_name = f"session_{session_id}"
            collection = self.chroma_client.get_collection(name=collection_name)

            query_embedding = self._embed_fn([question])[0]

            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
            )

            sources = []
            if results["documents"] and results["documents"][0]:
                for i, doc in enumerate(results["documents"][0]):
                    sources.append({
                        "chunk_index": results["metadatas"][0][i].get("index", i),
                        "text": doc,
                        "distance": results["distances"][0][i] if results["distances"] else None,
                    })

            return sources
        except Exception:
            return []

    def delete_session(self, session_id: str):
        try:
            collection_name = f"session_{session_id}"
            self.chroma_client.delete_collection(name=collection_name)
        except Exception:
            pass


rag_service = RAGService()
