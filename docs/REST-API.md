# OpenAI-Chats REST API Reference

This reference documents the current FastAPI surface used by the local web app.

## Base URLs

| Mode | Base URL |
|------|----------|
| Docker Compose | `http://localhost/api` |
| Direct backend development | `http://localhost:8000/api` |

Interactive OpenAPI docs are available when the backend is running directly:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## Authentication

The shipped API is intended for trusted, single-user local deployment. It has no built-in authentication layer.

## Error Format

Most errors are returned as:

```json
{
  "detail": "Error message"
}
```

## Core Response Shapes

### Conversation Summary

```json
{
  "id": "6974cc29-45d8-8327-a6dc-ef1ef0a82f46",
  "title": "Example conversation",
  "create_time": 1700000000,
  "update_time": 1700001000,
  "message_count": 24,
  "model": "gpt-4",
  "tags": ["research"],
  "is_favorite": false
}
```

### Import / Embedding Progress

```json
{
  "status": "processing",
  "current": 10,
  "total": 50,
  "percent": 20.0,
  "message": "Importing conversations..."
}
```

## Endpoints

### GET /api/health

Checks database connectivity.

Response:

```json
{
  "status": "ok",
  "database": "connected"
}
```

### GET /api/conversations

Lists conversations.

Query parameters:

| Parameter | Description |
|-----------|-------------|
| `sort_by` | `date`, `title`, or `messages` |
| `order` | `asc` or `desc` |
| `limit` | page size |
| `offset` | pagination offset |
| `tag` | optional tag filter |

Response:

```json
{
  "total": 150,
  "offset": 0,
  "limit": 50,
  "items": []
}
```

### GET /api/conversations/{conversation_id}

Returns a conversation with its messages.

### DELETE /api/conversations/{conversation_id}

Deletes a conversation.

Returns `204 No Content` on success.

### POST /api/search

Search request body:

```json
{
  "query": "machine learning",
  "from_date": "2024-01-01",
  "to_date": "2024-12-31",
  "limit": 20,
  "offset": 0,
  "search_type": "keyword"
}
```

`search_type` supports `keyword`, `semantic`, and `hybrid`.

Search result items currently use `preview` and `relevance_score`:

```json
{
  "conversation_id": "6974cc29-45d8-8327-a6dc-ef1ef0a82f46",
  "title": "ML Basics",
  "create_time": 1700000000,
  "match_count": 3,
  "preview": "...matching excerpt...",
  "relevance_score": 0.95
}
```

### GET /api/conversations/{conversation_id}/export

Exports one conversation.

Query parameters:

| Parameter | Description |
|-----------|-------------|
| `format` | `md`, `json`, `yaml`, `html`, `xml`, `csv`, or `xlsx` |

Returns a downloadable file.

### GET /api/export/batch

Exports multiple conversations in one response.

Query parameters:

| Parameter | Description |
|-----------|-------------|
| `ids` | comma-separated conversation IDs |
| `format` | export format |

### GET /api/tags

Lists tags with usage counts.

### GET /api/conversations/{conversation_id}/tags

Lists tags for one conversation.

### POST /api/conversations/{conversation_id}/tags

Request body:

```json
{
  "tag_name": "important"
}
```

### DELETE /api/conversations/{conversation_id}/tags/{tag_name}

Removes a tag.

### PUT /api/tags/{tag_name}

Renames a tag.

Request body:

```json
{
  "new_name": "renamed-tag"
}
```

### POST /api/conversations/{conversation_id}/favorite

Toggles favorite state.

Response:

```json
{
  "is_favorite": true
}
```

### GET /api/favorites

Lists favorited conversations using the same paginated shape as `/api/conversations`.

### POST /api/import

Starts an additive refresh of the local archive from a ChatGPT ZIP upload. The ZIP must contain one `conversations.json` at the root or inside a single wrapper folder.

Request type: `multipart/form-data` with field `file`

