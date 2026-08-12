# 🏥 Health AI Chatbot - Backend Service

A high-performance, asynchronous FastAPI backend powering an intelligent Healthcare AI assistant. Built with **Retrieval-Augmented Generation (RAG)**, **Qdrant Vector Database**, **Redis Caching**, **MongoDB Chat History**, **OCR Document Processing**, **OpenFDA & OpenWeather Services**, and **Firebase Authentication**.

---

## 🚀 Features

- **FastAPI REST API**: High-speed, async Python web framework with auto-generated Swagger UI (`/docs`).
- **Retrieval-Augmented Generation (RAG)**: Context-aware AI response generation using custom prompt templates and vector retrieval.
- **Qdrant Vector Store**: Dense vector embedding indexing for document search and semantic similarity matching.
- **Multimodal Document & OCR Processing**: Ingestion of PDFs, images, DOCX, and text files using PyMuPDF, PyPDF, Tesseract OCR, and custom text splitters.
- **Redis Cache & Mongo History**: Fast response caching via Redis and persistent chat session history stored in MongoDB Atlas.
- **Medical & Environmental Integrations**:
  - **OpenFDA**: Real-time drug safety, recall, label, and adverse event queries.
  - **OpenWeather**: Weather alerts and environmental health impact warnings.
- **Firebase Authentication**: Secure user authentication and token verification.
- **Web Scraping**: Playwright & BeautifulSoup based web scraper for active health reference gathering.

---

## 📁 Directory Structure

```text
backend/
├── app/
│   ├── api/
│   │   ├── auth.py            # Firebase authentication routes
│   │   ├── chat.py            # RAG chat & message handling endpoints
│   │   ├── health.py          # API health check endpoint
│   │   └── upload.py          # File upload & document processing endpoints
│   ├── config/                # Environment & app configuration
│   ├── rag/
│   │   ├── chat_history.py    # MongoDB chat history manager
│   │   ├── embedding.py       # SentenceTransformers / FastEmbed embeddings
│   │   ├── generator.py       # LLM generation (Groq / Gemini / OpenAI)
│   │   ├── log.py             # Logging utilities
│   │   ├── ocr.py             # Image/PDF OCR text extraction
│   │   ├── pdf_loader.py      # Document loading utilities
│   │   ├── prompt_templates.py# Healthcare prompt templates
│   │   ├── redis_cache.py     # Redis semantic/query caching
│   │   ├── retriever.py       # Qdrant context retriever
│   │   ├── scraper.py         # Playwright & BS4 medical web scraper
│   │   ├── text_splitter.py   # Recursive character text splitting
│   │   └── vector_store.py    # Qdrant client connection & collection management
│   ├── services/
│   │   ├── openfda.py         # OpenFDA drug query service
│   │   └── weather.py         # OpenWeather health impact service
│   ├── utils/                 # Utility helpers & general functions
│   └── main.py                # FastAPI application entry point & CORS configuration
├── data/                      # Local document/data storage
├── logs/                      # Application runtime logs
├── firebase-service-account.json # Firebase service account credential file
├── requirements.txt           # Python dependencies
├── .env                       # Environment configuration (secrets & API keys)
└── README.md                  # Backend documentation
```

---

## 🛠️ Tech Stack & Dependencies

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/)
- **Vector Database**: [Qdrant Cloud](https://qdrant.tech/)
- **LLM Orchestration**: [LangChain](https://www.langchain.com/) + Groq / Google Gemini / OpenAI
- **Embeddings**: `sentence-transformers` (`all-MiniLM-L6-v2`) / `fastembed`
- **Database**: [MongoDB Atlas](https://www.mongodb.com/cloud/atlas) (`pymongo`)
- **Cache**: [Redis](https://redis.io/)
- **Auth**: [Firebase Admin SDK](https://firebase.google.com/docs/admin/sdk)
- **OCR & Document Processing**: Tesseract OCR (`pytesseract`), PyMuPDF (`fitz`), PyPDF, `python-docx`
- **Scraping**: Playwright, BeautifulSoup4

---

## 🔑 Environment Configuration (`.env`)

Create a `.env` file inside the `backend/` directory with the following variables:

```env
# AI Models & LLM APIs
GROQ_API_KEY=your_groq_api_key
EMBEDDING_MODEL=all-MiniLM-L6-v2

# Qdrant Vector DB
QDRANT_URL=https://your-cluster.qdrant.io
QDRANT_API_KEY=your_qdrant_api_key
COLLECTION_NAME=healthcare_docs

# MongoDB Configuration
MONGO_URI=mongodb+srv://user:password@cluster.mongodb.net/chat?retryWrites=true&w=majority
MONGO_DATABASE=chat
MONGO_COLLECTION=chat_history

# Redis Cache
REDIS_URL=redis://default:password@your-redis-host:port

# Firebase Auth
FIREBASE_SERVICE_ACCOUNT_KEY=your_firebase_key

# External Health APIs
OPENFDA_API_KEY=your_openfda_api_key
OPENWEATHER_API_KEY=your_openweather_api_key
```

---

## ⚙️ Installation & Setup

### 1. Prerequisites
- Python 3.10+ installed
- Tesseract OCR engine installed on your system (if using image OCR features)

### 2. Create Virtual Environment
```bash
# From the backend directory
python -m venv venv

# Activate on Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Activate on Linux/macOS
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Install Playwright Browsers (For Scraping)
```bash
playwright install chromium
```

---

## 🏃 Running the Backend Server

Start the server using Uvicorn with hot reload enabled:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Alternatively, run directly with Python:
```bash
python -m app.main
```

The server will start at: `http://localhost:8000`

---

## 🐳 Docker Deployment

### Build Docker Image
```bash
docker build -t health-backend:latest .
```

### Run Docker Container
```bash
docker run -d \
  --name health-backend-container \
  -p 8000:8000 \
  --env-file .env \
  health-backend:latest
```

### Check Logs & Health Status
```bash
docker logs -f health-backend-container
```

---


## 📑 API Endpoints & Documentation

Once the server is running, explore interactive API documentation:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Key Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Check backend service health status |
| `POST` | `/auth/verify` | Verify Firebase ID token |
| `POST` | `/upload/` | Upload & ingest medical documents/PDFs into Qdrant |
| `POST` | `/chat/` | Send message to AI assistant & stream RAG response |
| `GET` | `/chat/history` | Retrieve user chat session history from MongoDB |
| `DELETE` | `/chat/history` | Clear user chat history |

---

## 🔬 RAG Pipeline Workflow

1. **Document Ingestion**: Medical PDFs, images, or documents uploaded via `/upload` are processed by PyMuPDF or Tesseract OCR.
2. **Text Chunking**: Text is recursively split into optimized chunks (`text_splitter.py`).
3. **Vector Embedding**: Chunks are embedded using `sentence-transformers` and indexed into the Qdrant Cloud collection (`healthcare_docs`).
4. **Query & Retrieval**: User prompts sent via `/chat` query Redis for cached responses first. On cache miss, Qdrant searches relevant vector contexts.
5. **Augmented Generation**: Retrieved medical contexts, patient profile history, and OpenFDA/OpenWeather real-time context are fed into the LLM prompt template (`generator.py`).
6. **Response & Persistence**: AI response is returned to client and stored in MongoDB (`chat_history.py`).

---

## 📝 License

This backend repository is proprietary and designed for internal healthcare assistant development.