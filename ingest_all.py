import os
import time
import uuid
import hashlib
import glob
from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from pinecone import Pinecone

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = "qanoon-index"

def ingest_directory(directory_path="laws"):
    print(f"--- Starting Bulk Law Ingestion from '{directory_path}' folder ---")
    
    # Find all PDFs and text files in the directory
    pdf_files = glob.glob(os.path.join(directory_path, "*.pdf"))
    txt_files = glob.glob(os.path.join(directory_path, "*.txt"))
    all_files = pdf_files + txt_files
    
    if not all_files:
        print(f"❌ No files found in the '{directory_path}' folder!")
        print("Please place your law PDFs or TXT files inside the folder and run this again.")
        return

    print(f"Found {len(all_files)} files to process.")
    
    documents = []
    for file_path in all_files:
        try:
            print(f"Reading: {file_path}")
            if file_path.endswith('.pdf'):
                loader = PyPDFLoader(file_path)
            else:
                loader = TextLoader(file_path, encoding="utf-8")
            documents.extend(loader.load())
        except Exception as e:
            print(f"Failed to read {file_path}: {e}")

    print("\nSplitting text into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,  # Slightly larger chunk size for massive law books
        chunk_overlap=100,
        separators=["\n\n", "\n", ".", " ", ""]
    )
    chunks = text_splitter.split_documents(documents)
    print(f"Created {len(chunks)} chunks from all files.")

    print("\nInitializing Embedding Model (Gemini)...")
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-2",
        google_api_key=GEMINI_API_KEY
    )

    print("\nUploading to Pinecone (this may take a while for large files)...")
    pc = Pinecone(api_key=PINECONE_API_KEY)
    index = pc.Index(PINECONE_INDEX_NAME)
    
    # We upload in batches of 100 to maximize efficiency and minimize API calls
    batch_size = 100
    START_BATCH = 229  # Set this to the batch number you want to resume from
    start_index = (START_BATCH - 1) * batch_size

    for i in range(start_index, len(chunks), batch_size):
        batch_chunks = chunks[i:i + batch_size]
        
        texts = []
        for chunk in batch_chunks:
            source = chunk.metadata.get("source", "Unknown Law Document")
            source_filename = os.path.basename(source)
            texts.append(f"Source: {source_filename}\n\n{chunk.page_content}")
            
        # Robust Retry Logic for Batch Embedding
        max_retries = 6
        for attempt in range(max_retries):
            try:
                # 🚀 This does 1 API call for all 100 chunks simultaneously!
                vecs = embeddings.embed_documents(texts)
                break
            except Exception as e:
                print(f"    ⚠️ Error encountered: {str(e)[:100]}... Sleeping for 60s. (Attempt {attempt+1}/{max_retries})")
                time.sleep(60)
        else:
            print("    ❌ Failed to embed batch after multiple retries. Skipping batch.")
            continue

        vectors = []
        for text, vec in zip(texts, vecs):
            # 🔐 Smart ID: Create a unique ID based on the text content itself.
            # If you re-upload the same batch, it will just overwrite the old one instead of creating duplicates!
            text_id = hashlib.md5(text.encode()).hexdigest()
            vectors.append({
                "id": text_id, 
                "values": vec, 
                "metadata": {"text": text}
            })
            
        if vectors:
            index.upsert(vectors=vectors)
            
        print(f"  ✅ Uploaded batch {i//batch_size + 1}/{(len(chunks) + batch_size - 1)//batch_size}")
        time.sleep(5) # Give the API a breather between batches

    print("\n✅ Success! All laws have been embedded and uploaded to Pinecone.")

if __name__ == "__main__":
    ingest_directory()
