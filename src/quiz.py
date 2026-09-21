import json
from difflib import SequenceMatcher

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM
from src.learner_profile import (
    record_quiz_result,
    get_adaptive_difficulty
)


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

    results = vectorstore.max_marginal_relevance_search(
        topic,
        k=k,
        fetch_k=20
    )

    return results


def is_duplicate_question(new_question, previous_questions):
    """
    Check whether the newly generated question is too similar
    to any previously generated question.
    """

    if not previous_questions:
        return False

    new_question = new_question.lower().strip()

    for previous_question in previous_questions:

        previous_question = previous_question.lower().strip()

        # Exact duplicate
        if new_question == previous_question:
            return True

        # Similarity check
        similarity = SequenceMatcher(
            None,
            new_question,
            previous_question
        ).ratio()

        if similarity >= 0.75:
            return True

    return False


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



IMPORTANT QUESTION DIVERSITY RULES:

The following questions have ALREADY been asked:

{previous_questions_text}

You MUST NOT:

- Repeat any previous question.
- Rephrase a previous question.
- Ask the same concept using different wording.
- Test the same definition again.
- Test the same fact again.
- Use the same underlying concept as a previous question.

Each new question MUST test a different concept,
relationship, application, or fact from the educational content.

If a previous question tested one concept, choose another
concept from the available educational content.

Before returning the question, compare it against EVERY
previous question and reject it if it is substantially similar.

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

        # Check for duplicate question
        if is_duplicate_question(
            quiz["question"],
            previous_questions
        ):

            print("\n⚠️ Duplicate question detected.")
            print("Question rejected.")

            return None

        return quiz

    except json.JSONDecodeError:

        print(
            "\nError: Llama did not return valid JSON."
        )

        print("\nRaw response:")
        print(response)

        return None

    except KeyError:

        print(
            "\nError: Generated quiz is missing "
            "the question field."
        )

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