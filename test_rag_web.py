from src.rag import ask_rag

result = ask_rag(
    "What is machine learning?",
    1
)

print("\nANSWER:")
print(result["answer"])

print("\nTOPIC:")
print(result["topic"])

print("\nSOURCES:")
for source in result["sources"]:
    print(source.metadata)