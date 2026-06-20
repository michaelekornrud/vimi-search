# Vimi Search 🔍

**Local semantic search & RAG across any project folder**

Vimi is a lightweight, offline-first semantic search engine that indexes your codebase and documentation, enabling intelligent retrieval for RAG (Retrieval-Augmented Generation) applications.

## Features

✨ **100% Local** - All processing happens on your machine. No API calls, no data sent to external services.

⚡ **Fast Indexing** - Recursively indexes supported file types and creates semantic embeddings (~90 MB model, cached after first run)

🎯 **Semantic Search** - Find relevant code and docs by meaning, not just keywords

📦 **Simple CLI** - Easy-to-use command-line interface

🐍 **Python-based** - Built with ChromaDB and Sentence Transformers

## Installation

```bash
pip install vimi-search
```

Or install from source:

```bash
git clone <repo>
cd vimi-search
pip install -e .
```

## Quick Start

### 1. Index a Project

```bash
vimi index /path/to/your/project
```

Or with a custom name:

```bash
vimi index /path/to/your/project --name my-awesome-project
```

The first run downloads the embedding model (~90 MB) and caches it locally. Subsequent indexing is much faster.

**What gets indexed:**
- `.py` - Python files
- `.md` - Markdown docs
- `.txt` - Text files
- `.toml`, `.yaml`, `.yml` - Config files
- `.json`, `.rst` - Data & documentation
- `.ts`, `.tsx`, `.js`, `.jsx` - TypeScript/JavaScript
- `.html`, `.css`, `.sql` - Web & database

### 2. Search Your Index

```bash
vimi search "authentication flow" --project my-awesome-project
```

Or if you only have one project indexed:

```bash
vimi search "how to handle errors"
```

Results are displayed as a table with:
- **Score** - Semantic similarity (0-1)
- **File** - Source file path
- **Excerpt** - First 300 chars of the matching chunk

### 3. View Indexed Projects

```bash
vimi projects
```

Lists all your indexed projects.

### 4. Remove an Index

```bash
vimi drop my-awesome-project
```

## How It Works

### Architecture

```
Your Project Folder
        ↓
   [Indexer]
        ↓
   File Discovery → Text Chunking → Embedding Generation
        ↓
   [ChromaDB] (Local Vector Store)
   ~/.vimi/index/
        ↓
   [Query Engine]
        ↓
   Semantic Search Results
```

### Indexing Process

1. **File Discovery** - Recursively finds all supported file types, excluding `.git`, `__pycache__`, and dot-files
2. **Chunking** - Splits files into overlapping 400-word chunks (80-word overlap) for better context
3. **Embedding** - Converts text chunks to vectors using `all-MiniLM-L6-v2` (local model)
4. **Storage** - Stores embeddings + metadata in ChromaDB with cosine similarity indexing

### Search Process

1. **Query Embedding** - Converts your search query to a vector
2. **Similarity Search** - Finds top-K most similar chunks using cosine distance
3. **Ranking** - Returns results sorted by relevance score
4. **Formatting** - Displays results with file path and text excerpt

## Configuration

Edit `src/vimi_search/config.py` to customize:

```python
# Where to store indexes
CHROMA_DIR = Path.home() / ".vimi" / "index"

# Embedding model (see huggingface.co/sentence-transformers)
EMBED_MODEL = "all-MiniLM-L6-v2"

# File extensions to index
EXTENSIONS = [".py", ".md", ".txt", ...]

# Chunk settings in indexer.py
CHUNK_SIZE = 400  # words
CHUNK_OVERLAP = 80  # words
```

## Use Cases

### 📚 Documentation Search
```bash
vimi search "how to deploy"
```
Instantly find relevant deployment docs across your project.

### 🔧 Code Navigation
```bash
vimi search "database connection setup"
```
Locate initialization code without memorizing exact function names.

### 🤖 RAG Enhancement
Use Vimi as a retrieval backend for LLM applications:
```python
from vimi_search.query import search

# Retrieve context
hits = search("user authentication", project="my-app")

# Use retrieved chunks to augment LLM prompt
context = "\n".join([h["text"] for h in hits])
prompt = f"Context:\n{context}\n\nQuestion: ..."
```

### 🧪 Test Data Discovery
```bash
vimi search "fixture setup"
```
Find example data and test utilities quickly.

## Command Reference

```bash
# Indexing
vimi index <path>                    # Index a project (uses folder name)
vimi index <path> --name <project>   # Index with custom name

# Searching
vimi search <query>                  # Search (auto-selects if only 1 project)
vimi search <query> --project <name> # Search specific project
vimi search <query> --top 10         # Return top 10 results (default: 5)

# Management
vimi projects                        # List all indexed projects
vimi drop <project>                  # Delete an index
```

## Performance

- **Indexing**: ~500 chunks/second (depends on file count and size)
- **Search**: <100ms per query (after model cache)
- **Memory**: ~200 MB for typical 50k chunk index
- **Disk**: ~50 MB per 10k chunks (index storage)

## Troubleshooting

### "No projects indexed yet"
```bash
# Index your first project
vimi index /path/to/project
```

### Search returns no results
- Try broader search terms
- Ensure the project was indexed: `vimi projects`
- Check file extensions are in the EXTENSIONS list

### First run is slow
The embedding model (~90 MB) downloads on first use. It's cached in `~/.cache/huggingface/`, so subsequent indexing is fast.

### Out of memory on large projects
Adjust `BATCH_SIZE` in `indexer.py` to process embeddings in smaller batches.

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests (if available)
pytest

# Format code
ruff format src/

# Lint
ruff check src/
```

## Architecture Details

### Dependencies

- **chromadb** - Vector database for storing and querying embeddings
- **sentence-transformers** - Lightweight embedding models
- **rich** - Beautiful CLI output

### Storage

Indexes are stored in:
```
~/.vimi/index/
├── [project-name]/
│   ├── data/
│   ├── index/
│   └── metadata.db
└── [another-project]/
```

Each project gets its own ChromaDB collection.

## Limitations

- ❌ **Real-time updates** - Requires re-indexing for new/changed files
- ❌ **Exact matching** - Semantic search may miss very specific edge cases
- ⚠️ **Large files** - Very large files (>1 MB) are split into many chunks
- ⚠️ **Binary files** - Only text files are indexed

## Roadmap

- [ ] Incremental indexing (only index changed files)
- [ ] Watch mode (auto-index on file changes)
- [ ] Web UI for search
- [ ] Support for multiple embedding models
- [ ] Hybrid search (semantic + keyword)
- [ ] Export search results
- [ ] Integration with LLM frameworks (LangChain, LlamaIndex, etc.)

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## License

MIT

## See Also

- [ChromaDB](https://www.trychroma.com/) - Vector database
- [Sentence Transformers](https://www.sbert.net/) - Embedding models
- [RAG Pattern](https://www.llamaindex.ai/blog/retrieval-augmented-generation-rag-models-and-frameworks) - Background on RAG

---

Built with ❤️ for better code discovery.
