import os
import shutil
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
VECTOR_DB_PATH = os.path.join(os.path.dirname(__file__), "vectorstore")


def build_vectorstore():
    """
    Rebuild vector store from all .txt files in DATA_DIR.
    OPTIMIZED for speed and accuracy balance.
    """
    print(f"\n{'='*60}")
    print("🔨 BUILDING VECTOR STORE (OPTIMIZED)")
    print(f"{'='*60}")
    
    documents = []

    # Check data directory
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR, exist_ok=True)
        print("⚠️ Data directory created but empty.")
        return

    # List all files
    all_files = os.listdir(DATA_DIR)
    print(f"📁 Files in data folder: {all_files}")
    
    # Support multiple text file extensions
    supported_extensions = ['.txt', '.md', '.text']
    files = [f for f in all_files if any(f.endswith(ext) for ext in supported_extensions)]
    print(f"📄 Text files found: {files}")
    
    if not files:
        print("⚠️ No text files found. Vector store NOT created.")
        if os.path.exists(VECTOR_DB_PATH):
            shutil.rmtree(VECTOR_DB_PATH)
            print("🗑️ Existing vector store removed.")
        return

    # Load documents
    for file in files:
        file_path = os.path.join(DATA_DIR, file)
        try:
            print(f"\n📖 Reading: {file}")
            loader = TextLoader(file_path, encoding="utf-8")
            docs = loader.load()
            
            # Add source metadata
            for doc in docs:
                doc.metadata['source_file'] = file
                print(f"   ✅ Loaded {len(doc.page_content)} characters")
                print(f"   Preview: {doc.page_content[:100]}...")
            
            documents.extend(docs)
        except Exception as e:
            print(f"   ❌ Error loading {file}: {e}")

    if not documents:
        print("⚠️ No documents could be loaded.")
        return

    print(f"\n📚 Total documents loaded: {len(documents)}")

    # OPTIMIZED CHUNKING
    # Larger chunks = fewer total chunks = faster search
    # But still small enough to maintain context precision
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,          # OPTIMIZED: Balanced size (was 200)
        chunk_overlap=75,        # OPTIMIZED: 15% overlap for context continuity
        separators=["\n\n", "\n", ". ", "! ", "? ", ", ", " ", ""]
    )
    chunks = splitter.split_documents(documents)
    print(f"✂️ Split into {len(chunks)} chunks (optimized chunking)")

    # OPTIMIZED EMBEDDINGS
    # Using lighter model for faster embedding generation and search
    print("🔄 Creating embeddings (using optimized model)...")
    embeddings = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2",  # Good balance of speed and quality
        model_kwargs={'device': 'cpu'},
        encode_kwargs={'normalize_embeddings': True}  # Improves search quality
    )

    # Build and save vector store
    print("💾 Building FAISS index...")
    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(VECTOR_DB_PATH)
    
    print(f"✅ Vector store saved to: {VECTOR_DB_PATH}")
    print(f"📊 Index statistics:")
    print(f"   - Total chunks: {len(chunks)}")
    print(f"   - Source files: {len(files)}")
    print(f"   - Average chunk size: {sum(len(c.page_content) for c in chunks) // len(chunks)} chars")
    print(f"{'='*60}\n")


def load_vectorstore():
    """Load existing vector store from disk."""
    if not os.path.exists(VECTOR_DB_PATH):
        raise FileNotFoundError("Vector store not found. Please build it first.")
    
    # Use same optimized embeddings model
    embeddings = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2",
        model_kwargs={'device': 'cpu'},
        encode_kwargs={'normalize_embeddings': True}
    )
    
    return FAISS.load_local(
        VECTOR_DB_PATH,
        embeddings,
        allow_dangerous_deserialization=True
    )