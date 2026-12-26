# API reference

Base URL: `http://127.0.0.1:8000/api`

All requests and responses are JSON, except the document upload, which is `multipart/form-data`. There is no authentication.

An interactive version of this page, where you can send requests from the browser, is served by the backend at http://127.0.0.1:8000/docs.

## Summary

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Is the API up, and which model is in use |
| GET | `/library` | Node types, guardrails and tools the builder can use |
| GET | `/stats` | Counts for the dashboard |
| GET | `/workflows` | List workflows |
| POST | `/workflows` | Create a workflow |
| GET | `/workflows/{id}` | Get one workflow with its nodes and connections |
| PUT | `/workflows/{id}` | Save a workflow's whole graph |
| DELETE | `/workflows/{id}` | Delete a workflow and its runs |
| POST | `/workflows/{id}/run` | Start a run |
| GET | `/executions` | List runs |
| GET | `/executions/{id}` | Get one run with its step trace |
| GET | `/knowledge-bases` | List knowledge bases with their documents |
| POST | `/knowledge-bases` | Create a knowledge base |
| DELETE | `/knowledge-bases/{id}` | Delete a knowledge base and its documents |
| POST | `/knowledge-bases/{id}/documents` | Upload a document |
| POST | `/knowledge-bases/{id}/query` | Search a knowledge base and optionally answer |
| POST | `/knowledge-bases/documents/{id}/reindex` | Index a document again |
| DELETE | `/knowledge-bases/documents/{id}` | Delete a document |

## Errors

Errors use standard HTTP status codes and a `detail` field.

```json
{ "detail": "Workflow not found" }
```

| Status | Meaning |
|--------|---------|
| 400 | The request cannot be carried out, for example running an invalid graph. `detail` is a list of problems. |
| 404 | The workflow, run, knowledge base or document does not exist. |
| 413 | An uploaded file is larger than 10 MB. |
| 422 | The request body has the wrong shape. |
| 502 | The model provider returned an error. |

## System

### GET /health

```json
{
  "status": "ok",
  "llm_provider": "gemini",
  "model": "gemini-flash-latest",
  "embedding_model": "gemini-embedding-001"
}
```

`llm_provider` is `gemini` or `mock`.

### GET /library

Returns everything the builder can place. The frontend builds its forms from this response.

```json
{
  "nodes": [
    {
      "type": "llm_agent",
      "label": "LLM agent",
      "category": "Agents",
      "description": "Sends a prompt to the model and returns its reply, optionally as JSON.",
      "fields": [
        { "key": "prompt", "label": "Prompt", "type": "textarea", "default": "{{input.question}}", "options": [], "help": "", "placeholder": "" }
      ],
      "handles": [],
      "outputs": ["text", "json"]
    }
  ],
  "guardrails": [
    { "type": "pii_detector", "label": "PII detector", "description": "...", "stages": ["pre", "post"], "actions": ["redact", "warn", "block"], "fields": [] }
  ],
  "tools": [
    { "name": "calculator", "label": "Calculator", "description": "..." }
  ]
}
```

Field `type` is one of `text`, `textarea`, `number`, `boolean`, `select`, `multiselect`, `knowledge_base`, `tools`. `handles` lists the named outputs of a branching node (`["true", "false"]` for Condition) and is empty otherwise.

### GET /stats

```json
{ "workflows": 3, "knowledge_bases": 1, "documents": 1, "runs": 12, "completed_runs": 10, "failed_runs": 2, "total_tokens": 18420 }
```

## Workflows

### GET /workflows

Returns summaries, most recently edited first.

```json
[
  {
    "id": "7da7d19c-522e-4f67-81a2-b723bb340f53",
    "name": "Support assistant (RAG + guardrails)",
    "description": "Answers customer questions from the handbook.",
    "node_count": 3,
    "run_count": 4,
    "created_at": "2026-12-26T08:33:15+00:00",
    "updated_at": "2026-12-26T08:33:15+00:00"
  }
]
```

### POST /workflows

Creates a workflow that already contains a Start node. Returns the full workflow (status 201).

