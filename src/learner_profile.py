import os
import sqlite3
from pathlib import Path

DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", "data/learner.db")
)

def normalize_topic(topic):
    topic = topic.strip().lower()

    topic_map = {
        "deep learning": "Deep Learning",
        "machine learning": "Machine Learning",
        "transformers": "Transformers"
    }

    return topic_map.get(topic, topic.title())


def create_database():
    """Create the learner profile database and tables."""

    # Make sure the data folder exists
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Student profile table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_profile (
            student_id INTEGER PRIMARY KEY,
            name TEXT,
            level TEXT DEFAULT 'Beginner',
            total_questions INTEGER DEFAULT 0,
            total_quizzes INTEGER DEFAULT 0,
            average_score REAL DEFAULT 0.0
        )
    """)

    # Topic progress table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topic_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            topic TEXT,
            questions_asked INTEGER DEFAULT 0,
            quiz_attempts INTEGER DEFAULT 0,
            best_score REAL DEFAULT 0.0,
            average_score REAL DEFAULT 0.0,
            FOREIGN KEY (student_id)
                REFERENCES student_profile(student_id)
        )
    """)

    # Quiz results table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            topic TEXT,
            score REAL,
            total_questions INTEGER,
            correct_answers INTEGER,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id)
                REFERENCES student_profile(student_id)
        )
    """)
    # Question history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS question_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            question TEXT,
            topic TEXT,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id)
                REFERENCES student_profile(student_id)
        )
    """)


    connection.commit()
    connection.close()

    print("Learner profile database created successfully.")


def migrate_topic_names():
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    # Normalize existing quiz records
    cursor.execute(
        """
        UPDATE quiz_results
        SET topic = 'Deep Learning'
        WHERE LOWER(TRIM(topic)) = 'deep learning'
        """
    )

    # Remove old topic-progress entries for Deep Learning
    cursor.execute(
        """
        DELETE FROM topic_progress
        WHERE LOWER(TRIM(topic)) = 'deep learning'
        """
    )

    # Rebuild Deep Learning progress from quiz history
    cursor.execute(
        """
        SELECT
            student_id,
            COUNT(*),
            AVG(score),
            MAX(score)
        FROM quiz_results
        WHERE topic = 'Deep Learning'
        GROUP BY student_id
        """
    )

    results = cursor.fetchall()

    for student_id, attempts, average_score, best_score in results:

        cursor.execute(
            """
            INSERT INTO topic_progress
            (
                student_id,
                topic,
                questions_asked,
                quiz_attempts,
                best_score,
                average_score
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                'Deep Learning',
                0,
                attempts,
                best_score,
                average_score
            )
        )

    conn.commit()
    conn.close()

    print("Topic names migrated successfully.")


def get_adaptive_difficulty(student_id, topic):

    topic = normalize_topic(topic)

    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT average_score, quiz_attempts
        FROM topic_progress
        WHERE student_id = ? AND topic = ?
        """,
        (student_id, topic)
    )

    result = cursor.fetchone()

    conn.close()

    if result is None:
        print("\nNo previous quiz record found.")
        print("Adaptive Difficulty: Easy")
        return "Easy"

    average_score, quiz_attempts = result

    print(f"\nPrevious Quiz Attempts: {quiz_attempts}")
    print(f"Previous Average Score: {average_score:.2f}%")

    if average_score < 50:
        difficulty = "Easy"
    elif average_score <= 75:
        difficulty = "Medium"
    else:
        difficulty = "Hard"

    print(f"Adaptive Difficulty: {difficulty}")

    return difficulty


def reset_student_progress(student_id):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM quiz_results WHERE student_id = ?",
        (student_id,)
    )

    cursor.execute(
        "DELETE FROM topic_progress WHERE student_id = ?",
        (student_id,)
    )

    cursor.execute(
        """
        UPDATE student_profile
        SET total_questions = 0,
            total_quizzes = 0,
            average_score = 0
        WHERE student_id = ?
        """,
        (student_id,)
    )

    conn.commit()
    conn.close()

    print(f"Progress reset successfully for student {student_id}.")


