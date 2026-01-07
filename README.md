# 🏛️ LawRAG

**AI-Powered Legal Research Assistant with Retrieval-Augmented Generation**

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![Next.js](https://img.shields.io/badge/Next.js-15-black.svg)](https://nextjs.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-RAG-green.svg)](https://langchain-ai.github.io/langgraph/)

LawRAG is a full-stack legal document intelligence platform that uses advanced RAG (Retrieval-Augmented Generation) techniques to answer legal questions based on your uploaded documents.

---

## ✨ Features

### 🔍 **Advanced RAG Pipeline**
- **Hybrid Search**: Combines dense vectors (Legal-BERT) + sparse vectors (BM25) with Reciprocal Rank Fusion
- **Legal-Domain Embeddings**: Uses `nlpaueb/legal-bert-base-uncased` trained on legal corpora
- **Smart Chunking**: Recursive text splitter respects paragraph/sentence boundaries
- **Context Filtering**: Drops low-relevance chunks, limits token context

### 🧠 **LangGraph Orchestration**
3-node pipeline: `analyze_query → retrieve → generate`
- Query classification (factual/procedural/analytical)
- Key legal term extraction
- Hallucination detection with confidence scoring

### 🤖 **Multi-Model LLM Support**
- Google Gemini (gemini-2.5-flash, gemini-2.0-flash)
- OpenAI (GPT-4o, GPT-4o-mini)
- Anthropic Claude (Claude 3.5 Sonnet)
- Ollama (Local: Llama3.2, Mistral)

### 📄 **Document Processing**
- PDF, DOCX, TXT support
- OCR fallback for scanned documents
- Async background processing

### 💬 **Modern Chat Interface**
- ChatGPT/Gemini-style UI
- LaTeX & Markdown rendering
- Confidence scores per response
- Chat session persistence

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | Next.js 15, React 19, TypeScript, TailwindCSS, Framer Motion |
| **Backend** | FastAPI, Python 3.11+, SQLModel, LangGraph |
| **Vector DB** | Qdrant (local file storage) |
| **Embeddings** | Legal-BERT (768-dim) + BM25 Sparse |
| **LLMs** | LangChain (Gemini, OpenAI, Claude, Ollama) |
| **Storage** | MinIO (S3-compatible) |
| **Auth** | JWT with bcrypt password hashing |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- MinIO server (or S3-compatible storage)

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/LawRAG.git
cd LawRAG
```

### 2. Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Create .env file
copy .env.example .env  # Then edit with your API keys
```

### 3. Frontend Setup
```bash
cd frontend
npm install
```

### 4. Environment Variables
Create `backend/.env`:
```env
# Required
DATABASE_URL=sqlite:///./lawrag.db
SECRET_KEY=your-secret-key-here
GEMINI_API_KEY=your-gemini-api-key

# Optional LLM Providers
OPENAI_API_KEY=your-openai-key
ANTHROPIC_API_KEY=your-anthropic-key
OLLAMA_BASE_URL=http://localhost:11434

# Storage (MinIO)
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=lawrag-documents
```

### 5. Run the Application
```bash
# From project root
.\run_app.bat  # Windows

# Or manually:
# Terminal 1 - Backend
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2 - Frontend
cd frontend && npm run dev
```

### 6. Access
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000/docs

---

## 📁 Project Structure

```
LawRAG/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/    # API routes (auth, chat, documents)
│   │   ├── core/                # Core modules
│   │   │   ├── embedding.py     # Legal-BERT embeddings (768-dim)
│   │   │   ├── sparse_embedding.py  # BM25 sparse vectors
│   │   │   ├── vector_db.py     # Qdrant hybrid search
│   │   │   ├── rag_graph.py     # LangGraph 3-node pipeline
│   │   │   ├── llm_providers.py # Multi-model LLM factory
│   │   │   └── parsers.py       # PDF/DOCX/TXT parsing
│   │   ├── models/              # SQLModel schemas
│   │   └── db/                  # Database session
│   └── requirements.txt
├── frontend/
│   ├── app/                     # Next.js App Router pages
│   ├── components/              # React components
│   └── context/                 # Auth context
└── run_app.bat                  # Quick start script
```

---

## 🔧 RAG Pipeline Details

### Embedding Model
```python
# Legal-BERT: Trained on EU legislation, US court cases, contracts
Model: nlpaueb/legal-bert-base-uncased
Dimensions: 768
```

### Hybrid Search
```python
# Combines semantic + keyword matching
Dense:  Legal-BERT embeddings (cosine similarity)
Sparse: BM25 via fastembed (IDF-weighted)
Fusion: Reciprocal Rank Fusion (RRF)
```

### LangGraph Flow
```
┌─────────────────┐     ┌──────────┐     ┌──────────┐
│  analyze_query  │ ──► │ retrieve │ ──► │ generate │
│  - Query type   │     │  - Hybrid│     │  - LLM   │
│  - Key terms    │     │  - Filter│     │  - Legal │
│  - Complexity   │     │  - Limit │     │  - Prompt│
└─────────────────┘     └──────────┘     └──────────┘
```

---

## 📋 Sample Documents for Testing

1. **Constitution of India** - [Download](https://legislative.gov.in/constitution-of-india/)
2. **Indian Penal Code** - [Download](https://legislative.gov.in/sites/default/files/A1860-45.pdf)
3. **US Constitution** - [Download](https://www.archives.gov/founding-docs/constitution-transcript)
4. **Sample Court Judgments** - [Indian SC](https://main.sci.gov.in/judgments)

---

## 🧪 Example Queries

After uploading documents, try:
- *"What are the fundamental rights under Article 19?"*
- *"Explain the procedure for filing a PIL"*
- *"What is the punishment for defamation under IPC?"*
- *"How is bail granted in non-bailable offenses?"*

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**Madhur Prajapati**

- Built as a legal research tool demonstrating advanced RAG techniques
- Uses state-of-the-art hybrid retrieval and multi-model LLM support

---

<p align="center">
  <b>⚖️ Making Legal Research Accessible with AI ⚖️</b>
</p>
