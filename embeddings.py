from langchain_community.vectorstores import FAISS
from langchain.embeddings.base import Embeddings
from typing import List
import hashlib
import math
import os

IS_CLOUD = os.environ.get("RENDER") is not None

class LightweightEmbeddings(Embeddings):
    def __init__(self, dim=384):
        self.dim = dim

    def _embed(self, text: str) -> List[float]:
        words = text.lower().split()
        vector = [0.0] * self.dim
        for word in words:
            h = int(hashlib.md5(word.encode()).hexdigest(), 16)
            idx = h % self.dim
            vector[idx] += 1.0
        norm = math.sqrt(sum(x*x for x in vector)) or 1.0
        return [x/norm for x in vector]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed(text)

def create_vectorstore(chunks):
    pinecone_key = os.environ.get("PINECONE_API_KEY")
    
    if pinecone_key:
        try:
            from pinecone import Pinecone
            from langchain_pinecone import PineconeVectorStore
            
            pc = Pinecone(api_key=pinecone_key)
            index = pc.Index("practice")
            embeddings = LightweightEmbeddings()
            
            vectorstore = PineconeVectorStore.from_documents(
                chunks,
                embeddings,
                index_name="practice",
                pinecone_api_key=pinecone_key
            )
            print("✅ Using Pinecone!")
            return vectorstore
        except Exception as e:
            print(f"Pinecone failed: {e}, falling back to FAISS")
    
    # Fallback to FAISS
    embeddings = LightweightEmbeddings()
    return FAISS.from_documents(chunks, embeddings)