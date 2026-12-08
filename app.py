import os
from fastapi import FastAPI
import ollama
import chromadb
from chromadb.utils.embedding_functions.ollama_embedding_function import (
    OllamaEmbeddingFunction,
)

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
ollama_client = ollama.Client(host=OLLAMA_URL)

app = FastAPI()

client = chromadb.PersistentClient(path="./chroma_db")

ef = OllamaEmbeddingFunction(
    model_name="nomic-embed-text",
    url=OLLAMA_URL,
)

collection = client.get_or_create_collection(
    name="personal_profile",
    embedding_function=ef,
)


@app.get("/ask")
def ask(question: str):
    # Step 1: RETRIEVE
    results = collection.query(
        query_texts=[question],
        n_results=2,
    )
    context = "\n\n".join(results["documents"][0])

    # Step 2: AUGMENT
    augmented_prompt = f"""Use the following context to answer the question.
If the context doesn't contain relevant information, say so.

Context:
{context}

Question: {question}"""

    # Step 3: GENERATE
    response = ollama_client.chat(
        model="qwen2.5:0.5b",
        messages=[{"role": "user", "content": augmented_prompt}],
    )

    return {
        "question": question,
        "answer": response["message"]["content"],
        "context_used": results["documents"][0],
    }