import json
from pathlib import Path


EVALUATION_PATH = Path("data/evaluation")

CORRECTNESS_FILE = EVALUATION_PATH / "correctness_results.json"
SEMANTIC_FILE = EVALUATION_PATH / "semantic_correctness_results.json"


def load_results(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


correctness_results = load_results(CORRECTNESS_FILE)
semantic_results = load_results(SEMANTIC_FILE)


def calculate_average(results, key):
    values = []

    for result in results:
        values.append(result[key])

    if not values:
        return 0

    return sum(values) / len(values)


baseline_correctness = calculate_average(
    correctness_results,
    "baseline_correctness"
)

adaptive_correctness = calculate_average(
    correctness_results,
    "adaptive_correctness"
)

baseline_semantic = calculate_average(
    semantic_results,
    "baseline_semantic_correctness"
)

adaptive_semantic = calculate_average(
    semantic_results,
    "adaptive_semantic_correctness"
)


print("\n" + "=" * 80)
print("FINAL EVALUATION RESULTS")
print("=" * 80)

print("\nCORRECTNESS")
print("-" * 80)

print(f"Conventional RAG : {baseline_correctness:.2f}%")
print(f"Adaptive RAG     : {adaptive_correctness:.2f}%")

print("\nSEMANTIC CORRECTNESS")
print("-" * 80)

print(f"Conventional RAG : {baseline_semantic:.2f}%")
print(f"Adaptive RAG     : {adaptive_semantic:.2f}%")

print("\nIMPROVEMENT")
print("-" * 80)

correctness_improvement = adaptive_correctness - baseline_correctness
semantic_improvement = adaptive_semantic - baseline_semantic

print(f"Correctness Improvement       : {correctness_improvement:.2f}%")
print(f"Semantic Correctness Improvement: {semantic_improvement:.2f}%")

print("\n" + "=" * 80)
print("FINAL RESULTS GENERATED")
print("=" * 80)