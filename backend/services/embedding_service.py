from typing import List

from sentence_transformers import SentenceTransformer

from models.embedding_document import EmbeddingDocument

class EmbeddingService:

    def __init__(self):
        self.model = None

    def _get_model(self):
        if self.model is None:
            self.model = SentenceTransformer("BAAI/bge-small-en-v1.5")
        return self.model

    def generate_embedding(self,document:EmbeddingDocument)->List[float]:
        embedding=self._get_model().encode(document.text,normalize_embeddings=True,convert_to_numpy=True)

        return embedding.tolist()

    def generate_embeddings(self,documents:List[EmbeddingDocument])->List[List[float]]:
        texts = [document.text for document in documents]
        embeddings = self._get_model().encode(texts,normalize_embeddings=True,convert_to_numpy=True)

        return embeddings.tolist()

    def generate_embedding_from_text(self,text: str) -> list[float]:

        embedding = self._get_model().encode(text,normalize_embeddings=True,convert_to_numpy=True)

        return embedding.tolist()