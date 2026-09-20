from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM

VECTORSTORE_PATH = "data/vectorstore"

# Load embeddings
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

# Load vector database
vectorstore = FAISS.load_local(
    VECTORSTORE_PATH,
    embeddings,
    allow_dangerous_deserialization=True
)

# Retriever
retriever = vectorstore.as_retriever(
    search_kwargs={"k": 3}
)

# LLM
llm = OllamaLLM(
    model="llama3.2:3b"
)


def generate_personalized_answer(query, learner_context):

    documents = retriever.invoke(query)

    context = "\n\n".join(
        document.page_content
        for document in documents
    )

    prompt = f"""
You are an adaptive educational AI teaching assistant.

Answer the student's question using ONLY the provided educational context.

Learner Profile:
{learner_context}

Adapt the explanation according to the learner profile.

Rules:

- Beginner learners:
  Explain concepts simply and step-by-step.
  Use basic terminology and simple examples.

- Intermediate learners:
  Provide a balanced explanation with examples
  and some technical detail.

- Advanced learners:
  Provide deeper technical explanation,
  important details, relationships and advanced concepts.

- Do not mention the learner's profile or score.
- Do not change factual information.
- Keep the answer grounded in the provided context.

Educational Context:
{context}

Student Question:
{query}

Answer:
"""

    return llm.invoke(prompt)


# Same question for both learners
query = "What is backpropagation?"


# Beginner profile
beginner_profile = {
    "level": "Beginner",
    "total_questions": 5,
    "total_quizzes": 1,
    "overall_average": 40.0,
    "topic": "Deep Learning",
    "questions_asked": 3,
    "quiz_attempts": 1,
    "topic_average": 40.0,
    "best_score": 40.0
}


# Advanced profile
advanced_profile = {
    "level": "Advanced",
    "total_questions": 25,
    "total_quizzes": 5,
    "overall_average": 88.0,
    "topic": "Deep Learning",
    "questions_asked": 10,
    "quiz_attempts": 4,
    "topic_average": 90.0,
    "best_score": 100.0
}


print("\n" + "=" * 70)
print("PERSONALIZATION EVALUATION")
print("=" * 70)

print("\nQUESTION:")
print(query)


print("\n" + "=" * 70)
print("BEGINNER LEARNER RESPONSE")
print("=" * 70)

beginner_answer = generate_personalized_answer(
    query,
    beginner_profile
)

print(beginner_answer)


print("\n" + "=" * 70)
print("ADVANCED LEARNER RESPONSE")
print("=" * 70)

advanced_answer = generate_personalized_answer(
    query,
    advanced_profile
)

print(advanced_answer)


# ==========================================
# QUANTITATIVE PERSONALIZATION EVALUATION
# ==========================================

evaluation_questions = [
    "What is backpropagation?",
    "What is an activation function?",
    "What is overfitting in machine learning?",
    "What is a transformer?",
    "What is gradient descent?"
]

print("\n" + "=" * 70)
print("QUANTITATIVE PERSONALIZATION EVALUATION")
print("=" * 70)

print(f"\nTotal Questions: {len(evaluation_questions)}")

for i, question in enumerate(evaluation_questions, 1):

    print("\n" + "-" * 70)
    print(f"Question {i}: {question}")
    print("-" * 70)

    print("\nGenerating Beginner Response...")
    
    beginner_response = generate_personalized_answer(
        question,
        beginner_profile
    )

    print("\nGenerating Advanced Response...")

    advanced_response = generate_personalized_answer(
        question,
        advanced_profile
    )

    print("\nBEGINNER RESPONSE:")
    print(beginner_response)

    print("\nADVANCED RESPONSE:")
    print(advanced_response)