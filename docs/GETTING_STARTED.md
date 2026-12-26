# Getting started

This page takes you from a fresh clone to a running app.

## What you need

| Tool | Version | Check with |
|------|---------|------------|
| Python | 3.11 or newer | `python --version` |
| Node.js | 20 or newer | `node --version` |
| Gemini API key | free tier is enough | get one at https://aistudio.google.com/apikey |
| MySQL | 8.0 (optional) | `mysql --version` |

The project is configured for MySQL. If you would rather not install a database server, switch to SQLite with a one-line change, shown in step 2.

## Step 1: Start the backend

Open a terminal in the project folder.

**Windows (PowerShell or cmd)**

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

**macOS / Linux**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Step 2: Add your secrets and choose a database

Open `backend/.env` in an editor and fill in the two values:

```
GEMINI_API_KEY=your-key-here
DATABASE_PASSWORD=your-mysql-password
```

`.env` is ignored by git, so neither value is ever committed.

**Using MySQL (the shipped setting):** create an empty database once, then check that the user, host and database name in `backend/config.yaml` match yours.

```sql
CREATE DATABASE flow_forge CHARACTER SET utf8mb4;
```

```yaml
database:
  url: mysql+pymysql://root@localhost:3306/flow_forge
```

**Using SQLite instead:** change that line to `url: sqlite:///data/flowforge.db` and leave `DATABASE_PASSWORD` empty. Nothing else is needed.

All other settings already have working values. See [CONFIGURATION.md](CONFIGURATION.md) for the full list.

## Step 3: Run the API

Still in `backend/` with the virtual environment active:

```bash
uvicorn app.main:app --reload
```

You should see `Uvicorn running on http://127.0.0.1:8000`.

- Health check: http://127.0.0.1:8000/api/health
- Interactive API docs: http://127.0.0.1:8000/docs

On the first start the backend creates its tables, a sample knowledge base and three demo workflows, and indexes the sample document.

## Step 4: Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser. Use `localhost`, not `127.0.0.1`.

The bottom-left corner of the sidebar shows which model is in use: "Gemini connected" with the model name, or "Offline mock model" if no key was found.

## Step 5: Try it

1. Open **Workflows** and click **Support assistant (RAG + guardrails)**.
2. Click **Run**, type `How long do refunds take? My email is sam@example.com`, and press **Run**.
3. The right-hand panel shows each step. Expand **Answer from handbook** to see the guardrail verdicts, the answer and the retrieved passages.

More inputs worth trying are listed in the [README](../README.md#things-to-try).

## Running without a key

If `GEMINI_API_KEY` is empty the app still starts, using an offline mock model. The mock returns canned text, so answers are not meaningful, but you can click through the whole UI and see guardrails, branching and the run trace work.

When you add the key later, restart the backend. Documents that were indexed with the mock are re-embedded with Gemini automatically.

## Starting it again later

```bash
# terminal 1
cd backend
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
uvicorn app.main:app --reload

# terminal 2
cd frontend
npm run dev
```

## Running the tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The tests use the mock model and a temporary database. They need no key and no network.

## Troubleshooting

| Problem | Likely cause and fix |
|---------|----------------------|
| Sidebar says "API offline" | The backend is not running, or not on port 8000. Start it as in step 3. |
| Sidebar says "Offline mock model" after adding a key | The key is not in `backend/.env`, or the backend was not restarted. Check the file name is exactly `.env`, not `.env.txt`. |
| A run fails with "Gemini request failed (404)" | The model name is not available for your key. Change `gemini_model` in `backend/config.yaml` to a model listed in Google AI Studio and restart. |
| "Gemini request failed (402): Your prepayment credits are depleted" | The key belongs to a Google project on prepaid billing that has run out of credit. Create a new key in a project without billing at https://aistudio.google.com/apikey, put it in `backend/.env`, restart, then click re-index on the failed document. |
| "Access denied for user" or "Unknown database" on start | `DATABASE_PASSWORD` in `backend/.env` is wrong, or the database in `database.url` has not been created yet. |
| A run fails with "Gemini request failed (429)" | You hit the free-tier rate limit. Wait a minute and run again. |
| A document stays "failed" | The row shows the error. Fix the cause, then click the re-index button on that row. |
| `config.yaml: unknown setting ...` on start | A key in `config.yaml` is misspelled. The message lists the valid names. |
| Port 8000 or 5173 is already in use | Stop the other program, or run `uvicorn app.main:app --reload --port 8001` and set `api.url` in `frontend/config.yaml` to `http://127.0.0.1:8001`. For the frontend, change `dev_server.port` in the same file. |
| You want a clean slate | Stop the backend, then drop and recreate the MySQL database (or delete `backend/data/flowforge.db` for SQLite). The demo content is recreated on the next start. |
