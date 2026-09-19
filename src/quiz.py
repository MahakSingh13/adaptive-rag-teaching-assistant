import json
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM
from learner_profile import record_quiz_result
from learner_profile import record_quiz_result, get_adaptive_difficulty

def adjust_difficulty(current_difficulty, is_correct):

    levels = ["Easy", "Medium", "Hard"]

    current_index = levels.index(current_difficulty)

    if is_correct:
        if current_index < 2:
            current_index += 1
    else:
        if current_index > 0:
            current_index -= 1

    return levels[current_index]


# Paths
VECTORSTORE_PATH = "data/vectorstore"


# Load embedding model
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


# Load existing FAISS vector database
vectorstore = FAISS.load_local(
    VECTORSTORE_PATH,
    embeddings,
    allow_dangerous_deserialization=True
)

llm = OllamaLLM(
    model = "llama3.2:3b",
    format = "json"
)


def retrieve_quiz_content(topic, k=5):
    """
    Retrieve educational content related to the selected topic.
    """

    results = vectorstore.similarity_search(
        topic,
        k=k
    )

    return results


def generate_quiz_question(topic,
                          documents,
                          question_number, 
                          previous_questions,
                          difficulty):
    
    context = "\n\n".join(
        document.page_content for document in documents
    )
    previous_questions_text = "\n".join(
    f"- {question}" for question in previous_questions
)

    prompt = f"""
You are an educational quiz generator.

Create ONE multiple-choice quiz question about {topic}.

this is question number {question_number}
The required difficulty level is: {difficulty}

Difficulty guidelines:
- Easy: test basic definitions, concepts, and direct understanding.
- Medium: test understanding, comparison, application, and relationships between concepts.
- Hard: test deeper reasoning, application, analysis, and multi-step understanding.

Use ONLY the educational content provided below.

Educational Content:
{context}

Previous questions already generated:
{previous_questions_text}



Generate a DIFFERENT question from previous questions.
Do not repeat the same question or concept.
Try to test a different concept from the educational content.

Return ONLY valid JSON in exactly this format:


{{
    "question": "Your question here",
    "options": {{
        "A": "Option A",
        "B": "Option B",
        "C": "Option C",
        "D": "Option D"
    }},
    "correct_answer": "A",
    "explanation": "Short explanation of the correct answer."
}}

Before returning the JSON, internally verify:

1. Is exactly one option correct?
2. Are the other three options incorrect?
3. Is the correct answer supported by the provided content?
4. Could a student reasonably argue that another option is also correct?

If another option could reasonably be considered correct, generate a different question.

Prefer questions with one unambiguous factual answer.
Avoid "which of the following is true" questions when multiple statements may be true.

Rules:
- Create exactly four options.
- There MUST be exactly ONE correct option.
- The other three options MUST be clearly incorrect according to the provided educational content.
- Do not create two options that could both be considered correct.
- Avoid ambiguous, partially correct, or overlapping options.
- Make the correct answer directly supported by the educational content.
- Check all four options before returning the question.
- correct_answer must identify the ONLY fully correct option.
"""

    response = llm.invoke(prompt)

    try:
        quiz = json.loads(response)
        return quiz

    except json.JSONDecodeError:
        print("\nError: Llama did not return valid JSON.")
        print("\nRaw response:")
        print(response)
        return None



def validate_quiz(quiz):
    if not quiz:
        return False

    required_fields = [
        "question",
        "options",
        "correct_answer",
        "explanation"
    ]

    for field in required_fields:
        if field not in quiz:
            return False

    options = quiz["options"]

    # Check exactly 4 options
    if len(options) != 4:
        return False

    # Check A, B, C, D exist
    if set(options.keys()) != {"A", "B", "C", "D"}:
        return False

    # Check correct answer
    correct_answer = quiz["correct_answer"].strip().upper()

    if correct_answer not in {"A", "B", "C", "D"}:
        return False

    # Check for duplicate options
    option_values = [
        str(value).strip().lower()
        for value in options.values()
    ]

    if len(set(option_values)) != 4:
        return False

    return True

def validate_quiz_semantically(quiz, context):
    validation_prompt = f"""
You are a strict multiple-choice question validator.

Check the following question using ONLY the educational content.

Educational Content:
{context}

Question:
{quiz["question"]}

Options:
A) {quiz["options"]["A"]}
B) {quiz["options"]["B"]}
C) {quiz["options"]["C"]}
D) {quiz["options"]["D"]}

Currently marked correct answer:
{quiz["correct_answer"]}

Determine whether EXACTLY ONE option is correct.

Return ONLY valid JSON:

{{
    "valid": true,
    "correct_option": "A",
    "reason": "short reason"
}}

Rules:
- valid must be true ONLY if exactly one option is correct.
- If two or more options are correct, valid must be false.
- If no option is correct, valid must be false.
- The correct_option must be the only fully correct option.
- Do not use outside knowledge.
"""

    response = llm.invoke(validation_prompt)

    try:
        result = json.loads(response)

        print("\nSemantic Validation Result:")
        print(result)

        if result.get("valid") is True:
          return True

        return False

    except json.JSONDecodeError:
      print("\nSemantic validator returned invalid JSON.")
      print("Raw response:")
      print(response)
      return False


if __name__ == "__main__":
    topic = input("Enter quiz topic: ")
    difficulty = get_adaptive_difficulty(
    student_id=1,
    topic=topic
)

    print(f"\nAdaptive Difficulty: {difficulty}")

    documents = retrieve_quiz_content(topic, k=5)

    total_questions = 5
    correct_answers = 0
    previous_questions = []

    print("\n" + "=" * 70)
    print(f"{topic.upper()} QUIZ")
    print("=" * 70)

    for question_number in range(1, total_questions + 1):

        print(f"\nGenerating Question {question_number}...")

        quiz = generate_quiz_question(topic, documents, question_number, previous_questions, difficulty)


        if not validate_quiz(quiz):
            print("\nInvalid quiz question generated.")
            print("Generating another question...")
            continue

        

        if not quiz:
            print("Could not generate this question.")
            continue
        previous_questions.append(quiz["question"])

        print("\n" + "-" * 70)
        print(f"Question {question_number} of {total_questions}")
        print("-" * 70)

        print("\n" + quiz["question"])

        print("\nOptions:")

        for option, text in quiz["options"].items():
            print(f"{option}) {text}")

        student_answer = input(
            "\nYour answer (A/B/C/D): "
        ).strip().upper()

        correct_answer = quiz["correct_answer"].strip().upper()

        if student_answer == correct_answer:
            print("\n✅ Correct!")
            correct_answers += 1
            is_correct = True
        else:
            print("\n❌ Incorrect.")
            print(f"Correct answer: {correct_answer}")
            is_correct = False

        difficulty = adjust_difficulty(
            difficulty,
            is_correct
)

        print(f"\nNext Question Difficulty: {difficulty}")

        print("\nExplanation:")
        print(quiz["explanation"])

    score = (correct_answers / total_questions) * 100

    print("\n" + "=" * 70)
    print("QUIZ COMPLETED")
    print("=" * 70)

    print(f"\nCorrect Answers: {correct_answers}/{total_questions}")
    print(f"Final Score: {score:.2f}%")

    record_quiz_result(
        student_id=1,
        topic=topic,
        total_questions=total_questions,
        correct_answers=correct_answers
    )