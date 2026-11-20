from pathlib import Path
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

load_dotenv()

KB_DIR = Path("data/kb_docs")
DB_DIR = "data/chroma_db"

emb = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

def load_docs():
    docs = []
    for f in KB_DIR.glob("*.txt"):
        text = f.read_text(encoding="utf-8")
        meta = {"source": f.name}
        for line in text.splitlines()[:3]:      # Title, Category, Severity
            key, _, value = line.partition(":")
            meta[key.strip().lower()] = value.strip()
        docs.append(Document(page_content=text, metadata=meta))
    return docs

def get_vectorstore():
    return Chroma(persist_directory=DB_DIR, embedding_function=emb, collection_name="it_kb")

if __name__ == "__main__":
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(load_docs())
    Chroma.from_documents(chunks, emb, persist_directory=DB_DIR, collection_name="it_kb")
    print(f"Stored {len(chunks)} chunks")