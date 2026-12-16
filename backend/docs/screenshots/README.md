# Backend Screenshots

## Swagger UI — full API documentation

![Swagger UI](./swagger-v1-session67.png)

Shows:
- Tag descriptions for `meta` and `vms`
- Endpoint summaries + detailed descriptions
- Response models for 404, 422, 502 with the ErrorEnvelope schema
- Query parameter documentation (`power_state`, `name`, `limit`, `offset`)

## Prometheus /metrics output

See [metrics-output-session67.txt](./metrics-output-session67.txt).

Example lines:
backend_http_requests_total{method="GET",path="/api/v1/vms",status="200"} 1.0
backend_http_request_duration_seconds_count{method="GET",path="/api/v1/vms"} 1.0
backend_vm_operations_total{action="create",status="success"} 1.0

text

## Demo script output

See [demo-output-session67.txt](./demo-output-session67.txt).

`scripts/demo.sh` walks through:
1. Health check
2. Phase 1 upstream health
3. Create two VMs
4. List
5. Power on
6. Filter by power state
7. Delete
8. Error envelope (404)
9. Metrics sample

## Phase 7 — Auth & Security

### Swagger UI with auth endpoints (Phase 7.7)

![Swagger UI — Phase 7.7](./swagger-v1-session77.png)

The `auth` tag shows: register, login, refresh, me. The `vms` tag has 6
endpoints with security annotations (401, 403, 404 documented in each).

### Authorized request from Swagger

![Authorized Swagger](./swagger-authorized-session77.png)

After pasting the access token in the "Authorize" dialog, endpoints are
called with `Authorization: Bearer <token>`.

### Full lifecycle demo output

See [demo-output-session77.txt](./demo-output-session77.txt).

The demo runs the complete auth → VM lifecycle:
- Register → create org + user
- Login → get access + refresh tokens
- Use access token on `/auth/me`, `/vms` endpoints
- Create VM → power on → filter → delete
- Audit trail shows `user_id` attribution
- Security headers on responses
- 404 error envelope for missing VM
- 401 for unauthenticated requests
