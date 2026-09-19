import sqlite3
from pathlib import Path
from learner_profile import record_quiz_result, record_question, generate_progress_report
from learner_profile import reset_student_progress
from learner_profile import get_learner_context

DATABASE_PATH = Path("data/learner.db")


def add_student(student_id, name, level="Beginner"):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO student_profile
        (student_id, name, level)
        VALUES (?, ?, ?)
    """, (student_id, name, level))

    connection.commit()
    connection.close()

    print("Student profile added successfully.")


def view_student(student_id):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM student_profile
        WHERE student_id = ?
    """, (student_id,))

    student = cursor.fetchone()

    connection.close()

    if student:
        print("\n" + "=" * 50)
        print("STUDENT PROFILE")
        print("=" * 50)
        print(f"Student ID       : {student[0]}")
        print(f"Name             : {student[1]}")
        print(f"Level            : {student[2]}")
        print(f"Total Questions  : {student[3]}")
        print(f"Total Quizzes    : {student[4]}")
        print(f"Average Score    : {student[5]}")

    else:
        print("Student not found.")


def record_question(student_id, topic):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Update total questions for student
    cursor.execute("""
        UPDATE student_profile
        SET total_questions = total_questions + 1
        WHERE student_id = ?
    """, (student_id,))

    # Check whether topic already exists
    cursor.execute("""
        SELECT id
        FROM topic_progress
        WHERE student_id = ? AND topic = ?
    """, (student_id, topic))

    existing_topic = cursor.fetchone()

    if existing_topic:
        # Topic already exists → increase question count
        cursor.execute("""
            UPDATE topic_progress
            SET questions_asked = questions_asked + 1
            WHERE student_id = ? AND topic = ?
        """, (student_id, topic))

    else:
        # New topic → create topic record
        cursor.execute("""
            INSERT INTO topic_progress
            (student_id, topic, questions_asked)
            VALUES (?, ?, 1)
        """, (student_id, topic))

    connection.commit()
    connection.close()

    print(f"Question recorded: {topic}")


if __name__ == "__main__":

    # Create a test student
    add_student(
        student_id=1,
        name="Test Student",
        level="Beginner"
    )

    # Display the profile
    view_student(1)

    record_question(1, "Machine Learning")
    record_question(1, "Machine Learning")

    # record_quiz_result(
    # student_id=1,
    # topic="Deep Learning",
    # total_questions=10,
    # correct_answers=8
# )

    view_student(1)

    generate_progress_report(1)
    # reset_student_progress(1)



learner_context = get_learner_context(
    student_id=1,
    topic="deep learning"
)

print("\n" + "=" * 70)
print("LEARNER CONTEXT")
print("=" * 70)

print(learner_context)













