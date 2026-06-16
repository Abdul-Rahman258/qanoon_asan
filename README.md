# ⚖️ Qanoon Asan (Law Made Easy)

Qanoon Asan is an advanced **Retrieval-Augmented Generation (RAG)** system designed to democratize access to legal documents and make complex legal acts easy to understand through conversational AI.

This backend pipeline scrapes, ingests, and processes massive legal PDF documents, converting them into vector embeddings stored in a highly scalable vector database.

## 🚀 Key Capabilities
- **Document Scraping & Ingestion**: Automated scraping of legal documents and PDF parsing (`scraper.py`, `ingest.py`).
- **Vector Database**: Integration with **Pinecone** for extremely fast semantic search (`check_pinecone_stats.py`).
- **LLM Question-Answering**: Powered by Large Language Models to read the retrieved legal texts and answer user questions accurately.

## 🛠️ Architecture
- Python 3
- Pinecone (Vector Database)
- LangChain / LLM APIs
- PDF Processing Libraries

## 🚧 Status
*Build in Public - Active Development*
