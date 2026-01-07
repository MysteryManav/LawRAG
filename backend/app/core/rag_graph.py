"""
LangGraph RAG Pipeline with Query Analysis
3-Node Flow: analyze_query → retrieve → generate
"""

from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from app.core.config import settings
from app.core.vector_db import vector_db
from app.core.embedding import get_embedding
from app.core.sparse_embedding import get_sparse_embedding
from app.core.llm_providers import get_llm
import logging

logger = logging.getLogger(__name__)

# ==================== State Definition ====================


class RAGState(TypedDict):
    # Input
    question: str
    model_provider: str
    model_name: str
    doc_ids: Optional[List[int]]

    # Query Analysis
    query_type: str  # factual, procedural, analytical
    key_terms: List[str]
    is_complex: bool

    # Retrieval
    context: List[str]
    sources: List[str]
    relevance_scores: List[float]

    # Generation
    answer: str
    confidence: float
    hallucination_warning: Optional[str]


# ==================== Node 1: Analyze Query ====================


def analyze_query(state: RAGState) -> dict:
    """
    Analyze the user query to determine:
    - Query type (factual/procedural/analytical)
    - Key legal terms for better retrieval
    - Whether it's a complex multi-part question
    """
    question = state["question"]

    # Simple heuristic-based analysis (faster than LLM call)
    query_lower = question.lower()

    # Determine query type
    if any(
        word in query_lower
        for word in ["what is", "define", "who is", "when did", "where is"]
    ):
        query_type = "factual"
    elif any(
        word in query_lower
        for word in ["how to", "procedure", "steps", "process", "file", "apply"]
    ):
        query_type = "procedural"
    else:
        query_type = "analytical"

    # Extract potential key legal terms (basic extraction)
    legal_keywords = [
        "section",
        "article",
        "clause",
        "act",
        "statute",
        "regulation",
        "court",
        "judgment",
        "verdict",
        "plaintiff",
        "defendant",
        "contract",
        "agreement",
        "liability",
        "damages",
        "appeal",
        "constitution",
        "amendment",
        "rights",
        "jurisdiction",
    ]

    words = question.lower().split()
    key_terms = [w for w in words if w in legal_keywords or len(w) > 8][:5]

    # Detect complex questions (multiple questions or conditions)
    is_complex = (
        question.count("?") > 1
        or " and " in query_lower
        or " or " in query_lower
        or len(question) > 200
    )

    logger.info(
        f"Query Analysis: type={query_type}, complex={is_complex}, terms={key_terms}"
    )

    return {"query_type": query_type, "key_terms": key_terms, "is_complex": is_complex}


# ==================== Node 2: Retrieve ====================


def retrieve(state: RAGState) -> dict:
    """
    Hybrid retrieval using dense + sparse vectors.
    Includes context filtering and token limiting.
    """
    question = state["question"]
    doc_ids = state.get("doc_ids")

    try:
        # Generate embeddings
        dense_vector = get_embedding(question)
        sparse_vector = get_sparse_embedding(question)

        # Build filter if doc_ids specified
        doc_filter = None
        if doc_ids:
            from qdrant_client.http.models import Filter, FieldCondition, MatchAny

            doc_filter = Filter(
                must=[FieldCondition(key="doc_id", match=MatchAny(any=doc_ids))]
            )

        # Hybrid search
        search_results = vector_db.hybrid_search(
            dense_vector=dense_vector,
            sparse_vector=sparse_vector,
            limit=10,  # Get more, filter later
            score_threshold=0.3,
            doc_filter=doc_filter,
        )

        # Extract results
        chunks = []
        scores = []
        for hit in search_results.points:
            chunks.append(
                {
                    "text": hit.payload.get("text", ""),
                    "doc_id": hit.payload.get("doc_id"),
                    "score": hit.score if hit.score else 0,
                }
            )
            scores.append(hit.score if hit.score else 0)

        # === Context Filtering ===

        # 1. Filter by relevance threshold (higher for better quality)
        RELEVANCE_THRESHOLD = 0.5
        filtered_chunks = [c for c in chunks if c["score"] >= RELEVANCE_THRESHOLD]

        # Fall back to lower threshold if nothing passes
        if not filtered_chunks and chunks:
            filtered_chunks = [c for c in chunks if c["score"] >= 0.3][:5]

        # 2. Token limiting (~4000 tokens, ~4 chars per token)
        MAX_CONTEXT_CHARS = 16000
        context = []
        sources = set()
        total_chars = 0

        for chunk in filtered_chunks:
            chunk_text = chunk["text"]
            if total_chars + len(chunk_text) > MAX_CONTEXT_CHARS:
                break
            context.append(chunk_text)
            sources.add(f"Doc ID: {chunk['doc_id']}")
            total_chars += len(chunk_text)

        # Calculate confidence from average score
        if scores:
            avg_score = (
                sum(scores[: len(context)]) / len(scores[: len(context)])
                if context
                else 0
            )
            confidence = min(100, max(0, avg_score * 100))
        else:
            confidence = 0

        logger.info(f"Retrieved {len(context)} chunks, confidence={confidence:.1f}%")

        return {
            "context": context,
            "sources": list(sources),
            "relevance_scores": scores[: len(context)],
            "confidence": confidence,
        }

    except Exception as e:
        logger.error(f"Retrieval Error: {e}")
        return {"context": [], "sources": [], "relevance_scores": [], "confidence": 0}


