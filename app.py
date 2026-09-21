import streamlit as st

from src.rag import ask_rag
from src.learner_profile import create_or_load_student, get_learner_context,get_question_history, get_student_progress, get_all_students, get_progress_trend, get_profile_analysis

from src.quiz import (
    retrieve_quiz_content,
    generate_quiz_question,
    validate_quiz,
    adjust_difficulty,
    record_quiz_result,
    get_adaptive_difficulty
)

st.set_page_config(
    page_title="Adaptive AI Teaching Assistant",
    page_icon="🎓",
    layout="wide"
)

# -----------------------------
# Header
# -----------------------------

st.title("🎓 Adaptive AI Teaching Assistant")

st.caption(
    "Personalized Learning with Adaptive Retrieval-Augmented Generation"
)

# -----------------------------
# Student Profile
# -----------------------------

if "student_name" not in st.session_state:
    st.session_state["student_name"] = ""

if "student_id" not in st.session_state:
    st.session_state["student_id"] = 1

if "student_level" not in st.session_state:
    st.session_state["student_level"] = "Beginner"


# -----------------------------
# Quiz Session State
# -----------------------------

if "quiz_started" not in st.session_state:
    st.session_state["quiz_started"] = False

if "quiz_topic" not in st.session_state:
    st.session_state["quiz_topic"] = ""

if "quiz_difficulty" not in st.session_state:
    st.session_state["quiz_difficulty"] = "Easy"

if "quiz_documents" not in st.session_state:
    st.session_state["quiz_documents"] = []

if "quiz_question_number" not in st.session_state:
    st.session_state["quiz_question_number"] = 1

if "quiz_total_questions" not in st.session_state:
    st.session_state["quiz_total_questions"] = 5

if "quiz_correct_answers" not in st.session_state:
    st.session_state["quiz_correct_answers"] = 0

if "quiz_previous_questions" not in st.session_state:
    st.session_state["quiz_previous_questions"] = []

if "current_quiz" not in st.session_state:
    st.session_state["current_quiz"] = None

if "quiz_answer_submitted" not in st.session_state:
    st.session_state["quiz_answer_submitted"] = False

if "quiz_finished" not in st.session_state:
    st.session_state["quiz_finished"] = False


# -----------------------------
# Sidebar
# -----------------------------

st.sidebar.title("👤 Student Setup")

student_name = st.sidebar.text_input(
    "Student Name",
    value=st.session_state["student_name"],
    placeholder="Enter your name"
)

student_id = st.sidebar.number_input(
    "Student ID",
    min_value=1,
    step=1,
    value=st.session_state["student_id"]
)

if st.sidebar.button("🚀 Start / Load Profile"):

    if student_name.strip():

        student_id = int(student_id)

        profile = create_or_load_student(
            student_id=student_id,
            name=student_name.strip()
        )

        st.session_state["student_name"] = profile["name"]
        st.session_state["student_id"] = profile["student_id"]
        st.session_state["student_level"] = profile["level"]

        if profile["existing"]:
            st.sidebar.success(
                f"Welcome back, {profile['name']}! 👋"
            )
        else:
            st.sidebar.success(
                f"New profile created for {profile['name']}! 🎓"
            )

    else:

        st.sidebar.warning(
            "Please enter your name."
        )


st.sidebar.divider()

# -----------------------------
# Navigation
# -----------------------------

st.sidebar.title("📚 Navigation")

page = st.sidebar.radio(
    "Go to",
    [
        "📚 Ask AI",
        "📝 Quiz",
        "📈 My Progress",
        "👤 My Profile",
        "📜 My History",
        "📖 Study Material",
        "👨‍🏫 Teacher Dashboard"
    ]
)

st.sidebar.divider()

if st.session_state["student_name"]:

    st.sidebar.write(
        f"👤 **{st.session_state['student_name']}**"
    )

st.sidebar.write(
    f"🆔 Student ID: {st.session_state['student_id']}"
)

# -----------------------------
# Ask AI
# -----------------------------

if page == "📚 Ask AI":

    st.header("💬 Ask Your AI Teaching Assistant")

    st.write(
        "Ask questions from your educational study material."
    )

    question = st.text_area(
        "Your Question",
        placeholder="Example: What is supervised learning?"
    )

    if st.button("🤖 Ask AI"):

        if question.strip():

            student_id = st.session_state["student_id"]

            with st.spinner("Thinking..."):

                result = ask_rag(
                    question,
                    student_id
                )

            st.success("Answer generated successfully!")

            st.subheader("🤖 AI Answer")

            st.write(result["answer"])

            st.divider()

            st.subheader("📌 Detected Topic")

            st.write(result["topic"])

            st.divider()

            st.subheader("📚 Sources")

            for i, document in enumerate(result["sources"]):

                st.write(
                    f"**Source {i + 1}**"
                )

                st.write(
                    document.metadata
                )

        else:

            st.warning(
                "Please enter a question."
            )


