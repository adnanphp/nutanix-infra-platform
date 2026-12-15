# ADR-003: Consistent Error Envelope

- **Status:** Accepted
- **Date:** 2026-12-15
- **Deciders:** Adnan (project owner)
- **Context:** FastAPI's default error responses use `{"detail": ...}`. That's fine for a prototype but inconsistent across error sources: `HTTPException` returns `{"detail": "..."}`, validation errors return `{"detail": [...]}`, custom exceptions return whatever we raise. A frontend must handle three shapes.

## Decision

Use a **consistent error envelope** for every non-2xx response:

```json
{
  "error": {
    "code": "not_found",
    "message": "VM 999 not found"
  }
}
Optional details field for structured context (e.g. Pydantic validation errors).

Error codes are short, snake_case, stable strings: not_found, validation_error, upstream_error, http_error.

Implemented in app/api/errors.py via @app.exception_handler(HTTPException) and @app.exception_handler(RequestValidationError).

Consequences
Positive:

Frontend can handle errors uniformly — one parser handles every failure

Error codes are stable contracts — the message can change without breaking clients

HTTP status codes preserved — 404 + code: not_found, 422 + code: validation_error, etc.

OpenAPI response models document the envelope shape

Easier to test — assertions are body["error"]["code"] == "not_found" instead of guessing between detail (str) and detail (list)

Negative:

Deviates from FastAPI default — anyone expecting {"detail": ...} will be surprised. Mitigated: the OpenAPI docs document the envelope.

Requires custom exception handlers, not just raising HTTPException

Slightly more verbose response bodies

Alternatives considered
FastAPI default {"detail": ...} — rejected: different error sources produce different detail shapes (string vs list vs dict). Frontend needs three parsers.

RFC 7807 Problem Details (application/problem+json) — rejected: more verbose, overkill for this project's scope, less familiar to most JS frontend devs than a simple {error: {...}} shape.

Include the original HTTP status in the envelope — rejected: response.status_code is authoritative; duplication invites drift.

Error code vocabulary
Code	Status	Meaning
not_found	404	Resource does not exist
validation_error	422	Request body/params failed validation
upstream_error	502	AHV upstream call failed
http_error	(any)	Fallback for other HTTPException uses
References
app/api/errors.py — implementation

app/api/v1/schemas/error.py — Pydantic schema for OpenAPI docs

tests/unit/test_vms_api.py::test_error_envelope_for_404 — regression test
