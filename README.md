# RAG Learning Lab 🔬

**An interactive laboratory for learning Retrieval-Augmented Generation step by step.**

A local educational application that lets you upload documents, visually walk through each stage of the RAG pipeline, experiment with parameters, and understand how each decision affects retrieval quality and answer generation.

Supports **English**, **Spanish**, and **Portuguese** — switch languages from the sidebar at any time.

---

## Goal

RAG Learning Lab is not just a functional pipeline — it's a **visual learning tool**. Each stage includes:

- Interactive parameter controls
- Immediate result visualization
- Integrated educational explanations
- Suggested experiments
- Strategy comparison

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  Frontend (React)                │
│  Dashboard │ Pipeline Stages │ Retrieval │ Chat  │
│            Vite + TypeScript + Tailwind          │
└──────────────────────┬──────────────────────────┘
                       │ HTTP API
┌──────────────────────┴──────────────────────────┐
│                  Backend (FastAPI)                │
│  ┌──────────┐ ┌───────────┐ ┌─────────────────┐ │
│  │   API    │ │ Services  │ │   Providers     │ │
│  │ Routers  │→│ Business  │→│ • MockEmbedding │ │
│  │          │ │ Logic     │ │ • MockLLM       │ │
│  └──────────┘ └───────────┘ │ • FAISS Store   │ │
│                              │ • (Ollama stub) │ │
│  ┌──────────┐ ┌───────────┐ └─────────────────┘ │
│  │  SQLite  │ │Educational│                      │
│  │   DB     │ │ Content   │                      │
│  └──────────┘ └───────────┘                      │
└──────────────────────────────────────────────────┘
```

### Stack

| Component | Technology |
|-----------|-----------|
| Backend | Python 3.10+, FastAPI, SQLAlchemy |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| Vector Store | FAISS (local) |
| Embeddings | Mock (TF-IDF + SVD) / SentenceTransformers |
| LLM | Mock (templates) / Ollama (ready) |
| Database | SQLite |
| Charts | Recharts, custom SVG |
| i18n | Custom lightweight context (ES / EN / PT) |

### Extensible abstractions

```python
class EmbeddingProvider(ABC):    # → Mock, SentenceTransformers, Ollama
class LLMProvider(ABC):          # → Mock, Ollama, OpenAI
class VectorStoreProvider(ABC):  # → FAISS, Chroma, Qdrant, LanceDB
```

Switching providers = changing a variable in `.env`.

## Installation

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm 8+

### Quick setup

```bash
# Clone or download the project
cd RAG

# Option 1: Automatic script
chmod +x start.sh
./start.sh

# Option 2: Manual
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

cd frontend
npm install
cd ..