# ==================== Node 3: Generate ====================


def generate(state: RAGState) -> dict:
    """
    Generate answer using the selected LLM with legal-only restrictions.
    """
    question = state["question"]
    context = state["context"]
    query_type = state.get("query_type", "analytical")
    confidence = state.get("confidence", 0)

    provider = state.get("model_provider", "gemini")
    model_name = state.get("model_name", settings.GEMINI_MODEL_NAME)

    # Determine hallucination warning
    hallucination_warning = None
    if confidence < 30:
        hallucination_warning = (
            "⚠️ Low confidence: Response may not be grounded in provided documents."
        )
    elif confidence < 50:
        hallucination_warning = (
            "⚠️ Moderate confidence: Some claims may need verification."
        )

    try:
        llm = get_llm(provider, model_name)
    except ValueError as e:
        return {
            "answer": f"Error: {str(e)}",
            "hallucination_warning": hallucination_warning,
        }

    # Build context string
    if context:
        context_str = "\n\n---\n\n".join(context)
    else:
        context_str = "[NO RELEVANT DOCUMENTS FOUND]"

    # Strict legal-only system prompt
    system_prompt = """You are LawRAG, an AI legal research assistant specialized EXCLUSIVELY in legal matters.

## STRICT GUIDELINES:
1. **Legal Topics ONLY**: You MUST only answer questions related to:
   - Laws, statutes, regulations, and legal codes
   - Court cases, judgments, and legal precedents
   - Legal procedures, rights, and obligations
   - Contracts, agreements, and legal documents
   - Constitutional matters and legal principles
   
2. **Off-Topic Rejection**: If the question is NOT related to legal matters, respond ONLY with:
   "I am LawRAG, a legal research assistant. I can only help with legal questions related to laws, court cases, regulations, contracts, and legal procedures. Please ask a legal question."

3. **Document-Grounded Responses**: 
   - Base your answers STRICTLY on the provided context documents
   - If information is NOT in the context, clearly state: "Based on the provided documents, I cannot find information about [topic]."
   - NEVER fabricate case citations, statute numbers, or legal facts
   
4. **Citation Required**: When referencing information from the context, indicate which document it comes from.

5. **Uncertainty Disclosure**: If you are uncertain about any legal interpretation, explicitly state your uncertainty.

6. **Format**: Use clear formatting with headers, bullet points, and proper legal citation style when applicable.
"""

    user_prompt = f"""## Retrieved Legal Documents:
{context_str}

## Query Type: {query_type}

## User Question:
{question}

## Instructions:
- Answer based ONLY on the above documents
- If the question is not legal-related, decline politely
- If documents don't contain the answer, say so explicitly"""

    try:
        from langchain_core.messages import HumanMessage, SystemMessage

        response = llm.invoke(
            [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        )
        answer = response.content
    except Exception as e:
        logger.error(f"Generation Error: {e}")
        answer = f"Sorry, I encountered an error generating a response: {str(e)}"

    return {"answer": answer, "hallucination_warning": hallucination_warning}


# ==================== Build Graph ====================


def build_rag_graph():
    """Build the 3-node RAG graph."""
    workflow = StateGraph(RAGState)

    # Add nodes
    workflow.add_node("analyze_query", analyze_query)
    workflow.add_node("retrieve", retrieve)
    workflow.add_node("generate", generate)

    # Define flow: analyze → retrieve → generate
    workflow.set_entry_point("analyze_query")
    workflow.add_edge("analyze_query", "retrieve")
    workflow.add_edge("retrieve", "generate")
    workflow.add_edge("generate", END)

    return workflow.compile()


# Compiled graph
rag_graph = build_rag_graph()

# ==================== Convenience Function ====================


def run_rag(
    question: str,
    provider: str = "gemini",
    model: str = None,
    doc_ids: List[int] = None,
) -> dict:
    """
    Run the RAG pipeline.
    Returns dict with answer, sources, confidence, hallucination_warning.
    """
    if model is None:
        model = settings.GEMINI_MODEL_NAME

    result = rag_graph.invoke(
        {
            "question": question,
            "model_provider": provider,
            "model_name": model,
            "doc_ids": doc_ids,
        }
    )

    return {
        "answer": result.get("answer", ""),
        "sources": result.get("sources", []),
        "confidence": result.get("confidence", 0),
        "hallucination_warning": result.get("hallucination_warning"),
    }
