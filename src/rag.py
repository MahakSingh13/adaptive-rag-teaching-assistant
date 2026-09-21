# Adaptive RAG - reusable function for Streamlit

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM
from src.learner_profile import record_question, get_learner_context


# -----------------------------------------
# PATHS
# -----------------------------------------

VECTORSTORE_PATH = "data/vectorstore"


# -----------------------------------------
# LOAD EMBEDDING MODEL
# -----------------------------------------

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


# -----------------------------------------
# LOAD FAISS VECTOR DATABASE
# -----------------------------------------

vectorstore = FAISS.load_local(
    VECTORSTORE_PATH,
    embeddings,
    allow_dangerous_deserialization=True
)


# -----------------------------------------
# CREATE RETRIEVER
# -----------------------------------------

retriever = vectorstore.as_retriever(
    search_kwargs={"k": 3}
)


# -----------------------------------------
# LOAD LOCAL LLAMA MODEL
# -----------------------------------------

llm = OllamaLLM(
    model="llama3.2:3b"
)


# -----------------------------------------
# AUTOMATIC TOPIC DETECTION
# -----------------------------------------

def detect_topic(query, documents):

    query_lower = query.lower()

    # Deep Learning keywords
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
        "epoch"
    ]

    # Transformer keywords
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

    # Machine Learning keywords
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
        "k-means"
    ]

    if any(
        keyword in query_lower
        for keyword in deep_learning_keywords
    ):
        return "Deep Learning"

    if any(
        keyword in query_lower
        for keyword in transformer_keywords
    ):
        return "Transformers"

    if any(
        keyword in query_lower
        for keyword in machine_learning_keywords
    ):
        return "Machine Learning"

    # Use retrieved document source
    for document in documents:

        source = str(
            document.metadata.get("source", "")
        ).lower()

        if "deep learning" in source:
            return "Deep Learning"

        if "transformer" in source:
            return "Transformers"

        if "machine learning" in source:
            return "Machine Learning"

    return "Other"


# -----------------------------------------
# MAIN ADAPTIVE RAG FUNCTION
# -----------------------------------------

def ask_rag(query, student_id):

    # 1. Retrieve relevant documents
    documents = retriever.invoke(query)

    # 2. Combine retrieved content
    context = "\n\n".join(
        document.page_content
        for document in documents
    )

    # 3. Detect topic
    detected_topic = detect_topic(
        query,
        documents
    )

    # 4. Get learner profile
    learner_context = get_learner_context(
        student_id=student_id,
        topic=detected_topic
    )

    # 5. Create adaptive prompt
    prompt = f"""
You are an adaptive educational AI teaching assistant.

Answer the student's question using ONLY the provided educational context.

Use the learner profile to adapt the explanation.

Learner Profile:
{learner_context}

Adaptation rules:

- If the learner is Beginner or has low topic performance:
  Use simple language.
  Explain the concept step-by-step.
  Define technical terms.
  Use a simple example or analogy when helpful.
  Avoid unnecessary mathematical or technical detail.

- If the learner is Intermediate or has moderate topic performance:
  Give a balanced explanation.
  Explain the main concept and important technical terms.
  Include an example and moderate technical detail.

- If the learner is Advanced or has strong topic performance:
  Give a technically detailed explanation.
  Use appropriate technical terminology.
  Explain important mechanisms, relationships, and underlying processes.
  Include relevant technical details, such as algorithms,
  equations, gradients, loss functions, or model components
  when supported by the provided context.
  Avoid over-simplifying the explanation.
  Do not spend most of the answer on basic analogies.

- The learner's profile determines the depth and
  presentation style, NOT the factual content.

- Never mention the learner's profile, level, score,
  or adaptation process in the answer.

- Use ONLY information supported by the provided
  educational context.

If the answer is not available in the context, say:

"I could not find this information in the provided study material."

Explain the answer clearly at the appropriate depth
for the learner.

Context:
{context}

Student Question:
{query}

Answer:
"""

    # 6. Generate answer
    response = llm.invoke(prompt)

    # 7. Record the question
    record_question(
        student_id=student_id,
        topic=detected_topic,
        question=query
    )

    # 8. Return everything Streamlit needs
    return {
        "answer": response,
        "topic": detected_topic,
        "sources": documents,
        "learner_context": learner_context
    }