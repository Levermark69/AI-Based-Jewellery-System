# AI Jewellery Finder (CLIP + Pinecone TOP-K Search)

An AI-powered visual jewellery search application where customers upload a photo of any jewellery piece and the system finds the most visually similar items from the company's catalog using **CLIP** (`openai/clip-vit-base-patch32`) image embeddings and **Pinecone** **TOP-K** cosine similarity vector search.

## Architecture

1. **Image Analysis (CLIP)**: Both company catalog images and customer-uploaded images are encoded into 512-dimensional L2-normalized semantic vectors via `app/clip_embedder.py`.
2. **Vector Database (Pinecone)**: Product embeddings and metadata (`sku`, `name`, `category`, `metal`, `gemstone`, `price`, `image_url`, `description`) are stored in a Pinecone serverless index (`metric="cosine"`) via `app/pinecone_store.py`.
3. **TOP-K Search API (FastAPI)**: `POST /api/search/image` encodes the uploaded image, runs Pinecone `index.query(..., top_k=K, filter=...)`, and returns ranked matches with similarity scores.
4. **Web UI**: Drag-and-drop image upload, live preview, configurable **TOP-K** slider (1–15), optional Category/Metal/Max Price filters, and an **Add to Catalog** modal.

## Project Structure

```text
ai-jewellery-finder/
├── app/
│   ├── __init__.py
│   ├── config.py           # Environment & path settings
│   ├── models.py           # Pydantic request/response schemas
│   ├── clip_embedder.py    # CLIP image & text embedding generator
│   ├── pinecone_store.py   # Pinecone index creation, upsert & TOP-K query
│   └── main.py             # FastAPI server & API routes
├── data/
│   ├── catalog.json        # Company jewellery catalog metadata
│   └── images/             # Product images served at /images/*
├── scripts/
│   ├── generate_sample_images.py  # Generates sample product PNGs for testing
│   └── index_catalog.py           # Batch-embeds catalog & upserts to Pinecone
├── static/
│   ├── index.html          # Frontend UI
│   ├── styles.css          # Dark luxury theme
│   └── app.js              # Upload, TOP-K search & catalog add logic
├── .env.example
├── requirements.txt
└── README.md
```

## Setup & Run (Windows PowerShell)

1. **Install Python 3.11+** (if not already installed):
   ```powershell
   winget install Python.Python.3.11
   ```
   Restart your terminal so `python` and `pip` are on `PATH`.

2. **Create a virtual environment & install dependencies**:
   ```powershell
   cd C:\Users\bkc.acct110\.gemini\antigravity\scratch\ai-jewellery-finder
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. **Configure Pinecone**:
   ```powershell
   Copy-Item .env.example .env
   ```
   Open `.env` and set `PINECONE_API_KEY` to your Pinecone API key.

4. **Generate sample images (or add your own company photos to `data/images/`) and index the catalog**:
   ```powershell
   python scripts\generate_sample_images.py
   python scripts\index_catalog.py
   ```

5. **Start the web application**:
   ```powershell
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   Open `http://localhost:8000` in your browser.
