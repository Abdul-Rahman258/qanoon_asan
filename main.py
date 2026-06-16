import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from pinecone import Pinecone

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = "qanoon-index"

# Initialize AI Clients
client = genai.Client(api_key=GEMINI_API_KEY)
pc = Pinecone(api_key=PINECONE_API_KEY)
index = pc.Index(PINECONE_INDEX_NAME)

app = FastAPI(title="Qanoon Asaan API")

# Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str

@app.post("/api/chat")
def chat_with_qanoon(request: ChatRequest):
    user_message = request.message
    
    try:
        # 1. Convert user question to vector
        embed_response = client.models.embed_content(
            model="models/gemini-embedding-2",
            contents=user_message
        )
        query_vector = embed_response.embeddings[0].values

        # 2. Search Pinecone for similar laws
        search_results = index.query(
            vector=query_vector,
            top_k=3,
            include_metadata=True
        )
        
        # Extract the text from the results
        retrieved_laws = ""
        for match in search_results.matches:
            if 'text' in match.metadata:
                retrieved_laws += match.metadata['text'] + "\n\n"

        # 3. Create the prompt for the AI
        system_prompt = f"""You are Qanoon Asaan, a helpful and expert legal assistant for the people of Pakistan.
Your goal is to answer the user's legal question in simple, easy-to-understand Roman Urdu. 
If the user's question is NOT about law or rights, politely refuse to answer.
IMPORTANT: You MUST base your legal advice ONLY on the following Pakistani law text. Do not invent laws.

[PAKISTANI LAWS EXTRACTED FOR THIS CASE]:
{retrieved_laws}

[USER'S QUESTION]:
{user_message}
"""
        
        # 4. Generate the final answer
        chat_response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=system_prompt,
        )
        
        return {"response": chat_response.text}

    except Exception as e:
        print(f"Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Sorry, our AI is currently busy. Please try again.")

@app.get("/")
def read_root():
    return {"message": "Welcome to Qanoon Asaan API"}
