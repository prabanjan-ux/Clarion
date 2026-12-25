# backend/services/repository_index_service.py
from typing import List

from parsers.parser_factory import ParserFactory
from models.symbol import Symbol
from models.code_chunk import CodeChunk
from models.embedding_document import EmbeddingDocument

from services.repo_scanner import scan_repository
from extractors.universal_extractor import UniversalExtractor

from builders.chunk_builder import ChunkBuilder
from services.context_service import ContextService

from services.embedding_service import EmbeddingService
from services.faiss_service import FAISSService


class RepositoryIndexService:

    def __init__(self):
        self.parser_factory = ParserFactory()
        self.extractor = UniversalExtractor()
        self.chunk_builder = ChunkBuilder()
        self.context_service = ContextService()

        self.embedding_service = EmbeddingService()
        self.faiss_service = FAISSService()
        # BM25 is no longer built/saved at index time -- it's rebuilt
        # in-memory at query time from local storage, see repository_qa_service.py

    def index_repository(self, repository_path: str, repository_id: int) -> None:

        print("=" * 60)
        print("Scanning repository...")
        print("=" * 60)

        files = scan_repository(repository_path)
        print(f"Discovered {len(files)} source files.")

        all_symbols: List[Symbol] = []
        all_chunks: List[CodeChunk] = []
        all_documents: List[EmbeddingDocument] = []

        print("\nParsing repository...\n")

        for file_metadata in files:
            chunks = []
            try:
                parser = self.parser_factory.get_parser(file_metadata.language)
                parsed_file = parser.parse(file_metadata)
                symbols = self.extractor.extract(parsed_file)
                chunks = self.chunk_builder.build_many(symbols)

                if getattr(parsed_file.root, "has_error", False) and not chunks:
                    chunks = self.chunk_builder.build_fallback_chunks(file_metadata)

                documents = [
                    self.context_service.build_context(chunk) for chunk in chunks
                ]

                all_symbols.extend(symbols)
                all_chunks.extend(chunks)
                all_documents.extend(documents)

                print(
                    f"[✓] {file_metadata.relative_path}"
                    f" | Symbols: {len(symbols)}"
                    f" | Chunks: {len(chunks)}"
                )

            except Exception as e:
                print(f"[✗] Failed : {file_metadata.relative_path}")
                print(e)
                chunks = self.chunk_builder.build_fallback_chunks(file_metadata)
                documents = [
                    self.context_service.build_context(chunk) for chunk in chunks
                ]
                all_chunks.extend(chunks)
                all_documents.extend(documents)

            if not chunks:
                chunks = self.chunk_builder.build_fallback_chunks(file_metadata)
                documents = [
                    self.context_service.build_context(chunk) for chunk in chunks
                ]
                all_chunks.extend(chunks)
                all_documents.extend(documents)

        if not all_documents:
            print("\n[!] No documents extracted. Indexing aborted.")
            return

        print("\nGenerating embeddings...")
        embeddings = self.embedding_service.generate_embeddings(all_documents)
        print("Embeddings generated.")

        print("\nWriting chunks + embeddings to local storage...")
        self.faiss_service.index(repository_id, all_documents, embeddings)
        print("Done.")

        print("\n" + "=" * 60)
        print("Repository indexing completed successfully.")
        print("=" * 60)
        print(f"Repository ID : {repository_id}")
        print(f"Files         : {len(files)}")
        print(f"Symbols       : {len(all_symbols)}")
        print(f"Chunks        : {len(all_chunks)}")
        print(f"Documents     : {len(all_documents)}")
        print("=" * 60)