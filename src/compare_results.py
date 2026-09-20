import json
from pathlib import Path


BASELINE_FILE = Path("data/evaluation/baseline_results.json")
ADAPTIVE_FILE = Path("data/evaluation/adaptive_results.json")


with open(BASELINE_FILE, "r", encoding="utf-8") as file:
    baseline_results = json.load(file)

with open(ADAPTIVE_FILE, "r", encoding="utf-8") as file:
    adaptive_results = json.load(file)


print("\n" + "=" * 80)
print("CONVENTIONAL RAG vs ADAPTIVE RAG")
print("=" * 80)


for baseline, adaptive in zip(baseline_results, adaptive_results):

    print("\n" + "-" * 80)
    print(f"Question {baseline['id']}")
    print(f"Topic: {baseline['topic']}")
    print(f"Question: {baseline['question']}")

    print("\nCONVENTIONAL RAG:")
    print(baseline["answer"])

    print("\nADAPTIVE RAG:")
    print(adaptive["answer"])


print("\n" + "=" * 80)
print("COMPARISON COMPLETED")
print("=" * 80)