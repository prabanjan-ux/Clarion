# backend/services/faiss_service.py
"""
faiss_service.py

Deprecated name, kept only so existing imports
(`from services.faiss_service import FAISSService`) keep
working without touching repository_index_service.py /
repository_qa_service.py. The real implementation now lives in
vector_store_service.py -- update your imports there when convenient
and delete this file.
"""
from services.vector_store_service import VectorStoreService as FAISSService  # noqa: F401