# -----------------------------
# Adaptive Quiz
# -----------------------------

elif page == "📝 Quiz":

    st.header("📝 Adaptive Quiz")

    st.write(
        "Test your knowledge with dynamically adaptive questions."
    )

    student_id = st.session_state["student_id"]

    # -------------------------
    # Quiz Setup
    # -------------------------

    if not st.session_state["quiz_started"]:

        topic = st.selectbox(
            "Select Topic",
            [
                "Machine Learning",
                "Deep Learning",
                "Transformers"
            ]
        )

        if st.button("🚀 Start Quiz"):

            # Get initial difficulty from learner profile
            difficulty = get_adaptive_difficulty(
                student_id=student_id,
                topic=topic
            )

            # Retrieve educational content
            documents = retrieve_quiz_content(
                topic,
                k=5
            )

            # Initialize quiz session
            st.session_state["quiz_started"] = True
            st.session_state["quiz_topic"] = topic
            st.session_state["quiz_difficulty"] = difficulty
            st.session_state["quiz_documents"] = documents
            st.session_state["quiz_question_number"] = 1
            st.session_state["quiz_correct_answers"] = 0
            st.session_state["quiz_review"] = []
            st.session_state["quiz_previous_questions"] = []
            st.session_state["current_quiz"] = None
            st.session_state["quiz_answer_submitted"] = False
            st.session_state["quiz_finished"] = False

            st.rerun()

    # -------------------------
    # Quiz In Progress
    # -------------------------

    else:

        topic = st.session_state["quiz_topic"]

        difficulty = st.session_state[
            "quiz_difficulty"
        ]

        question_number = st.session_state[
            "quiz_question_number"
        ]

        total_questions = st.session_state[
            "quiz_total_questions"
        ]

        # -------------------------
        # Quiz Header
        # -------------------------

        st.subheader(
            f"{topic} — Question "
            f"{question_number} of {total_questions}"
        )

        st.info(
            f"Current Difficulty: **{difficulty}**"
        )

        # -------------------------
        # Generate Question
        # -------------------------

        if st.session_state["current_quiz"] is None:

            with st.spinner(
                "Generating adaptive question..."
            ):

                quiz = generate_quiz_question(
                    topic,
                    st.session_state["quiz_documents"],
                    question_number,
                    st.session_state[
                        "quiz_previous_questions"
                    ],
                    difficulty
                )

            # Validate generated question
            if not validate_quiz(quiz):

              quiz = None

              for attempt in range(3):

                  with st.spinner(
                      f"Generating a different question... "
                      f"Attempt {attempt + 1}/3"
                  ):

                      quiz = generate_quiz_question(
                          topic,
                          st.session_state["quiz_documents"],
                          question_number,
                          st.session_state[
                              "quiz_previous_questions"
                          ],
                          difficulty
                      )

                  if validate_quiz(quiz):
                      break

              if not validate_quiz(quiz):

                  st.error(
                      "Unable to generate a valid new question. "
                      "Please try again."
                  )

                  st.stop()

              st.session_state[
                  "current_quiz"
              ] = quiz

              st.session_state[
                  "quiz_previous_questions"
              ].append(
                  quiz["question"]
              )

              st.rerun()

            else:

                st.session_state[
                    "current_quiz"
                ] = quiz

                # Prevent repeated questions
                st.session_state[
                    "quiz_previous_questions"
                ].append(
                    quiz["question"]
                )

                st.rerun()

        # -------------------------
        # Display Current Question
        # -------------------------

        else:

            quiz = st.session_state[
                "current_quiz"
            ]

            st.write(
                f"### {quiz['question']}"
            )

            answer = st.radio(
                "Select your answer:",
                options=["A", "B", "C", "D"],
                format_func=lambda option:
                    f"{option}) "
                    f"{quiz['options'][option]}",
                key=f"answer_{question_number}"
            )

            # -------------------------
            # Submit Answer
            # -------------------------

            if not st.session_state[
                "quiz_answer_submitted"
            ]:

                if st.button("✅ Submit Answer"):

                    correct_answer = (
                        quiz["correct_answer"]
                        .strip()
                        .upper()
                    )

                    is_correct = (
                        answer == correct_answer
                    )

                    # -------------------------
                    # Result for Current Question
                    # -------------------------

                    if is_correct:

                        st.success(
                            "✅ Correct!"
                        )

                        st.session_state[
                            "quiz_correct_answers"
                        ] += 1

                    else:

                        st.error(
                            f"❌ Incorrect. "
                            f"Correct answer: "
                            f"{correct_answer}"
                        )

                    st.write(
                        f"**Your Answer:** "
                        f"{answer}) "
                        f"{quiz['options'][answer]}"
                    )

                    st.write(
                        f"**Correct Answer:** "
                        f"{correct_answer}) "
                        f"{quiz['options'][correct_answer]}"
                    )

                    st.write(
                        f"**Explanation:** "
                        f"{quiz['explanation']}"
                    )

                    # -------------------------
                    # Save Question Review
                    # -------------------------

                    st.session_state[
                        "quiz_review"
                    ].append({

                        "question":
                            quiz["question"],

                        "options":
                            quiz["options"],

                        "student_answer":
                            answer,

                        "correct_answer":
                            correct_answer,

                        "is_correct":
                            is_correct,

                        "explanation":
                            quiz["explanation"]

                    })

                    # -------------------------
                    # Adaptive Difficulty
                    # -------------------------

                    new_difficulty = (
                        adjust_difficulty(
                            difficulty,
                            is_correct
                        )
                    )

                    st.session_state[
                        "quiz_difficulty"
                    ] = new_difficulty

                    st.session_state[
                        "quiz_answer_submitted"
                    ] = True

                    st.rerun()

            # -------------------------
            # After Answer Submitted
            # -------------------------

            else:

                # -------------------------
                # Next Question
                # -------------------------

                if question_number < total_questions:

                    if st.button(
                        "➡️ Next Question"
                    ):

                        st.session_state[
                            "quiz_question_number"
                        ] += 1

                        st.session_state[
                            "current_quiz"
                        ] = None

                        st.session_state[
                            "quiz_answer_submitted"
                        ] = False

                        st.rerun()

                # -------------------------
                # Quiz Complete
                # -------------------------

                else:

                    correct_answers = (
                        st.session_state[
                            "quiz_correct_answers"
                        ]
                    )

                    score = (
                        correct_answers /
                        total_questions
                    ) * 100

                    st.success(
                        "🎉 Quiz Completed!"
                    )

                    # -------------------------
                    # Final Result
                    # -------------------------

                    st.subheader(
                        "📊 Your Result"
                    )

                    col1, col2 = st.columns(2)

                    with col1:

                        st.metric(
                            "Correct Answers",
                            f"{correct_answers}/"
                            f"{total_questions}"
                        )

                    with col2:

                        st.metric(
                            "Final Score",
                            f"{score:.1f}%"
                        )

                    # -------------------------
                    # Quiz Review
                    # -------------------------

                    st.divider()

                    st.subheader(
                        "📋 Quiz Review"
                    )

                    for i, review in enumerate(
                        st.session_state[
                            "quiz_review"
                        ],
                        start=1
                    ):

                        if review["is_correct"]:

                            status = "✅ Correct"

                        else:

                            status = "❌ Incorrect"

                        with st.expander(
                            f"Question {i} — {status}",
                            expanded=not review["is_correct"]
                        ):

                            st.write(
                                f"**Question:** "
                                f"{review['question']}"
                            )

                            st.write(
                                f"**Your Answer:** "
                                f"{review['student_answer']}) "
                                f"{review['options'][review['student_answer']]}"
                            )

                            st.write(
                                f"**Correct Answer:** "
                                f"{review['correct_answer']}) "
                                f"{review['options'][review['correct_answer']]}"
                            )

                            st.write(
                                f"**Explanation:** "
                                f"{review['explanation']}"
                            )

                    # -------------------------
                    # Save Quiz Result
                    # -------------------------

                    if not st.session_state[
                        "quiz_finished"
                    ]:

                        record_quiz_result(
                            student_id=student_id,
                            topic=topic,
                            total_questions=total_questions,
                            correct_answers=correct_answers
                        )

                        st.session_state[
                            "quiz_finished"
                        ] = True

                    # -------------------------
                    # Start New Quiz
                    # -------------------------

                    st.divider()

                    if st.button(
                        "🔄 Start New Quiz"
                    ):

                        st.session_state[
                            "quiz_started"
                        ] = False

                        st.session_state[
                            "quiz_finished"
                        ] = False

                        st.session_state[
                            "current_quiz"
                        ] = None

                        st.session_state[
                            "quiz_review"
                        ] = []

                        st.session_state[
                            "quiz_previous_questions"
                        ] = []

                        st.session_state[
                            "quiz_question_number"
                        ] = 1

                        st.session_state[
                            "quiz_correct_answers"
                        ] = 0

                        st.session_state[
                            "quiz_answer_submitted"
                        ] = False

                        st.rerun()