```json
{ "name": "Refund assistant", "description": "Optional text" }
```

### GET /workflows/{id}

```json
{
  "id": "7da7d19c-...",
  "name": "Support assistant (RAG + guardrails)",
  "description": "...",
  "nodes": [
    {
      "id": "fa503b3e-...",
      "type": "rag_agent",
      "label": "Answer from handbook",
      "config": { "knowledge_base_id": "5fca66cc-...", "question": "{{input.question}}", "top_k": 4 },
      "position_x": 330,
      "position_y": 220,
      "guardrails": [
        { "id": "c1...", "type": "prompt_injection", "action": "block", "config": {}, "enabled": true }
      ]
    }
  ],
  "edges": [
    { "id": "395cc827-...", "source_node_id": "1284c136-...", "target_node_id": "fa503b3e-...", "source_handle": null }
  ],
  "created_at": "...",
  "updated_at": "..."
}
```

### PUT /workflows/{id}

Saves the whole graph. The nodes and connections you send replace the stored ones, so always send the complete list. Returns the saved workflow.

```json
{
  "name": "Support assistant",
  "description": "...",
  "nodes": [
    {
      "id": "fa503b3e-...",
      "type": "rag_agent",
      "label": "Answer from handbook",
      "config": { "knowledge_base_id": "5fca66cc-...", "question": "{{input.question}}" },
      "position_x": 330,
      "position_y": 220,
      "guardrails": [{ "type": "pii_detector", "action": "redact", "config": { "apply_to": "both" }, "enabled": true }]
    }
  ],
  "edges": [
    { "id": "395cc827-...", "source_node_id": "1284c136-...", "target_node_id": "fa503b3e-...", "source_handle": null }
  ]
}
```

- Node and connection `id` values are chosen by the client (the UI uses UUIDs) and must be unique across all workflows.
- `source_handle` is `"true"` or `"false"` for a connection leaving a Condition node, and `null` otherwise.
- Saving does not validate the graph, so you can save unfinished work. Validation happens when you run.

Returns 422 if two nodes share an id, a connection points at a missing node, or a node id belongs to another workflow.

### DELETE /workflows/{id}

Deletes the workflow, its nodes and all of its runs. Returns 204.

### POST /workflows/{id}/run

Validates the graph, queues a run and returns immediately with status 202. The run continues in the background; poll `GET /executions/{id}` for progress.

```json
{ "input_data": { "question": "How long do refunds take?" } }
```

The keys of `input_data` should match the input fields declared on the Start node.

Response:

```json
{
  "id": "bdd92587-9aec-4e7a-9ec4-0e04f8e0e55b",
  "workflow_id": "7da7d19c-...",
  "workflow_name": "",
  "status": "pending",
  "error": null,
  "total_tokens": 0,
  "created_at": "...",
  "started_at": null,
  "finished_at": null
}
```

Returns 400 with a list of problems if the graph cannot run:

```json
{ "detail": ["A workflow needs exactly one Start node (found 0).", "The workflow contains a loop; connections must flow in one direction."] }
```

## Executions

### GET /executions

Lists runs, newest first.

| Query parameter | Default | Meaning |
|-----------------|---------|---------|
| `workflow_id` | none | Only runs of this workflow |
| `limit` | 50 | 1 to 200 |

Each item has the same shape as the response of `POST /workflows/{id}/run`, with `workflow_name` filled in.

### GET /executions/{id}

Returns the run with its inputs, final output and one entry per node.

