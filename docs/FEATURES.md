# Features

## Workflow builder

- **Canvas.** Drag nodes from the left palette, or click one to add it. Connect two nodes by dragging from the dot on the right of one to the dot on the left of the next. Select a node or connection and press Delete to remove it.
- **Settings panel.** Click a node to edit it on the right. The form is generated from the node's definition on the backend, so a new node type needs no frontend code.
- **Template variables.** Any text setting can use `{{input.question}}` for a run input or `{{Node name.text}}` for the output of an earlier node. The available variables are shown as chips under each text box; click one to insert it.
- **Save and run.** Run saves unsaved changes first, asks for the inputs declared on the Start node, and starts the run. While it runs, each node on the canvas shows its status: running, completed, failed, blocked or skipped.

## Node types

| Node | What it does | Output |
|------|--------------|--------|
| **Start** | Entry point. Lists the input fields a run asks for. | each input field |
| **LLM agent** | Sends a system prompt and a prompt to the model. Can require a JSON reply. | `text`, and `json` when JSON is on |
| **RAG agent** | Searches a knowledge base for the question and answers only from the passages it found, citing them as [1], [2]. | `text`, `sources` |
| **Tool agent** | Gives the model a task and a set of tools. The model decides which tools to call, reads the results and repeats until it can answer or reaches the step limit. | `text`, `tool_calls` |
| **Condition** | Compares a value with an operator (equals, contains, greater than, is empty and others) and continues down the true or false branch. | `result`, `branch` |
| **Text template** | Builds text from earlier outputs without calling a model. | `text` |
| **End** | Sets the final result of the run. Left empty, it passes through the output of the node before it. | `text` |

## Agent tools

All tools run locally and call no outside service.

| Tool | What it does |
|------|--------------|
| **Calculator** | Evaluates arithmetic exactly. It parses the expression instead of executing it, so it cannot run code. |
| **Knowledge base search** | Returns the top passages from the knowledge base selected on the agent node. |
| **Current date and time** | Returns the date, weekday and time in UTC. |
| **Text statistics** | Counts characters, words and sentences. |

## Guardrails

Guardrails attach to agent nodes in the **Guardrails** tab of the settings panel. Each runs on the node's input, its output, or both, and each has an action.

| Guardrail | Checks | Runs on | Uses the model? |
|-----------|--------|---------|-----------------|
| **Prompt injection** | Phrases that try to override instructions, such as "ignore all previous instructions" or "reveal your system prompt", plus any extra phrases you list. | Input | No |
| **PII detector** | Email addresses, phone numbers, credit card numbers (verified with the Luhn checksum), social security numbers and IP addresses. | Input, output or both | No |
| **Output schema** | The output is a JSON object and contains the keys you require. | Output | No |
| **Grounding check** | A RAG answer is supported by the passages it retrieved. The model scores the answer from 0 to 1 and lists unsupported claims; answers under your threshold are flagged. | Output | Yes |

| Action | Effect |
|--------|--------|
| **Warn** | The violation is recorded on the step and the run continues. |
| **Block** | The node is stopped and the run fails with the guardrail's message. |
| **Redact** (PII only) | Matches are replaced with tags such as `[EMAIL]` and the run continues with the masked text. On input, the model never sees the original. |

A guardrail that cannot produce a verdict, for example because its model call failed, is recorded as an error. It stops the run unless its action is Warn. A check that did not run is never reported as passed.

## Knowledge bases and RAG

- **Upload** `.txt`, `.md` or `.pdf` files up to 10 MB. Each file shows its status: pending, processing, ready or failed. A failed file shows the reason and can be re-indexed with one click.
- **Chunking** splits on paragraphs first and sentences second, with a configurable size and overlap.
- **Embeddings** come from Gemini and are stored in the same database as the chunk text. No vector database is needed.
- **Hybrid retrieval** ranks chunks two ways, by embedding similarity and by BM25 keyword score, then merges the two rankings with Reciprocal Rank Fusion. This finds passages that share meaning with the question as well as ones that share exact terms such as product names or numbers.
- **Retrieval tester** on the Knowledge page lets you ask a question and see the answer and the ranked passages without building a workflow.

## Run history

- The **Runs** page lists every execution with its status, duration and token count.
- A run's detail page shows the input, the final result and every step. Expanding a step shows its guardrail verdicts, output, tool calls, retrieved passages, the resolved input that was actually sent, and its log lines.
- Token counts are recorded per step and include the tokens a grounding check spent.

## Offline mock model

With no API key, or with `llm.provider: mock`, the backend uses a built-in stand-in that returns canned text and hash-based embeddings. It exists so the test suite and a first look at the UI need no key or network. Its answers are not meaningful.

## What is not included

- No login or user accounts. This is a single-user demo.
- Workflows cannot loop; connections must flow in one direction.
- Embeddings are searched in memory, which suits a few thousand chunks, not a large corpus.
- Runs are started manually. There are no schedules or triggers.
