"""
Uploaded-file RAG pipeline using LangChain.

This module provides a unified interface for:
- PDF/CSV chunking and vector storage
- FAISS vector search
- LLM-backed answers using Google Gemini

Usage:
    python -c "from rag.pipeline import build_gemini_rag_answer; print(build_gemini_rag_answer('What is packaging cost?', ['chunk1', 'chunk2'], 100))"
"""

import os

import fitz
from langchainhub import Client as Hub
from langchain_classic.chains import RetrievalQA
from langchain_google_genai import ChatGoogleGenerativeAI

from rag.vector_store import create_vector_store


def get_llm():
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        temperature=0,
    )


def chunk_text(text, chunk_size=900, overlap=120):
    """
    Split text into overlapping chunks.
    
    Args:
        text: Input text to chunk
        chunk_size: Maximum characters per chunk (default: 900)
        overlap: Characters to overlap between chunks (default: 120)
    
    Returns:
        List of text chunks
    """
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    
    return chunks


def dataframe_to_chunks(file_name, df):
    """
    Convert a pandas DataFrame into text chunks for RAG.
    
    Creates one chunk for the file header (columns),
    and one chunk per data row.
    
    Args:
        file_name: Name of the source CSV file
        df: Pandas DataFrame with rate card data
    
    Returns:
        List of text chunks
    """
    chunks = [
        f"Source file: {file_name}\n"
        f"Columns: {', '.join(str(column) for column in df.columns)}\n"
        "This file contains service-cost rate card data."
    ]
    
    for row_number, (_, row) in enumerate(df.iterrows(), start=1):
        row_values = "\n".join(f"{column}: {row[column]}" for column in df.columns)
        chunks.append(
            f"Source file: {file_name}\n"
            f"Row number: {row_number}\n"
            f"{row_values}"
        )
    
    return chunks


def pdf_to_chunks(file_name, file_bytes):
    """
    Extract text from a PDF and split into chunks.
    
    Args:
        file_name: Name of the source PDF file
        file_bytes: PDF file content as bytes
    
    Returns:
        List of text chunks extracted from PDF
    """
    document = fitz.open(stream=file_bytes, filetype="pdf")
    chunks = []
    
    for page_number, page in enumerate(document, start=1):
        text = page.get_text().strip()
        for chunk in chunk_text(text):
            chunks.append(
                f"Source file: {file_name}\n"
                f"Page number: {page_number}\n"
                f"{chunk}"
            )
    
    document.close()
    return chunks


def build_rag_chain(chunks):
    """
    Build a LangChain RetrievalQA chain for answering questions.
    
    Args:
        chunks: List of text context chunks
    
    Returns:
        Tuple of (qa_chain, vector_store)
    """
    vector_store = create_vector_store(chunks)
    llm = get_llm()
    
    # Use LangChain's standard RAG prompt
    hub = Hub()
    prompt = hub.pull("rlm/rag-prompt")
    
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vector_store.as_retriever(),
        chain_type_kwargs={"prompt": prompt},
        output_key="result",
    )
    
    return qa_chain, vector_store


def build_gemini_rag_answer(question, context_chunks, quantity, structured_answer=None):
    """
    Generate an answer using RAG with the configured LLM.
    
    Args:
        question: User question
        context_chunks: Retrieved context chunks from uploaded files
        quantity: Product quantity for costing
        structured_answer: Optional deterministic calculation result
    
    Returns:
        Generated answer string
    """
    if not context_chunks:
        return "I could not retrieve relevant context from the uploaded files."
    
    # Build vector store and QA chain
    vector_store = create_vector_store(context_chunks)
    llm = get_llm()
    hub = Hub()
    prompt = hub.pull("rlm/rag-prompt")
    
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vector_store.as_retriever(),
        chain_type_kwargs={"prompt": prompt},
        output_key="result",
    )
    
    # Include deterministic calculation context if available
    context_info = structured_answer or "No deterministic calculation was required."
    enhanced_question = f"""
Question: {question}

Quantity: {quantity}

Deterministic calculation context: {context_info}

Provide a concise answer based on the retrieved context.
If the answer is not in the context, say what is missing.
"""
    
    try:
        result = qa_chain.invoke(enhanced_question)
        return result.get("result", result)
    except Exception as error:
        return f"Error generating answer: {error}"


def retrieve_uploaded_context(question, chunks, top_k=3):
    """
    Retrieve relevant context chunks for a question using similarity search.
    
    Args:
        question: User question
        chunks: List of all text chunks
        top_k: Number of top results to return (default: 3)
    
    Returns:
        List of retrieved text chunks
    """
    if not chunks:
        return []
    
    vector_store = create_vector_store(chunks)
    docs = vector_store.similarity_search(question, k=top_k)
    
    return [doc.page_content for doc in docs]