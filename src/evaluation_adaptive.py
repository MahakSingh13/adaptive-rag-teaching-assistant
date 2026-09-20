import json
from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM

from learner_profile import get_learner_context


VECTORSTORE_PATH = "data/vectorstore"

EVALUATION_FILE = Path("data/evaluation/evaluation_questions.json")
OUTPUT_FILE = Path("data/evaluation/adaptive_results.json")

STUDENT_ID = 1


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


def detect_topic(query):

    query_lower = query.lower()

    deep_learning_keywords = [
        "backpropagation",
        "neural network",
        "cnn",
        "rnn",
        "lstm",
        "deep learning",
        "gradient descent",
        "activation function",
        "dropout",
        "epoch",
        "optimizer"
    ]

    transformer_keywords = [
        "transformer",
        "self-attention",
        "attention mechanism",
        "bert",
        "gpt",
        "encoder",
        "decoder",
        "positional encoding"
    ]

    machine_learning_keywords = [
        "machine learning",
        "linear regression",
        "logistic regression",
        "decision tree",
        "random forest",
        "svm",
        "support vector",
        "clustering",
        "classification",
        "k-means",
        "training dataset",
        "overfitting",
        "supervised",
        "unsupervised"
    ]

    if any(keyword in query_lower for keyword in deep_learning_keywords):
        return "Deep Learning"

    if any(keyword in query_lower for keyword in transformer_keywords):
        return "Transformers"

    if any(keyword in query_lower for keyword in machine_learning_keywords):
        return "Machine Learning"

    return "Other"


def answer_question(query):

    documents = retriever.invoke(query)

    context = "\n\n".join(
        document.page_content
        for document in documents
    )

    detected_topic = detect_topic(query)

    learner_context = get_learner_context(
        student_id=STUDENT_ID,
        topic=detected_topic
    )

    prompt = f"""
You are an adaptive educational AI teaching assistant.

Answer the student's question using ONLY the provided educational context.

Use the learner profile to adapt the explanation.

Learner Profile:
{learner_context}

Adaptation rules:

- If the learner is a beginner or has low topic performance,
  explain concepts simply and step-by-step.

- If the learner has moderate performance,
  provide a balanced explanation with examples.

- If the learner has strong topic performance,
  provide a deeper explanation and more advanced details.

- Do not mention the learner profile or their score in your answer.

- Do not change factual information based on the learner profile.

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

    return response, detected_topic


if __name__ == "__main__":

    with open(EVALUATION_FILE, "r", encoding="utf-8") as file:
        questions = json.load(file)

    results = []

    print("\n" + "=" * 70)
    print("ADAPTIVE RAG EVALUATION")
    print("=" * 70)

    for item in questions:

        question_id = item["id"]
        topic = item["topic"]
        question = item["question"]

        print(f"\nQuestion {question_id}/10")
        print(f"Topic: {topic}")
        print(f"Question: {question}")
        print("Generating adaptive answer...")

        answer, detected_topic = answer_question(question)

        results.append({
            "id": question_id,
            "topic": topic,
            "detected_topic": detected_topic,
            "question": question,
            "answer": answer
        })

        print("Answer generated.")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 70)
    print("ADAPTIVE EVALUATION COMPLETED")
    print("=" * 70)
    print(f"Results saved to: {OUTPUT_FILE}")