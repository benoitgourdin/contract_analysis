from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

def vectorize_chunks(chunks):
    # Initialize the embedding model
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/multi-qa-mpnet-base-dot-v1")

    # Generate embeddings for the chunks and create a FAISS vector store
    vector_store = FAISS.from_texts(chunks, embeddings)

    # Save the vector store to disk for later use
    vector_store.save_local("vector_database")
    
    # Print some information about the vector store
    print("Vector store saved to disk")
    print(f"Number of vectors: {vector_store.index.ntotal}")
    print(f"Dimension of vectors: {vector_store.index.d}")

    return vector_store