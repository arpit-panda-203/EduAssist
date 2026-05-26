import requests
import os
from app.rag import load_vectorstore, VECTOR_DB_PATH

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "tinyllama"


# VECTORSTORE CACHING - CRITICAL FOR SPEED

_vectorstore_cache = None

def get_vectorstore():
    """Get cached vectorstore or load it (OPTIMIZED)"""
    global _vectorstore_cache
    
    if not os.path.exists(VECTOR_DB_PATH):
        return None
    
    if _vectorstore_cache is None:
        print("📦 Loading vectorstore into cache...")
        _vectorstore_cache = load_vectorstore()
        print("✅ Vectorstore cached!")
    
    return _vectorstore_cache


def clear_vectorstore_cache():
    """Call this after rebuilding index"""
    global _vectorstore_cache
    _vectorstore_cache = None
    print("🗑️ Vectorstore cache cleared")



# SMART CONTEXT FILTERING - PREVENTS TOPIC MIXING


def filter_relevant_docs(docs_with_scores, question: str, max_score_gap: float = 0.4):
    """
    Filter documents to prevent mixing unrelated topics.
    OPTIMIZED: Slightly relaxed gap (0.4) for better recall.
    """
    if not docs_with_scores:
        return []
    
    # Sort by score
    sorted_docs = sorted(docs_with_scores, key=lambda x: x[1])
    
    # Always take best match
    best_score = sorted_docs[0][1]
    relevant_docs = [sorted_docs[0][0]]
    
    print(f"\n📊 Document Filtering:")
    print(f"  Best match score: {best_score:.2f}")
    
    # Add additional docs only if close to best score
    for doc, score in sorted_docs[1:]:
        score_gap = score - best_score
        
        if score_gap <= max_score_gap:
            relevant_docs.append(doc)
            print(f"  ✅ Score {score:.2f} (gap: {score_gap:.2f}) - Included")
        else:
            print(f"  ❌ Score {score:.2f} (gap: {score_gap:.2f}) - Excluded (likely unrelated)")
            break  # Stop checking once gap too large
    
    return relevant_docs



# OLLAMA GENERATION - OPTIMIZED PARAMETERS


def generate_with_ollama(prompt: str) -> str:
    """
    Generate answer using local Ollama model.
    OPTIMIZED: Reduced num_predict for faster generation.
    """
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.0,      # Deterministic
                    "top_p": 0.5,            # Focused
                    "num_predict": 150,      # OPTIMIZED: Shorter responses = faster
                    "num_ctx": 1024,         # OPTIMIZED: Smaller context window
                    "stop": ["\n\n\n"]       # Stop at triple newline
                }
            },
            timeout=60
        )
        response.raise_for_status()
        return response.json().get("response", "No response from model.")
    except requests.exceptions.Timeout:
        return "⏱️ Response timeout. Please try a simpler question."
    except Exception as e:
        return f"❌ Error: {e}"



# MAIN QUERY FUNCTION - OPTIMIZED FOR SPEED


def get_answer(question: str) -> str:
    """
    Answer questions using RAG.
    OPTIMIZED for speed while maintaining accuracy.
    """
    
    # Use cached vectorstore (BIG SPEED WIN)
    vectorstore = get_vectorstore()
    
    if vectorstore is None:
        return "⚠️ No knowledge base found. Please upload .txt files and click 'Rebuild Index'."
    
    # OPTIMIZED: Retrieve only 3 candidates (was 5)
    # Fewer retrievals = faster search
    docs_with_scores = vectorstore.similarity_search_with_score(question, k=3)
    
    print(f"\n🔍 Question: {question}")
    print(f"📚 Retrieved {len(docs_with_scores)} candidates:")
    for i, (doc, score) in enumerate(docs_with_scores):
        preview = doc.page_content[:50].replace('\n', ' ')
        print(f"  {i+1}. Score: {score:.2f} - {preview}...")
    
    # CRITICAL: Filter out unrelated documents
    # Prevents mixing "DBMS" with "gigglemug"
    relevant_docs = filter_relevant_docs(
        docs_with_scores, 
        question, 
        max_score_gap=0.4  # OPTIMIZED: Balanced threshold
    )
    
    if not relevant_docs:
        return "⚠️ No relevant information found in the uploaded notes."
    
    # OPTIMIZED: Use only top 2 docs max for faster LLM processing
    context_docs = relevant_docs[:2]
    context = "\n\n".join([doc.page_content for doc in context_docs])
    
    print(f"✅ Using {len(context_docs)} document(s)")
    print(f"📝 Context length: {len(context)} chars\n")
    
    # OPTIMIZED: Concise prompt for faster processing
    prompt = f"""Context:
{context}

Question: {question}

Answer briefly using only the context above. If not in context, say "Not found in notes."

Answer:"""

    answer = generate_with_ollama(prompt)
    return answer.strip()



# ALTERNATIVE VALIDATION METHODS (DISABLED FOR SPEED)

# These are kept as learning references but disabled for performance

"""
WORD-BASED VALIDATION (Too strict for brief contexts):
- Compares answer vocabulary to context
- Flags if too many new words appear
- Problem: Legitimate elaborations flagged as hallucinations
- Use case: Very long contexts (500+ words) where literal matching works

def check_answer_relevance(answer: str, context: str) -> bool:
    import re
    
    def normalize_text(text: str) -> set:
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        return set(text.split())
    
    not_found = ["not found", "not in", "don't know", "cannot"]
    if any(p in answer.lower() for p in not_found):
        return True
    
    answer_words = normalize_text(answer)
    context_words = normalize_text(context)
    unique_to_answer = answer_words - context_words
    
    common_words = {
        'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'been',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'can', 'could', 'may', 'might', 'must', 'should', 'in', 'on',
        'at', 'to', 'for', 'of', 'with', 'by', 'from', 'as', 'and', 'or'
    }
    
    unique_meaningful = unique_to_answer - common_words
    return len(unique_meaningful) <= 10
"""

"""
LENGTH-BASED VALIDATION (Simple but less accurate):
- Checks if answer is proportional to context
- Prevents verbose, rambling responses
- Trade-off: May flag valid detailed explanations

def validate_by_length(answer: str, context: str) -> bool:
    if len(answer) > len(context) * 2:
        return False
    if len(answer) > 500:
        return False
    return True
"""

"""
SEMANTIC SIMILARITY VALIDATION (Most accurate but slowest):
- Uses embeddings to check semantic closeness
- Requires: pip install sentence-transformers numpy
- Trade-off: Adds ~200-500ms to each query

from sentence_transformers import SentenceTransformer
import numpy as np

_similarity_model = None

def get_similarity_model():
    global _similarity_model
    if _similarity_model is None:
        _similarity_model = SentenceTransformer('all-MiniLM-L6-v2')
    return _similarity_model

def validate_by_similarity(answer: str, context: str, threshold=0.3) -> bool:
    model = get_similarity_model()
    emb1 = model.encode(answer)
    emb2 = model.encode(context)
    similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
    return similarity > threshold
"""