if __name__ == "__main__":
    create_database()


def create_or_load_student(student_id, name):

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Check whether student already exists
    cursor.execute(
        """
        SELECT student_id, name, level
        FROM student_profile
        WHERE student_id = ?
        """,
        (student_id,)
    )

    student = cursor.fetchone()

    if student:
        # Existing student
        cursor.execute(
            """
            UPDATE student_profile
            SET name = ?
            WHERE student_id = ?
            """,
            (name, student_id)
        )

        connection.commit()
        connection.close()

        return {
            "student_id": student[0],
            "name": name,
            "level": student[2],
            "existing": True
        }

    # New student
    cursor.execute(
        """
        INSERT INTO student_profile
        (student_id, name, level)
        VALUES (?, ?, 'Beginner')
        """,
        (student_id, name)
    )

    connection.commit()
    connection.close()

    return {
        "student_id": student_id,
        "name": name,
        "level": "Beginner",
        "existing": False
    }


def record_question(student_id, topic, question=None):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Increase total question count
    cursor.execute("""
        UPDATE student_profile
        SET total_questions = total_questions + 1
        WHERE student_id = ?
    """, (student_id,))

    # Check if topic already exists
    cursor.execute("""
        SELECT id
        FROM topic_progress
        WHERE student_id = ? AND topic = ?
    """, (student_id, topic))

    existing_topic = cursor.fetchone()

    if existing_topic:
        cursor.execute("""
            UPDATE topic_progress
            SET questions_asked = questions_asked + 1
            WHERE student_id = ? AND topic = ?
        """, (student_id, topic))
    else:
        cursor.execute("""
            INSERT INTO topic_progress
            (student_id, topic, questions_asked)
            VALUES (?, ?, 1)
        """, (student_id, topic))

        # Store actual question in history
    if question:
        cursor.execute("""
            INSERT INTO question_history
            (student_id, question, topic)
            VALUES (?, ?, ?)
        """, (
            student_id,
            question,
            topic
        ))

    connection.commit()
    connection.close()

    print(f"Question recorded: {topic}")




def record_quiz_result(student_id, topic, total_questions, correct_answers):

    topic = normalize_topic(topic)

    score = (correct_answers / total_questions) * 100

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Store quiz result
    cursor.execute("""
        INSERT INTO quiz_results
        (student_id, topic, score, total_questions, correct_answers)
        VALUES (?, ?, ?, ?, ?)
    """, (
        student_id,
        topic,
        score,
        total_questions,
        correct_answers
    ))

    # Update total quiz count
    cursor.execute("""
        UPDATE student_profile
        SET total_quizzes = total_quizzes + 1
        WHERE student_id = ?
    """, (student_id,))

    # Calculate topic average and best score
    cursor.execute("""
        SELECT AVG(score), MAX(score)
        FROM quiz_results
        WHERE student_id = ? AND topic = ?
    """, (student_id, topic))

    topic_result = cursor.fetchone()

    average_score = topic_result[0]
    best_score = topic_result[1]

    # Check whether topic already exists
    cursor.execute("""
        SELECT id
        FROM topic_progress
        WHERE student_id = ? AND topic = ?
    """, (student_id, topic))

    existing_topic = cursor.fetchone()

    if existing_topic:
        cursor.execute("""
            UPDATE topic_progress
            SET quiz_attempts = quiz_attempts + 1,
                average_score = ?,
                best_score = ?
            WHERE student_id = ? AND topic = ?
        """, (
            average_score,
            best_score,
            student_id,
            topic
        ))
    else:
        cursor.execute("""
            INSERT INTO topic_progress
            (student_id, topic, quiz_attempts, average_score, best_score)
            VALUES (?, ?, 1, ?, ?)
        """, (
            student_id,
            topic,
            average_score,
            best_score
        ))

    # Calculate overall average
    cursor.execute("""
        SELECT AVG(score)
        FROM quiz_results
        WHERE student_id = ?
    """, (student_id,))

    overall_average = cursor.fetchone()[0]

    # Update student profile
    cursor.execute("""
        UPDATE student_profile
        SET average_score = ?
        WHERE student_id = ?
    """, (overall_average, student_id))

    connection.commit()
    connection.close()

    new_level = update_learner_level(student_id)
    print(f"Learner Level Updated: {new_level}")

    print(f"Quiz recorded: {topic} - {score:.2f}%")
    print(f"Topic Average: {average_score:.2f}%")
    print(f"Best Score: {best_score:.2f}%")
    print(f"Overall Average: {overall_average:.2f}%")


