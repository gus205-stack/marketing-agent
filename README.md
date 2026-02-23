# ✍️ LinkedIn Content Agent

An AI-powered agent that extracts compelling insights from your documents and drafts LinkedIn posts. Every document you upload is automatically saved to a knowledge base — the more you use it, the smarter it gets.

## How It Works

```
                    ┌──────────────────┐
                    │  Knowledge Base   │
                    │  (grows with each │
                    │   upload)         │
                    └────────┬─────────┘
                             │ relevant past material
                             ▼
Upload Document → Insight Extraction → You Select → Draft Generation → You Review → Final Post
                             ▲
                             │ auto-saved after extraction
                             │
                    ┌────────┴─────────┐
                    │  Your Document    │
                    └──────────────────┘
```

**Run 1:** You upload a sales call transcript. The agent extracts insights from that document alone.

**Run 5:** You upload a new transcript. The agent now pulls in relevant material from all 4 previous documents — spotting patterns across calls, connecting themes, surfacing contradictions you wouldn't catch from a single document.

**Run 20:** The agent has 19 documents worth of institutional knowledge. Your posts have specific examples, recurring themes backed by multiple data points, and insights that could only come from someone who's read everything.

The agent extracts three types of content:
- **🔄 Counter-Intuitive Insights** — findings that challenge common assumptions
- **💡 Underrated Know-How** — practical techniques most people overlook
- **⚡ Potential Conflicts** — tensions and trade-offs that make compelling stories

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your API key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key (from console.anthropic.com)
```

### 3. Run the app

```bash
streamlit run app.py
```

### 4. (Optional) Add voice examples

Edit `prompts/examples/my_best_posts.md` and paste 3-5 of your best LinkedIn posts. This is the highest-leverage customization for matching your writing voice.

### 5. (Optional) Seed the knowledge base

If you have existing documents you want the agent to know about (past transcripts, strategy docs, research), use the **Bulk Import** section in the sidebar to upload them all at once without generating posts.

## The Knowledge Base

There's nothing to manage. Every document you upload through the normal workflow is automatically:

1. **Chunked** into ~1500-character pieces
2. **Embedded** for semantic search (via ChromaDB)
3. **Stored on disk** so it persists across sessions

When you upload a new document, the agent automatically searches the KB for the most relevant past material and includes it as context during insight extraction and drafting.

The KB lives in `knowledge_base/` inside your project folder. It persists between sessions. If you ever want to start fresh, just delete that folder.

## Project Structure

```
linkedin-agent/
├── app.py                          # Streamlit UI
├── config.py                       # All settings
├── requirements.txt
├── .env.example
├── agent/
│   ├── extract.py                  # Insight extraction (Claude + tool use)
│   ├── draft.py                    # Post drafting
│   ├── refine.py                   # Revision handling
│   └── knowledge.py                # Automatic knowledge base (ChromaDB)
├── knowledge_base/                 # Auto-created, persists between sessions
│   ├── vector_store/               # ChromaDB embeddings
│   └── documents.json              # Document metadata
└── prompts/
    ├── extraction.txt              # System prompt for insight extraction
    ├── drafting.txt                # System prompt for post writing
    └── examples/
        └── my_best_posts.md        # Your reference posts (edit this!)
```

## Configuration

All settings live in `config.py`:

```python
MODEL = "claude-sonnet-4-5-20250929"  # Or "claude-opus-4-6" for max quality
KB_RETRIEVAL_TOP_K = 10               # Relevant chunks to pull per run
KB_CHUNK_SIZE = 1500                  # Characters per indexed chunk
KB_CHUNK_OVERLAP = 200                # Overlap between chunks
```

## Customization

| What to change | Where | Impact |
|---|---|---|
| What insights get extracted | `prompts/extraction.txt` | High — controls the entire content strategy |
| Writing style and format | `prompts/drafting.txt` | High — controls tone, structure, length |
| Voice matching | `prompts/examples/my_best_posts.md` | Highest — few-shot examples beat instructions |
| How much past context is used | `KB_RETRIEVAL_TOP_K` in `config.py` | Medium — more = richer but slower/costlier |
| Model quality vs speed | `MODEL` in `config.py` | Medium — Opus is sharper, Sonnet is faster |