Constraints:

- ZIP only
- ZIP uploads are streamed to temporary storage. The CLI also accepts extracted folders.
- Only one web import may be pending or processing at a time (`409 Conflict` for another upload).

Response status: `202 Accepted`

Response body:

```json
{
  "status": "pending",
  "current": 0,
  "total": 0,
  "percent": 0.0,
  "message": "Import queued..."
}
```

### GET /api/import/progress

Returns the current import progress as JSON. A `complete` response from a refresh includes a committed `delta`:

```json
{
  "conversations_added": 2,
  "conversations_updated": 6,
  "conversations_unchanged": 1770,
  "messages_added": 17,
  "no_changes": false
}
```

An unchanged repeat reports `no_changes: true`. Failed imports report `status: "error"` with a reason and no delta, and leave saved archive content unchanged. Legacy completed progress without a delta is restored as `idle` on restart.

### GET /api/import/progress/stream

Streams the same progress objects as Server-Sent Events and ends on terminal status. Processing counts are provisional; the delta is present only on completion.

### GET /api/embeddings/stats

Returns embedding coverage stats.

### Local Ollama embeddings

Select `embedding_provider: "ollama"` and an installed `ollama_model` through `/api/settings` to use the local index for semantic and hybrid search. The local routes do not use an OpenAI key.

| Endpoint | Purpose |
|---|---|
| `GET /api/embeddings/local/models` | List installed local embedding models from Ollama. |
| `GET /api/embeddings/local/coverage` | Return indexed and total eligible messages by UTC conversation year for the selected model. |
| `GET /api/embeddings/local/job` | Return the current persisted job or `null`. |
| `POST /api/embeddings/local/job` | Start an index of missing messages; send `{"rebuild": true}` to include already indexed messages. |
| `POST /api/embeddings/local/job/control` | Send the current `run_id` and `action` (`pause`, `resume`, or `stop`). |

The single local queue saves each batch before the next starts. Pause and stop take effect after the current batch. An interrupted run can be restarted from its durable checkpoint; a full rerun replaces vectors only as new batches commit. Changing the installed model revision requires a new job rather than mixing vectors.

The job response includes `elapsed_seconds` (active time only), `messages_per_second` (mean rate for timed batches), and `eta_seconds` (remaining messages at that rate). Estimates are unavailable before the first timed batch. `timing_partial` identifies jobs that contain batches from before timing was recorded. The dashboard also has a color-coded batch key and details on hover.

### GET /api/embeddings/estimate

Estimates embedding cost.

Optional query parameter:

| Parameter | Description |
|-----------|-------------|
| `model` | embedding model name |

### POST /api/embeddings/generate

Starts embedding generation.

Request body:

```json
{
  "model": "text-embedding-3-small",
  "batch_size": 100,
  "estimate_only": false,
  "max_cost": 5.0
}
```

### POST /api/embeddings/cancel

Requests cancellation of embedding generation.

### GET /api/embeddings/progress

Returns embedding progress as JSON.

### GET /api/embeddings/progress/stream

Streams embedding progress as Server-Sent Events.

### POST /api/embeddings/validate-key

Validates either a supplied OpenAI API key or the stored key.

Request body:

```json
{
  "api_key": "sk-..."
}
```

### GET /api/settings

Returns user settings.

Current fields:

```json
{
  "theme": "light",
  "default_export_format": "md",
  "openai_api_key": null,
  "sidebar_open": true,
  "embedding_model": "text-embedding-3-small",
  "items_per_page": 50
}
```

### PUT /api/settings

Updates any subset of settings.

Request body example:

```json
{
  "theme": "dark",
  "items_per_page": 25
}
```

## Rate Limiting

The app configures rate limiting at 100 requests per minute per IP by default.

## See Also

- [README.md](../README.md)
- [DEPLOYMENT.md](DEPLOYMENT.md)
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- [API.md](API.md)
