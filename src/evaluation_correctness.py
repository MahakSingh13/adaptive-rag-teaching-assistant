import json
from pathlib import Path


GROUND_TRUTH_FILE = Path("data/evaluation/ground_truth.json")
BASELINE_FILE = Path("data/evaluation/baseline_results.json")
ADAPTIVE_FILE = Path("data/evaluation/adaptive_results.json")

OUTPUT_FILE = Path("data/evaluation/correctness_results.json")


def load_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def calculate_coverage(answer, expected_points):
    answer_lower = answer.lower()

    matched_points = 0

    for point in expected_points:

        # Basic keyword-based matching.
        # We will improve this later with semantic evaluation.
        keywords = [
            word.lower()
            for word in point.split()
            if len(word) > 4
        ]

        matches = sum(
            1
            for keyword in keywords
            if keyword in answer_lower
        )

        if matches >= max(1, len(keywords) // 3):
            matched_points += 1

    total_points = len(expected_points)

    if total_points == 0:
        return 0.0

    return (matched_points / total_points) * 100


ground_truth = load_json(GROUND_TRUTH_FILE)
baseline_results = load_json(BASELINE_FILE)
adaptive_results = load_json(ADAPTIVE_FILE)


results = []


for truth in ground_truth:

    question_id = truth["id"]
    expected_points = truth["expected_points"]

    baseline = next(
        item for item in baseline_results
        if item["id"] == question_id
    )

    adaptive = next(
        item for item in adaptive_results
        if item["id"] == question_id
    )

    baseline_score = calculate_coverage(
        baseline["answer"],
        expected_points
    )

    adaptive_score = calculate_coverage(
        adaptive["answer"],
        expected_points
    )

    results.append({
        "id": question_id,
        "topic": truth["topic"],
        "question": truth["question"],
        "baseline_correctness": round(baseline_score, 2),
        "adaptive_correctness": round(adaptive_score, 2)
    })


with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

    json.dump(
        results,
        file,
        indent=4,
        ensure_ascii=False
    )


print("\n" + "=" * 70)
print("CORRECTNESS EVALUATION")
print("=" * 70)

for result in results:

    print(
        f"\nQuestion {result['id']}: "
        f"{result['topic']}"
    )

    print(
        f"Conventional RAG: "
        f"{result['baseline_correctness']:.2f}%"
    )

    print(
        f"Adaptive RAG: "
        f"{result['adaptive_correctness']:.2f}%"
    )


baseline_average = sum(
    result["baseline_correctness"]
    for result in results
) / len(results)


adaptive_average = sum(
    result["adaptive_correctness"]
    for result in results
) / len(results)


print("\n" + "=" * 70)
print("AVERAGE CORRECTNESS")
print("=" * 70)

print(
    f"Conventional RAG: {baseline_average:.2f}%"
)

print(
    f"Adaptive RAG: {adaptive_average:.2f}%"
)

print(f"\nResults saved to: {OUTPUT_FILE}")