cp .env.example .env
```

### Running

```bash
# Terminal 1: Backend
source .venv/bin/activate
cd backend
uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev
```

Open **http://localhost:5173** in your browser.

## Usage

### 1. Upload documents

- Go to **Documents** → drag or select a file (PDF, TXT, MD, DOCX)
- Files are stored in `data/uploads/`

### 2. Walk through the pipeline

Each stage is accessible from the sidebar:

| Stage | What it does | What you can adjust |
|-------|-------------|-------------------|
| **Extraction** | Converts the file to plain text | Line break cleanup, headers, paragraphs |
| **Preprocessing** | Cleans and normalizes text | Lowercase, spaces, sections, tables |
| **Chunking** | Splits text into fragments | Strategy, size, overlap, separators |
| **Metadata** | Enriches chunks with data | Category, tags, sensitivity |
| **Indexing** | Generates embeddings and indexes | Embedding provider, 2D visualization |
| **Retrieval Lab** | Searches for relevant chunks | Strategy, top-K, filters, hybrid alpha |
| **Chat / QA** | Generates answers with context | Simple/detailed view, full transparency |

### 3. Experiment

Each stage includes an educational panel with:
- Key concepts explained
- Suggested experiments
- Pros and cons of each option
- What to observe when changing parameters

### 4. Switch languages

Use the language selector at the bottom of the sidebar to switch between:
- 🇪🇸 **Spanish** (default)
- 🇺🇸 **English**
- 🇧🇷 **Portuguese**

The selection is persisted in `localStorage` and applies to both the UI and educational content.

## Project structure

```
RAG/
├── backend/
│   └── app/
│       ├── main.py              # FastAPI app
│       ├── config.py            # Configuration
│       ├── database.py          # SQLite setup
│       ├── dependencies.py      # Dependency injection
│       ├── api/                 # REST endpoints
│       ├── services/            # Business logic
│       ├── providers/           # Provider abstractions
│       ├── models/              # ORM + Pydantic schemas
│       └── educational/         # Educational content
│           ├── content.py       # Content accessor (lang router)
│           ├── content_en.py    # English content (8 stages)
│           └── content_pt.py    # Portuguese content (8 stages)
├── frontend/
│   └── src/
│       ├── pages/               # App pages (9 pages)
│       ├── components/          # Reusable components
│       ├── api/                 # API clients
│       ├── hooks/               # React hooks
│       ├── i18n/                # Internationalization
│       │   ├── LanguageContext.tsx  # React context + useTranslation hook
│       │   ├── index.ts         # Barrel export
│       │   └── locales/         # Translation files
│       │       ├── es.json      # Spanish (~380 strings)
│       │       ├── en.json      # English
│       │       └── pt.json      # Portuguese
│       └── types/               # TypeScript types
├── data/
│   └── uploads/                 # Uploaded files
├── sample_data/                 # Sample documents
├── start.sh                     # Startup script
└── .env.example                 # Configuration template
```

## Configuration

Environment variables in `.env`:

```env
EMBEDDING_PROVIDER=mock          # mock | sentence-transformers
LLM_PROVIDER=mock                # mock | ollama
VECTOR_STORE_PROVIDER=faiss      # faiss
EMBEDDING_MODEL=all-MiniLM-L6-v2 # Embedding model
LLM_MODEL=llama3                 # LLM model (for Ollama)
```

## Current limitations (v1)

- **Mock LLM**: Responses are template-based, not real generation. Connect Ollama for real answers.
- **Mock embeddings**: TF-IDF captures lexical similarity but not deep semantics. Install `sentence-transformers` for real embeddings.
- **No OCR**: Scanned PDFs are not processed. Architecture is ready for adding OCR.
- **Single-user**: No authentication or user profiles.
- **No experiment persistence**: Comparisons are not saved between sessions.

## Roadmap

### Next steps
- [ ] **Ollama integration**: Connect local generation with models like Llama 3, Mistral
- [ ] **Real embeddings**: Enable sentence-transformers or embeddings via Ollama
- [ ] **Alternative vector stores**: Chroma, Qdrant local, LanceDB
- [ ] **Backend selection from UI**: Dropdown to choose embedding/LLM/vector store provider

### Feature improvements
- [ ] **Real OCR**: Tesseract or EasyOCR for scanned PDFs
- [ ] **Reranking**: Cross-encoder reranking post-retrieval
- [ ] **Multi-query**: Automatic query expansion
- [ ] **Contextual compression**: Compress chunks before sending to the LLM
- [ ] **Graph RAG**: Knowledge graph-based retrieval
- [ ] **Agentic RAG**: Agents that decide which retrieval tools to use

### UX improvements
- [ ] **Side-by-side comparison**: Compare two RAG configurations simultaneously
- [ ] **Experiment export**: Save/load configurations as JSON
- [ ] **Guided demo mode**: Interactive step-by-step tutorial
- [ ] **Evaluation metrics**: Precision, recall, faithfulness
- [ ] **Experiment tracking**: History of configurations and results
- [ ] **Multi-document corpus**: Query multiple documents simultaneously

### Technical improvements
- [ ] **Auth and profiles**: Users with their own documents
- [ ] **Streaming**: LLM streaming responses
- [ ] **Caching**: Embedding and search result caching
- [ ] **Tests**: Unit and integration test suite
- [ ] **Docker**: Full containerization
- [ ] **Export**: Export configured pipeline as Python code

## License

Free-to-use educational project.