```json
{
  "id": "bdd92587-...",
  "workflow_id": "7da7d19c-...",
  "workflow_name": "Support assistant (RAG + guardrails)",
  "status": "completed",
  "error": null,
  "total_tokens": 1274,
  "created_at": "...",
  "started_at": "...",
  "finished_at": "...",
  "input_data": { "question": "How long do refunds take? My email is sam@example.com" },
  "output_data": { "text": "Refunds are sent within 7 business days [1]." },
  "steps": [
    {
      "id": "e1...",
      "sequence": 1,
      "node_id": "fa503b3e-...",
      "node_label": "Answer from handbook",
      "node_type": "rag_agent",
      "status": "completed",
      "input_data": { "question": "How long do refunds take? My email is [EMAIL]", "top_k": 4 },
      "output_data": {
        "text": "Refunds are sent within 7 business days [1].",
        "sources": [{ "index": 1, "document": "lumen_desk_handbook.md", "content": "...", "score": 0.0328 }]
      },
      "error": null,
      "guardrail_results": [
        { "type": "pii_detector", "label": "PII detector", "stage": "pre", "action": "redact", "status": "redacted", "message": "Personal data found in the node input: 1 email", "details": { "found": { "email": 1 } } },
        { "type": "grounding_check", "label": "Grounding check", "stage": "post", "action": "warn", "status": "passed", "message": null, "details": { "score": 1.0, "unsupported_claims": [] } }
      ],
      "logs": ["Retrieved 4 passage(s)"],
      "prompt_tokens": 1190,
      "completion_tokens": 84,
      "duration_ms": 1840
    }
  ]
}
```

| Field | Values |
|-------|--------|
| Run `status` | `pending`, `running`, `completed`, `failed` |
| Step `status` | `running`, `completed`, `failed`, `blocked` (stopped by a guardrail), `skipped` (on a branch that was not taken) |
| Guardrail `status` | `passed`, `warned`, `redacted`, `blocked`, `error` (the check could not run) |
| Guardrail `stage` | `pre` (checked the input) or `post` (checked the output) |

When a run fails, `error` on the run says which node stopped it and why.

## Knowledge bases

### GET /knowledge-bases

```json
[
  {
    "id": "5fca66cc-...",
    "name": "Lumen Desk Handbook",
    "description": "...",
    "created_at": "...",
    "documents": [
      {
        "id": "d0...",
        "knowledge_base_id": "5fca66cc-...",
        "filename": "lumen_desk_handbook.md",
        "size_bytes": 4127,
        "status": "ready",
        "error": null,
        "chunk_count": 6,
        "created_at": "..."
      }
    ]
  }
]
```

Document `status` is `pending`, `processing`, `ready` or `failed`. When it is `failed`, `error` holds the reason.

### POST /knowledge-bases

```json
{ "name": "Product docs", "description": "Optional text" }
```

Returns the new knowledge base (status 201).

### DELETE /knowledge-bases/{id}

Deletes the knowledge base, its documents, their chunks and the stored files. Returns 204.

### POST /knowledge-bases/{id}/documents

Uploads one file as `multipart/form-data` with the field name `file`. Accepts `.txt`, `.md` and `.pdf` up to 10 MB.

```bash
curl -X POST http://127.0.0.1:8000/api/knowledge-bases/5fca66cc-.../documents -F "file=@handbook.pdf"
```

Returns the document with status `pending` (201). Chunking and embedding run in the background; poll `GET /knowledge-bases` until the status is `ready` or `failed`.

Returns 400 for an unsupported file type or an empty file, and 413 for a file over 10 MB.

### POST /knowledge-bases/{id}/query

Runs hybrid retrieval and, unless turned off, asks the model to answer from the results.

```json
{ "question": "Can I get a refund on an annual plan?", "top_k": 4, "generate_answer": true }
```

| Field | Default | Meaning |
|-------|---------|---------|
| `question` | required | What to search for |
| `top_k` | 4 | Passages to return, 1 to 10 |
| `generate_answer` | true | Set to false to get passages only, with no model call for the answer |

```json
{
  "answer": "Yes. Annual subscriptions can be refunded in full within 30 days of purchase [1].",
  "results": [
    { "document": "lumen_desk_handbook.md", "chunk_index": 1, "content": "...", "score": 0.0328, "similarity": 0.71 }
  ]
}
```

`score` is the fused rank score used for ordering. `similarity` is the cosine similarity between the question and the passage.

### POST /knowledge-bases/documents/{id}/reindex

Chunks and embeds the document again, replacing its existing chunks. Use it after a failure or after changing chunk settings. Returns the document.

### DELETE /knowledge-bases/documents/{id}

Deletes the document, its chunks and the stored file. Returns 204.