# -----------------------------
# Progress
# -----------------------------

elif page == "📈 My Progress":

    st.header("📈 My Learning Progress")

    student_id = st.session_state["student_id"]

    progress = get_student_progress(student_id)

    profile = progress["profile"]
    topics = progress["topics"]

    # -------------------------
    # Check Profile
    # -------------------------

    if profile is None:

        st.info(
            "Please start or load your learner profile first."
        )

    else:

        (
            name,
            level,
            total_questions,
            total_quizzes,
            average_score
        ) = profile

        # -------------------------
        # Overall Statistics
        # -------------------------

        col1, col2, col3, col4 = st.columns(4)

        with col1:

            st.metric(
                "Questions Asked",
                total_questions
            )

        with col2:

            st.metric(
                "Quiz Attempts",
                total_quizzes
            )

        with col3:

            st.metric(
                "Average Score",
                f"{average_score:.1f}%"
            )

        with col4:

            st.metric(
                "Learning Level",
                level
            )

        st.divider()

        # -------------------------
        # Topic Performance
        # -------------------------

        st.subheader("📊 Topic Performance")

        if topics:

            for topic_data in topics:

                (
                    topic,
                    questions_asked,
                    quiz_attempts,
                    topic_average,
                    best_score
                ) = topic_data

                st.write(
                    f"### 📚 {topic}"
                )

                col1, col2, col3, col4 = st.columns(4)

                with col1:

                    st.metric(
                        "Questions",
                        questions_asked
                    )

                with col2:

                    st.metric(
                        "Quiz Attempts",
                        quiz_attempts
                    )

                with col3:

                    st.metric(
                        "Average Score",
                        f"{topic_average:.1f}%"
                    )

                with col4:

                    st.metric(
                        "Best Score",
                        f"{best_score:.1f}%"
                    )

                # Progress bar
                st.progress(
                    min(
                        max(topic_average / 100, 0.0),
                        1.0
                    )
                )

                # Learning trend
                trend = get_progress_trend(
                    student_id,
                    topic
                )

                if trend == "Improving":

                    st.success(
                        "📈 Trend: Improving"
                    )

                elif trend == "Declining":

                    st.warning(
                        "📉 Trend: Declining"
                    )

                elif trend == "Stable":

                    st.info(
                        "➡️ Trend: Stable"
                    )

                else:

                    st.caption(
                        "Trend: Not enough quiz data"
                    )

                st.divider()

        else:

            st.info(
                "No topic progress available yet. "
                "Ask questions or attempt a quiz to "
                "build your learning profile."
            )

