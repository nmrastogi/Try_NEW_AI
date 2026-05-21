# URL Shortener

A minimal URL shortener service built with Python and FastAPI. Supports custom short codes and visit tracking.

## Features

- Shorten any valid `http`/`https` URL
- Optional custom short codes
- Visit count tracking per short URL
- In-memory storage (no database required)
- Simple browser UI at `/`

## Requirements

- Python 3.10+
- FastAPI
- Uvicorn

## Setup

```bash
pip install -r requirements.txt
```

## Running

```bash
uvicorn main:app --reload
```

Server runs at `http://127.0.0.1:8000`

## API

### `POST /shorten`

Shorten a URL. `custom_code` is optional.

**Request**
```json
{
  "url": "https://example.com/some/long/path",
  "custom_code": "my-link"
}
```

**Response** `201`
```json
{
  "code": "my-link",
  "short_url": "/my-link"
}
```

**Errors**
| Status | Reason |
|--------|--------|
| 422 | Invalid URL or invalid custom code format |
| 409 | Custom code already taken |

---

### `GET /{code}`

Redirects to the original URL with a `307` status.

---

### `GET /stats/{code}`

Returns the original URL and visit count.

**Response** `200`
```json
{
  "code": "my-link",
  "original_url": "https://example.com/some/long/path",
  "visits": 42
}
```

**Errors**
| Status | Reason |
|--------|--------|
| 404 | Code not found |

## Custom Code Rules

- 3–32 characters
- Letters, digits, hyphens (`-`), and underscores (`_`) only

## Interactive Docs

Swagger UI available at `http://127.0.0.1:8000/docs`
