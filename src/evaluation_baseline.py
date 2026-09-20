from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM

VECTORSTORE_PATH = "data/vectorstore"


# Load embeddings
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


# Load FAISS vector database
vectorstore = FAISS.load_local(
    VECTORSTORE_PATH,
    embeddings,
    allow_dangerous_deserialization=True
)


# Create retriever
retriever = vectorstore.as_retriever(
    search_kwargs={"k": 3}
)


# Load LLM
llm = OllamaLLM(
    model="llama3.2:3b"
)


def answer_question(query):

    documents = retriever.invoke(query)

    context = "\n\n".join(
        document.page_content
        for document in documents
    )

    prompt = f"""
You are an educational AI teaching assistant.

Answer the student's question using ONLY the provided educational context.

If the answer is not available in the context, say:

"I could not find this information in the provided study material."

Explain the answer clearly and accurately.

Context:
{context}

Student Question:
{query}

Answer:
"""

    response = llm.invoke(prompt)

    return response


import json
from pathlib import Path


EVALUATION_FILE = Path("data/evaluation/evaluation_questions.json")
OUTPUT_FILE = Path("data/evaluation/baseline_results.json")


if __name__ == "__main__":

    with open(EVALUATION_FILE, "r", encoding="utf-8") as file:
        questions = json.load(file)

    results = []

    print("\n" + "=" * 70)
    print("CONVENTIONAL RAG EVALUATION")
    print("=" * 70)

    for item in questions:

        question_id = item["id"]
        topic = item["topic"]
        question = item["question"]

        print(f"\nQuestion {question_id}/10")
        print(f"Topic: {topic}")
        print(f"Question: {question}")
        print("Generating answer...")

        answer = answer_question(question)

        results.append({
            "id": question_id,
            "topic": topic,
            "question": question,
            "answer": answer
        })

        print("Answer generated.")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print("\n" + "=" * 70)
    print("BASELINE EVALUATION COMPLETED")
    print("=" * 70)
    print(f"Results saved to: {OUTPUT_FILE}")