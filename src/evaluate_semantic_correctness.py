import json
from pathlib import Path

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


GROUND_TRUTH_FILE = Path("data/evaluation/ground_truth.json")
BASELINE_FILE = Path("data/evaluation/baseline_results.json")
ADAPTIVE_FILE = Path("data/evaluation/adaptive_results.json")

OUTPUT_FILE = Path(
    "data/evaluation/semantic_correctness_results.json"
)


# Load evaluation data
def load_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


ground_truth = load_json(GROUND_TRUTH_FILE)
baseline_results = load_json(BASELINE_FILE)
adaptive_results = load_json(ADAPTIVE_FILE)


# Load sentence embedding model
model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)


def calculate_semantic_coverage(answer, expected_points):
    """
    Measures how well the answer semantically covers
    the expected concepts.
    """

    # Split answer into sentences
    answer_sentences = [
        sentence.strip()
        for sentence in answer.replace("!", ".").replace("?", ".").split(".")
        if sentence.strip()
    ]

    if not answer_sentences:
        return 0.0, []

    answer_embeddings = model.encode(
        answer_sentences
    )

    matched_points = 0
    point_scores = []

    for point in expected_points:

        point_embedding = model.encode([point])

        similarities = cosine_similarity(
            point_embedding,
            answer_embeddings
        )[0]

        best_score = float(max(similarities))

        point_scores.append({
            "expected_point": point,
            "similarity": round(best_score, 4),
            "matched": best_score >= 0.50
        })

        if best_score >= 0.50:
            matched_points += 1

    coverage = (
        matched_points / len(expected_points)
    ) * 100

    return coverage, point_scores


results = []


for truth in ground_truth:

    question_id = truth["id"]

    baseline = next(
        item
        for item in baseline_results
        if item["id"] == question_id
    )

    adaptive = next(
        item
        for item in adaptive_results
        if item["id"] == question_id
    )

    baseline_score, baseline_points = (
        calculate_semantic_coverage(
            baseline["answer"],
            truth["expected_points"]
        )
    )

    adaptive_score, adaptive_points = (
        calculate_semantic_coverage(
            adaptive["answer"],
            truth["expected_points"]
        )
    )

    results.append({
        "id": question_id,
        "topic": truth["topic"],
        "question": truth["question"],
        "baseline_semantic_correctness": round(
            baseline_score, 2
        ),
        "adaptive_semantic_correctness": round(
            adaptive_score, 2
        ),
        "baseline_points": baseline_points,
        "adaptive_points": adaptive_points
    })


# Save detailed results
with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

    json.dump(
        results,
        file,
        indent=4,
        ensure_ascii=False
    )


# Calculate averages
baseline_average = sum(
    result["baseline_semantic_correctness"]
    for result in results
) / len(results)


adaptive_average = sum(
    result["adaptive_semantic_correctness"]
    for result in results
) / len(results)


print("\n" + "=" * 70)
print("SEMANTIC CORRECTNESS EVALUATION")
print("=" * 70)

for result in results:

    print(
        f"\nQuestion {result['id']}: "
        f"{result['topic']}"
    )

    print(
        f"Conventional RAG: "
        f"{result['baseline_semantic_correctness']:.2f}%"
    )

    print(
        f"Adaptive RAG: "
        f"{result['adaptive_semantic_correctness']:.2f}%"
    )


print("\n" + "=" * 70)
print("AVERAGE SEMANTIC CORRECTNESS")
print("=" * 70)

print(
    f"Conventional RAG: "
    f"{baseline_average:.2f}%"
)

print(
    f"Adaptive RAG: "
    f"{adaptive_average:.2f}%"
)

print(
    f"\nResults saved to: "
    f"{OUTPUT_FILE}"
)