def update_learner_level(student_id):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT average_score
        FROM student_profile
        WHERE student_id = ?
        """,
        (student_id,)
    )

    result = cursor.fetchone()

    if result is None:
        conn.close()
        return None

    average_score = result[0]

    if average_score < 50:
        level = "Beginner"
    elif average_score <= 75:
        level = "Intermediate"
    else:
        level = "Advanced"

    cursor.execute(
        """
        UPDATE student_profile
        SET level = ?
        WHERE student_id = ?
        """,
        (level, student_id)
    )

    conn.commit()
    conn.close()

    return level



#generating progress tracking
def generate_progress_report(student_id):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Get student information
    cursor.execute("""
        SELECT student_id, name, level,
               total_questions, total_quizzes, average_score
        FROM student_profile
        WHERE student_id = ?
    """, (student_id,))

    student = cursor.fetchone()

    if not student:
        print("Student not found.")
        connection.close()
        return

    print("\n" + "=" * 50)
    print("        STUDENT PROGRESS REPORT")
    print("=" * 50)

    print(f"Student ID       : {student[0]}")
    print(f"Name             : {student[1]}")
    print(f"Level            : {student[2]}")
    print(f"Total Questions  : {student[3]}")
    print(f"Total Quizzes    : {student[4]}")
    print(f"Overall Average  : {student[5]:.2f}%")

    # Get topic-wise performance
    cursor.execute("""
        SELECT topic, questions_asked,
               quiz_attempts, average_score, best_score
        FROM topic_progress
        WHERE student_id = ?
    """, (student_id,))

    topics = cursor.fetchall()

    print("\n" + "-" * 50)
    print("TOPIC-WISE PERFORMANCE")
    print("-" * 50)

    for topic in topics:
        print(f"\nTopic            : {topic[0]}")
        print(f"Questions Asked  : {topic[1]}")
        print(f"Quiz Attempts    : {topic[2]}")
        print(f"Average Score    : {topic[3]:.2f}%")
        print(f"Best Score       : {topic[4]:.2f}%")

        trend = get_progress_trend(student_id, topic[0])
        print(f"Progress Trend : {trend}")

    

    print("\n" + "-" * 70)
    print("RECENT QUIZ HISTORY")
    print("-" * 70)

    cursor.execute(
        """
        SELECT topic, score, total_questions, correct_answers, date
        FROM quiz_results
        WHERE student_id = ?
        ORDER BY id DESC
        """,
        (student_id,)
    )

    quiz_history = cursor.fetchall()

    if not quiz_history:
        print("No quiz history available.")

    else:
        for i, quiz in enumerate(quiz_history, start=1):
            topic, score, total_questions, correct_answers, date = quiz

            print(f"\nQuiz {i}")
            print(f"Topic           : {topic}")
            print(f"Score           : {score:.2f}%")
            print(f"Correct Answers : {correct_answers}/{total_questions}")
            print(f"Date            : {date}")

    connection.close()

def get_progress_trend(student_id, topic):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT score
        FROM quiz_results
        WHERE student_id = ? AND topic = ?
        ORDER BY id DESC
        LIMIT 3
        """,
        (student_id, topic)
    )

    results = cursor.fetchall()
    conn.close()

    scores = [row[0] for row in results]

    if len(scores) < 2:
        return "Not enough data"

    recent_score = scores[0]
    previous_score = scores[1]

    difference = recent_score - previous_score

    if difference >= 10:
        return "Improving"

    elif difference <= -10:
        return "Declining"

    else:
        return "Stable"



