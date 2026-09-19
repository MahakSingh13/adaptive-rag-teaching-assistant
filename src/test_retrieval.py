from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

VECTORSTORE_PATH = "data/vectorstore"

#load same embedding model
embeddings = HuggingFaceEmbeddings(
   model_name = "sentence-transformers/all-MiniLM-L6-v2"
)

#load our saved FAISS database
vectorstore = FAISS.load_local(
  VECTORSTORE_PATH,
  embeddings,
  allow_dangerous_deserialization=True

)

#students question
query = "what is machine learning?"

#Retrive the top 3 most relevent chunks
results = vectorstore.similarity_search(
  query,
  k=3
)

#display results
for i, document in enumerate(results):

  print("\n" + "=" *70)
  print(f"RESULT {i+1}")
  print("=" * 70)

  print(document.page_content)

  print("\nSOURSE:")
  print(document.metadata)