# -----------------------------
# Learner Profile
# -----------------------------

elif page == "👤 My Profile":

    st.header("👤 Learner Profile")

    student_id = st.session_state["student_id"]

    analysis = get_profile_analysis(student_id)

    if analysis is None:

        st.info(
            "Start or load your learner profile first."
        )

    else:

        profile = analysis["profile"]

        topics = analysis["topics"]

        strongest_topic = analysis[
            "strongest_topic"
        ]

        weakest_topic = analysis[
            "weakest_topic"
        ]

        (
            name,
            level,
            total_questions,
            total_quizzes,
            average_score
        ) = profile

        # -------------------------
        # Basic Information
        # -------------------------

        st.subheader("👤 Student Information")

        col1, col2 = st.columns(2)

        with col1:

            st.write(
                f"**Name:** {name}"
            )

            st.write(
                f"**Student ID:** {student_id}"
            )

        with col2:

            st.write(
                f"**Learning Level:** {level}"
            )

            st.write(
                f"**Average Score:** "
                f"{average_score:.1f}%"
            )

        st.divider()

        # -------------------------
        # Overall Statistics
        # -------------------------

        st.subheader(
            "📊 Overall Performance"
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                "Questions Asked",
                total_questions
            )

        with col2:

            st.metric(
                "Quiz Attempts",
                total_quizzes
            )

        with col3:

            st.metric(
                "Average Score",
                f"{average_score:.1f}%"
            )

        st.divider()

        # -------------------------
        # Topic Analysis
        # -------------------------

        st.subheader(
            "📚 Topic Analysis"
        )

        if topics:

            for topic_data in topics:

                (
                    topic,
                    questions_asked,
                    quiz_attempts,
                    topic_average,
                    best_score
                ) = topic_data

                trend = get_progress_trend(
                    student_id,
                    topic
                )

                with st.expander(
                    f"📘 {topic}"
                ):

                    col1, col2, col3 = st.columns(3)

                    with col1:

                        st.metric(
                            "Average Score",
                            f"{topic_average:.1f}%"
                        )

                    with col2:

                        st.metric(
                            "Best Score",
                            f"{best_score:.1f}%"
                        )

                    with col3:

                        st.metric(
                            "Quiz Attempts",
                            quiz_attempts
                        )

                    st.write(
                        f"**Questions Asked:** "
                        f"{questions_asked}"
                    )

                    if trend == "Improving":

                        st.success(
                            "📈 Performance Trend: Improving"
                        )

                    elif trend == "Declining":

                        st.warning(
                            "📉 Performance Trend: Declining"
                        )

                    elif trend == "Stable":

                        st.info(
                            "➡️ Performance Trend: Stable"
                        )

                    else:

                        st.caption(
                            "Performance Trend: "
                            "Not enough data"
                        )

        else:

            st.info(
                "No topic performance data available yet."
            )

        st.divider()

        # -------------------------
        # Learning Insights
        # -------------------------

        st.subheader(
            "🎯 Learning Insights"
        )

        if strongest_topic:

            st.success(
                f"💪 Strongest Topic: "
                f"**{strongest_topic}**"
            )

        if weakest_topic:

            st.warning(
                f"📖 Needs More Practice: "
                f"**{weakest_topic}**"
            )

        if not strongest_topic:

            st.info(
                "Complete quizzes to generate "
                "personalized learning insights."
            )


