from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

DOCUMENTS_PATH = Path("data/documents")
VECTORSTORE_PATH = "data/vectorstore"

DOCUMENTS_PATH = Path("data/documents")

#loading documents
def load_documents():
  documents = []

  pdf_files = list(DOCUMENTS_PATH.glob("*.pdf"))
  print(f"Found {len(pdf_files)} PDF files.")

  for pdf_file in pdf_files:
    print(f"Loading: {pdf_file.name}")
    loader = PyPDFLoader(str(pdf_file))
    docs = loader.load()

    documents.extend(docs)
  print(f"Total pages Loaded: {len(documents)}")

  return documents

#Creating Chunks
def split_documents(documents):
  splitter = RecursiveCharacterTextSplitter(
    chunk_size = 800,
    chunk_overlap = 100
  )
  chunks = splitter.split_documents(documents)
  print(f"Created {len(chunks)} chunks. ")

  return chunks

def create_vectorstore(chunks):
  print("Create embeddings...")
#Creating embeddings
  embeddings = HuggingFaceEmbeddings(
    model_name = "sentence-transformers/all-MiniLM-L6-v2"
)
  print("Creating FAISS vector database...")

  vectorstore = FAISS.from_documents(
    chunks,
    embeddings
    )

  vectorstore.save_local(VECTORSTORE_PATH)
  print("Vector database saved successfully. ")

if __name__ == "__main__":
  documents = load_documents()

  chunks = split_documents(documents)
  create_vectorstore(chunks)