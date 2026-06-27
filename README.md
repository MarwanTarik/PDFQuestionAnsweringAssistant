# AI Legal Question Answering Assistant

A professional, secure, and premium AI-powered legal document assistant. It leverages advanced Retrieval-Augmented Generation (RAG) to enable users to upload legal documents (PDF and DOCX formats), ask complex questions, and receive streaming answers grounded in document context with highlighted source citations.

---

## Technical Architecture

The application is built on a modern, decoupled stack using Streamlit for the user dashboard and FastAPI for the backend services.

```
       +------------------+
       |   Streamlit UI   | <--- Query parameter state persistence
       +------------------+
                |
                v  (HTTP API Client)
       +------------------+
       |   FastAPI App    |
       +------------------+
         /      |       \
        /       |        \
       v        v         v
  PostgreSQL  Qdrant    MinIO
  (Metadata)  (Vectors) (Raw Files)
```

- **Frontend**: Streamlit Dashboard featuring a premium dark interface, centered login/registration portal, ownable conversation rename controls, and dynamic file uploader reset keys.
- **Backend API**: FastAPI service managing authentication, conversation history, vector ingestion pipelines, and streaming LLM coordination.
- **Relational Metadata Database**: PostgreSQL (configured via SQLAlchemy ORM) for user details, session metadata, document registries, and historical message logging.
- **Vector Database**: Qdrant for fast indexing, semantic search, and retrieval of embedded document text segments.
- **Object Storage**: MinIO (S3-compatible API) storing uploaded PDF and DOCX files.
- **Generative AI & Embeddings**: Gemini API (`gemini-2.5-flash` for answering and `gemini-embedding-2` for embedding text segments).

---

## Architectural Diagrams

### Architecture Design
![Architecture Diagram](./assets/Architecture.png)

### RAG Pipeline Overview
![RAG Architecture](./assets/RAG-pipeline.png)

### Database Entity-Relationship Diagram (ERD)
![Entity Relationship Diagram](./assets/legal-rag-erd.png)

---

## Installation & Setup

### 1. Prerequisites
Ensure you have the following installed on your machine:
- [Docker & Docker Compose](https://www.docker.com/)
- [Python 3.12+](https://www.python.org/)
- [uv Package Manager](https://github.com/astral-sh/uv)

### 2. Launch Infrastructure Services
Spin up PostgreSQL, Qdrant, and MinIO storage services locally using Docker:
```bash
cd backend
docker compose up -d postgres qdrant minio
```

### 3. Run Backend API
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and configure your `.env` file:
   ```env
   DATABASE_URL=postgresql://postgres:postgres@localhost/pdfqa
   GEMINI_API_KEY=your_gemini_api_key_here
   QDRANT_URL=http://localhost:6333
   QDRANT_API_KEY=
   QDRANT_COLLECTION_NAME=pdfqa_collection
   MINIO_ENDPOINT=localhost:9000
   MINIO_ACCESS_KEY=minioadmin
   MINIO_SECRET_KEY=minioadmin
   MINIO_SECURE=False
   MINIO_BUCKET_NAME=pdfqa-bucket
   LOG_LEVEL=INFO
   ```
3. Start the FastAPI development server:
   ```bash
   uv run fastapi dev src/main.py
   ```

### 4. Run Frontend Dashboard
1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Create a `.env` file containing:
   ```env
   BACKEND_URL=http://localhost:8000
   ```
3. Start the Streamlit application:
   ```bash
   uv run streamlit run app.py
   ```

---

## Testing

Backend unit tests check authentication routes, conversations schemas, document uploads, and RAG flow. To execute them:
```bash
cd backend
uv run pytest
```