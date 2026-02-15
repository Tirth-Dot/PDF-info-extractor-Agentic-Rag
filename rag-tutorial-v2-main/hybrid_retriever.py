"""
Hybrid Retriever - Combines semantic search (Chroma vector similarity)
with keyword search (BM25) using Reciprocal Rank Fusion (RRF).

This ensures the system finds relevant data by:
- Semantic meaning (helps with paraphrased queries)
- Exact keywords (critical for company names, financial terms, numbers)
"""

import logging
from typing import List, Tuple, Optional
from langchain_core.documents import Document
from langchain_chroma import Chroma
from rank_bm25 import BM25Okapi

from get_embedding_function import get_embedding_function

logger = logging.getLogger(__name__)

CHROMA_PATH = "chroma"


class HybridRetriever:
    """
    Hybrid retrieval combining Chroma (semantic) + BM25 (keyword).
    Uses Reciprocal Rank Fusion to merge results.
    """

    def __init__(self, chroma_path: str = CHROMA_PATH, k: int = 8):
        """
        Args:
            chroma_path: Path to Chroma database directory.
            k: Number of final results to return.
        """
        self.chroma_path = chroma_path
        self.k = k
        self.db = None
        self._bm25 = None
        self._bm25_docs = None
        self._bm25_corpus = None

    def _ensure_db(self):
        """Lazy-load the Chroma database."""
        if self.db is None:
            embedding_function = get_embedding_function()
            self.db = Chroma(
                persist_directory=self.chroma_path,
                embedding_function=embedding_function,
            )

    def _build_bm25_index(self):
        """Build BM25 index from all documents in Chroma."""
        if self._bm25 is not None:
            return

        self._ensure_db()

        # Fetch all documents from Chroma
        all_data = self.db.get(include=["documents", "metadatas"])
        documents = all_data.get("documents", [])
        metadatas = all_data.get("metadatas", [])
        ids = all_data.get("ids", [])

        if not documents:
            logger.warning("No documents in Chroma for BM25 indexing")
            self._bm25_docs = []
            self._bm25_corpus = []
            return

        # Create Document objects for BM25
        self._bm25_docs = []
        self._bm25_corpus = []
        for doc_text, metadata, doc_id in zip(documents, metadatas, ids):
            if doc_text:
                self._bm25_docs.append(Document(
                    page_content=doc_text,
                    metadata={**(metadata or {}), "id": doc_id}
                ))
                # Tokenize for BM25 (simple whitespace + lowercase)
                self._bm25_corpus.append(doc_text.lower().split())

        if self._bm25_corpus:
            self._bm25 = BM25Okapi(self._bm25_corpus)
            logger.info(f"BM25 index built with {len(self._bm25_corpus)} documents")
        else:
            logger.warning("Empty BM25 corpus")

    # Financial synonym map for query expansion
    FINANCIAL_SYNONYMS = {
        "sales": ["revenue", "turnover", "net sales", "gross sales", "total income", "income from operations"],
        "ebitda": [
            "operating profit", "profit before tax", "profit before interest", "operating income", "earnings before", "PBDIT", "PBIT",
            "depreciation", "amortization", "interest expense", "finance cost", "tax expense", "net income",
            "statement of profit and loss", "profit and loss account", "financial performance"
        ],
        "revenue": ["sales", "turnover", "income", "total income", "income from operations", "net sales"],
        "employee": ["headcount", "staff", "workforce", "personnel", "manpower", "number of employees"],
        "revenue per employee": ["per employee", "productivity", "revenue per capita", "per head"],
        "profit": ["earnings", "net income", "surplus", "profit after tax", "PAT", "net profit"],
        "margin": ["profitability", "profit margin", "operating margin", "EBITDA margin"],
    }

    def _expand_query(self, query: str) -> list:
        """
        Expand a query with financial synonyms.
        Returns a list of query variations to search for.
        """
        expanded = [query]
        query_lower = query.lower()

        for term, synonyms in self.FINANCIAL_SYNONYMS.items():
            if term in query_lower:
                for synonym in synonyms:
                    expanded_query = query_lower.replace(term, synonym)
                    # Capitalize first letter for semantic search
                    expanded.append(expanded_query.capitalize())
                # Also add the raw synonyms as keyword-only queries
                expanded.extend(synonyms[:3])

        return list(dict.fromkeys(expanded))  # Deduplicate while preserving order

    def retrieve(self, query: str) -> List[Tuple[Document, float]]:
        """
        Perform hybrid retrieval with query expansion:
        - Expand query with financial synonyms
        - Run semantic + keyword search for each expanded query
        - Fuse all results with RRF
        """
        self._ensure_db()

        expanded_queries = self._expand_query(query)
        logger.info(f"Expanded '{query}' into {len(expanded_queries)} queries: {expanded_queries[:5]}")

        all_semantic = []
        all_keyword = []

        for eq in expanded_queries[:6]:  # Limit to 6 expansions to avoid slowness
            semantic_results = self._semantic_search(eq, k=10)
            keyword_results = self._keyword_search(eq, k=10)
            all_semantic.extend(semantic_results)
            all_keyword.extend(keyword_results)

        # Reciprocal Rank Fusion across all results
        fused = self._reciprocal_rank_fusion(all_semantic, all_keyword)

        return fused[:self.k]

    def _semantic_search(self, query: str, k: int = 15) -> List[Tuple[Document, float]]:
        """Chroma similarity search."""
        try:
            results = self.db.similarity_search_with_score(query, k=k)
            return results
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            return []

    def _keyword_search(self, query: str, k: int = 15) -> List[Tuple[Document, float]]:
        """BM25 keyword search."""
        try:
            self._build_bm25_index()

            if not self._bm25 or not self._bm25_docs:
                return []

            tokenized_query = query.lower().split()
            scores = self._bm25.get_scores(tokenized_query)

            # Get top-k indices
            top_indices = sorted(
                range(len(scores)),
                key=lambda i: scores[i],
                reverse=True
            )[:k]

            results = []
            for idx in top_indices:
                if scores[idx] > 0:
                    results.append((self._bm25_docs[idx], float(scores[idx])))

            return results
        except Exception as e:
            logger.error(f"BM25 search failed: {e}")
            return []

    def _reciprocal_rank_fusion(
        self,
        semantic_results: List[Tuple[Document, float]],
        keyword_results: List[Tuple[Document, float]],
        rrf_k: int = 60,
    ) -> List[Tuple[Document, float]]:
        """
        Merge two ranked lists using Reciprocal Rank Fusion.
        RRF score = sum(1 / (k + rank)) for each list the document appears in.
        """
        doc_scores = {}  # doc_id -> (Document, rrf_score)

        # Process semantic results
        for rank, (doc, _score) in enumerate(semantic_results):
            doc_id = doc.metadata.get("id", doc.page_content[:50])
            rrf_score = 1.0 / (rrf_k + rank + 1)
            if doc_id in doc_scores:
                doc_scores[doc_id] = (doc, doc_scores[doc_id][1] + rrf_score)
            else:
                doc_scores[doc_id] = (doc, rrf_score)

        # Process keyword results
        for rank, (doc, _score) in enumerate(keyword_results):
            doc_id = doc.metadata.get("id", doc.page_content[:50])
            rrf_score = 1.0 / (rrf_k + rank + 1)
            if doc_id in doc_scores:
                doc_scores[doc_id] = (doc, doc_scores[doc_id][1] + rrf_score)
            else:
                doc_scores[doc_id] = (doc, rrf_score)

        # Sort by fused score (descending)
        fused = sorted(doc_scores.values(), key=lambda x: x[1], reverse=True)
        return fused

    def close(self):
        """Release resources."""
        self.db = None
        self._bm25 = None
        self._bm25_docs = None
        self._bm25_corpus = None
