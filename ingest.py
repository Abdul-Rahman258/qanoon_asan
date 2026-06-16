import os
import uuid
from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from pinecone import Pinecone

# Load API keys from .env file
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = "qanoon-index"

def ingest_data():
    print("1. Loading document...")
    loader = TextLoader("sample_law.txt", encoding="utf-8")
    documents = loader.load()

    print("2. Splitting text into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", ".", " ", ""]
    )
    chunks = text_splitter.split_documents(documents)
    print(f"   Created {len(chunks)} chunks.")

    print("3. Initializing Embedding Model (Gemini)...")
    # We use Google's embedding model to convert text to vectors
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-2",
        google_api_key=GEMINI_API_KEY
    )

    print("4. Uploading to Pinecone...")
    # Initialize Pinecone
    pc = Pinecone(api_key=PINECONE_API_KEY)
    
    # Check if index exists
    if PINECONE_INDEX_NAME not in pc.list_indexes().names():
        print(f"ERROR: Pinecone index '{PINECONE_INDEX_NAME}' does not exist.")
        print(f"Please create it in the Pinecone Dashboard with Dimension=768 and Metric=cosine")
        return

    index = pc.Index(PINECONE_INDEX_NAME)
    
    print("   Generating vectors and upserting...")
    vectors = []
    for chunk in chunks:
        # Embed each chunk
        vec = embeddings.embed_query(chunk.page_content)
        vectors.append({
            "id": str(uuid.uuid4()), 
            "values": vec, 
            "metadata": {"text": chunk.page_content}
        })
    
    # Upsert to Pinecone
    index.upsert(vectors=vectors)
    print("✅ Success! The laws have been successfully embedded and uploaded to your Pinecone Cloud Database.")

if __name__ == "__main__":
    ingest_data()
