from langchain_community.vectorstores import FAISS
from langchain_core.embeddings import Embeddings
from typing import List
import hashlib
import math
import os
import uuid

IS_CLOUD = os.environ.get("RENDER") is not None


class LightweightEmbeddings(Embeddings):
    def __init__(self, dim=384):
        self.dim = dim

    def _embed(self, text: str) -> List[float]:
        vector = [0.0] * self.dim
        for word in text.lower().split():
            idx = int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dim
            vector[idx] += 1.0
        norm = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / norm for x in vector]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed(text)


def get_embeddings():
    # Better quality on localhost, lightweight on Render (512MB RAM limit)
    if not IS_CLOUD:
        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings
            return HuggingFaceEmbeddings(
                model_name="all-MiniLM-L6-v2",
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )
        except Exception:
            pass
    return LightweightEmbeddings()


def create_vectorstore(chunks):
    embeddings = get_embeddings()
    pinecone_key = os.environ.get("PINECONE_API_KEY")

    if pinecone_key:
        try:
            from langchain_pinecone import PineconeVectorStore
            return PineconeVectorStore.from_documents(
                chunks,
                embeddings,
                index_name="practice",
                pinecone_api_key=pinecone_key,
                namespace=str(uuid.uuid4()),  # separate data per upload
            )
        except Exception as e:
            print(f"Pinecone failed: {e}, falling back to FAISS")

    return FAISS.from_documents(chunks, embeddings)