def get_learner_context(student_id, topic):

    topic = normalize_topic(topic)

    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT level, total_questions, total_quizzes, average_score
        FROM student_profile
        WHERE student_id = ?
        """,
        (student_id,)
    )

    student = cursor.fetchone()

    cursor.execute(
        """
        SELECT questions_asked, quiz_attempts, average_score, best_score
        FROM topic_progress
        WHERE student_id = ? AND topic = ?
        """,
        (student_id, topic)
    )

    topic_data = cursor.fetchone()

    conn.close()

    if student is None:
        return None

    level, total_questions, total_quizzes, overall_average = student

    if topic_data:
        questions_asked, quiz_attempts, topic_average, best_score = topic_data
    else:
        questions_asked = 0
        quiz_attempts = 0
        topic_average = 0
        best_score = 0

    return {
        "level": level,
        "total_questions": total_questions,
        "total_quizzes": total_quizzes,
        "overall_average": overall_average,
        "topic": topic,
        "questions_asked": questions_asked,
        "quiz_attempts": quiz_attempts,
        "topic_average": topic_average,
        "best_score": best_score
    }


def get_question_history(student_id):

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT question, topic, date
        FROM question_history
        WHERE student_id = ?
        ORDER BY id DESC
        """,
        (student_id,)
    )

    history = cursor.fetchall()

    connection.close()

    return history



def get_all_students():

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            student_id,
            name,
            level,
            total_questions,
            total_quizzes,
            average_score
        FROM student_profile
        ORDER BY student_id
        """
    )

    students = cursor.fetchall()

    connection.close()

    return students


def get_student_progress(student_id):

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Get overall student profile
    cursor.execute(
        """
        SELECT
            name,
            level,
            total_questions,
            total_quizzes,
            average_score
        FROM student_profile
        WHERE student_id = ?
        """,
        (student_id,)
    )

    profile = cursor.fetchone()

    # Get topic-wise progress
    cursor.execute(
        """
        SELECT
            topic,
            questions_asked,
            quiz_attempts,
            average_score,
            best_score
        FROM topic_progress
        WHERE student_id = ?
        ORDER BY topic
        """,
        (student_id,)
    )

    topics = cursor.fetchall()

    connection.close()

    return {
        "profile": profile,
        "topics": topics
    }


def get_profile_analysis(student_id):

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Overall profile
    cursor.execute(
        """
        SELECT
            name,
            level,
            total_questions,
            total_quizzes,
            average_score
        FROM student_profile
        WHERE student_id = ?
        """,
        (student_id,)
    )

    profile = cursor.fetchone()

    # Topic performance
    cursor.execute(
        """
        SELECT
            topic,
            questions_asked,
            quiz_attempts,
            average_score,
            best_score
        FROM topic_progress
        WHERE student_id = ?
        ORDER BY average_score DESC
        """,
        (student_id,)
    )

    topics = cursor.fetchall()

    connection.close()

    if profile is None:
        return None

    # Find strongest and weakest topic
    strongest_topic = None
    weakest_topic = None

    topics_with_scores = [
        topic for topic in topics
        if topic[3] is not None
    ]

    if topics_with_scores:

        strongest_topic = max(
            topics_with_scores,
            key=lambda x: x[3]
        )[0]

        weakest_topic = min(
            topics_with_scores,
            key=lambda x: x[3]
        )[0]

    return {
        "profile": profile,
        "topics": topics,
        "strongest_topic": strongest_topic,
        "weakest_topic": weakest_topic
    }