# -----------------------------
# Question History
# -----------------------------

elif page == "📜 My History":

    st.header("📜 My Question History")

    student_id = st.session_state["student_id"]
    student_name = st.session_state["student_name"]

    if student_name:

        history = get_question_history(student_id)

        if history:

            st.write(
                f"Questions previously asked by **{student_name}**:"
            )

            st.divider()

            for i, item in enumerate(history, start=1):

                question, topic, date = item

                st.subheader(f"Question {i}")

                st.write(f"**Question:** {question}")
                st.write(f"**Topic:** {topic}")
                st.caption(f"Asked on: {date}")

                st.divider()

        else:

            st.info(
                "No questions have been asked yet."
            )

    else:

        st.info(
            "Start a learning session to view your question history."
        )


# -----------------------------
# Teacher Dashboard
# -----------------------------

elif page == "👨‍🏫 Teacher Dashboard":

    st.header("👨‍🏫 Teacher / Admin Dashboard")

    st.write(
        "View overall learner activity and performance."
    )

    st.warning(
        "Teacher access is protected by a password."
    )

    password = st.text_input(
        "Teacher Password",
        type="password"
    )

    # Temporary password for local development
    TEACHER_PASSWORD = "teacher123"

    if password == TEACHER_PASSWORD:

        st.success("Teacher access granted.")

        students = get_all_students()

        if students:

            st.subheader("👥 Registered Learners")

            for student in students:

                (
                    student_id,
                    name,
                    level,
                    total_questions,
                    total_quizzes,
                    average_score
                ) = student

                with st.expander(
                    f"👤 {name} — ID: {student_id}"
                ):

                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        st.metric(
                            "Level",
                            level
                        )

                    with col2:
                        st.metric(
                            "Questions",
                            total_questions
                        )

                    with col3:
                        st.metric(
                            "Quiz Attempts",
                            total_quizzes
                        )

                    with col4:
                        st.metric(
                            "Average Score",
                            f"{average_score:.1f}%"
                        )

        else:

            st.info(
                "No learners have registered yet."
            )

    elif password:

        st.error("Incorrect teacher password.")


# -----------------------------
# Study Material
# -----------------------------

elif page == "📖 Study Material":

    st.header("📖 Educational Knowledge Base")

    st.write(
        "The AI Teaching Assistant currently uses the following study areas:"
    )

    st.success("📘 Machine Learning")
    st.success("🧠 Deep Learning")
    st.success("🔄 Transformers")