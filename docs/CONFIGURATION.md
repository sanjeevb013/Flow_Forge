# Configuration

FlowForge reads its settings from three files.

| File | What goes in it | In git? |
|------|-----------------|---------|
| `backend/.env` | **Secrets.** Your Gemini API key and your database password. | No, it is ignored |
| `backend/config.yaml` | **Backend settings.** Database address, model names, chunk sizes, CORS. | Yes |
| `frontend/config.yaml` | **Frontend settings.** Dev server port and the backend address. | Yes |

Restart the backend after changing a backend file, and `npm run dev` after changing the frontend file.

## Secrets: backend/.env

Copy `backend/.env.example` to `backend/.env` and fill it in:

```
GEMINI_API_KEY=your-key-here
DATABASE_PASSWORD=your-mysql-password
```

- `GEMINI_API_KEY`: use your own key from https://aistudio.google.com/apikey. A key created in a project without billing uses the free tier.
- `DATABASE_PASSWORD`: the password of the database user named in `database.url`. It is inserted into the URL when the app starts. Leave it empty for SQLite.

Do not put either value in `config.yaml`. That file is committed, and the backend refuses to start if it finds an API key there.

## Backend: config.yaml reference

```yaml
app:
  name: FlowForge
  cors_origins:
    - http://localhost:5173
    - http://127.0.0.1:5173
  seed_demo_data: true

database:
  url: mysql+pymysql://root@localhost:3306/flow_forge
  upload_dir: data/uploads

llm:
  provider: auto
  gemini_model: gemini-flash-latest
  gemini_embedding_model: gemini-embedding-001
  embedding_dim: 768

rag:
  chunk_size: 900
  chunk_overlap: 150
```

| Setting | Shipped value | What it does | Env override |
|---------|---------|--------------|--------------|
| `app.name` | `FlowForge` | Title shown in the API docs. | `APP_NAME` |
| `app.cors_origins` | the two dev URLs | Browser addresses allowed to call the API. Add yours if the frontend runs on another port or host. | `CORS_ORIGINS` (comma separated) |
| `app.seed_demo_data` | `true` | Creates the sample knowledge base and three demo workflows when the database has no workflows. Set to `false` to start empty. | `SEED_DEMO_DATA` |
| `database.url` | MySQL on localhost | Where the data is stored, written without a password. See [Choosing a database](#choosing-a-database). | `DATABASE_URL` |
| (in `.env` only) | empty | Password for the user in `database.url`. | `DATABASE_PASSWORD` |
| `database.upload_dir` | `data/uploads` | Where uploaded documents are stored. Relative paths start at `backend/`. | `UPLOAD_DIR` |
| `llm.provider` | `auto` | `auto`: Gemini if a key is set, otherwise the mock. `gemini`: always Gemini, fails to start without a key. `mock`: always the offline mock. | `LLM_PROVIDER` |
| `llm.gemini_model` | `gemini-flash-latest` | Chat model used by agents and the grounding guardrail. | `GEMINI_MODEL` |
| `llm.gemini_embedding_model` | `gemini-embedding-001` | Model that turns text into vectors for RAG. | `GEMINI_EMBEDDING_MODEL` |
| `llm.embedding_dim` | `768` | Length of each embedding vector. | `EMBEDDING_DIM` |
| `rag.chunk_size` | `900` | Target chunk length in characters. Smaller chunks are more precise, larger ones carry more context. | `CHUNK_SIZE` |
| `rag.chunk_overlap` | `150` | Characters repeated between neighbouring chunks. | `CHUNK_OVERLAP` |

## Which value wins

When the same setting is given in more than one place, the first match in this list is used:

1. A real environment variable (for example `set GEMINI_MODEL=...` in the terminal)
2. A line in `backend/.env`
3. `backend/config.yaml`
4. The built-in default

So `config.yaml` is the place for your normal setup, and environment variables are for one-off overrides or deployment.

## Common changes

**Use a different Gemini model.** Edit `llm.gemini_model` in `config.yaml` and restart.

**Change the embedding model or its size.** Edit `llm.gemini_embedding_model` or `llm.embedding_dim` and restart. Documents embedded with a different model are re-indexed automatically on start. After changing only `embedding_dim`, click the re-index button on each document in the Knowledge page.

**Change chunking.** Edit `rag.chunk_size` or `rag.chunk_overlap`, restart, then re-index the documents you want re-chunked. Existing chunks are not changed until you do.

**Run fully offline.** Set `llm.provider: mock`.

## Choosing a database

The app creates its tables on first start with either option. The DDL for the configured database is in `backend/db/schema.sql`.

**MySQL (the shipped setting).** Tested with MySQL 8.0.

1. Create an empty database once:

   ```sql
   CREATE DATABASE flow_forge CHARACTER SET utf8mb4;
   ```

2. Point `database.url` in `backend/config.yaml` at it, without the password:

   ```yaml
   database:
     url: mysql+pymysql://root@localhost:3306/flow_forge
   ```

   The parts are `mysql+pymysql://USER@HOST:PORT/DATABASE`.

3. Put the password in `backend/.env`:

   ```
   DATABASE_PASSWORD=your-mysql-password
   ```

**SQLite (no server to install).** Set the URL to a file path and leave `DATABASE_PASSWORD` empty. A relative path starts at the `backend/` folder and the file is created for you.

```yaml
database:
  url: sqlite:///data/flowforge.db
```

Switching databases does not copy data. The new database starts with the demo content.

## Frontend: config.yaml reference

```yaml
dev_server:
  host: localhost
  port: 5173

api:
  url: http://127.0.0.1:8000
```

| Setting | Shipped value | What it does |
|---------|---------------|--------------|
| `dev_server.host` | `localhost` | Host the dev server listens on. |
| `dev_server.port` | `5173` | Port you open in the browser. If you change it, add the new address to `app.cors_origins` in `backend/config.yaml`. |
| `api.url` | `http://127.0.0.1:8000` | Where the backend runs. During development, requests to `/api` are forwarded here. Change it if you start the backend on another port. |

For a production build served separately from the API, set `VITE_API_URL` before `npm run build`, for example `VITE_API_URL=https://api.example.com/api`, and add the frontend's address to `app.cors_origins`.
