# ADR-004: Security Model

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** Adnan (project owner)
- **Context:** Phase 7 adds authentication, authorization, multi-tenancy, and audit to the VM management API. This ADR documents the security model and the reasoning behind each decision.

## Decisions

### Authentication: JWT access + refresh tokens

- **Access token**: 30 min TTL, carries `sub` (user id), `role`, `org`, `jti`
- **Refresh token**: 7 day TTL, carries `sub`, `jti` only
- **Signed** with HS256 using `settings.jwt_secret` (must be a strong random value in production)
- **`jti` (JWT ID)** on every token — enables future revocation lists and gives each token a unique fingerprint for audit
- Password hashing: **Argon2id** with library defaults (time_cost=3, memory_cost=64MB, parallelism=4)
- No user enumeration — same error message for "user not found" and "wrong password"

### Authorization: RBAC

Three roles, hierarchical in effect:

| Role | Can read VMs | Can write VMs | Notes |
|---|---|---|---|
| `viewer` | ✅ | ❌ | Read-only |
| `operator` | ✅ | ✅ | Day-to-day VM operations |
| `admin` | ✅ | ✅ | + user/org admin (future) |

Implemented via `require_role(*roles)` dependency factory.

### Multi-tenancy: organization-scoped queries

- Every VM belongs to exactly one `organization_id` (DB NOT NULL FK)
- Every query filters by `user.organization_id`
- Cross-org access returns **404, not 403** — do not leak resource existence
- OWASP BOLA mitigation: an attacker who guesses VM IDs of other tenants gets "not found"

### Audit trail: operations table

- Every VM action (create, power, delete) records an `Operation` row
- `user_id` attributing the action (nullable for system-initiated ops)
- `vm_ext_id` is a **snapshot reference**, not a FK — audit records outlive the resources they describe
- `started_at` / `finished_at` for duration tracking
- `status`: `pending | running | succeeded | failed`
- `message`: human-readable context (e.g., failure reason)

### Security headers

Set by `SecurityHeadersMiddleware` on every response:

- `X-Content-Type-Options: nosniff` — prevent MIME sniffing
- `X-Frame-Options: DENY` — prevent clickjacking
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Strict-Transport-Security` — set only when the request is over HTTPS (via `X-Forwarded-Proto`) or `environment=production`

## Consequences

**Positive:**
- Clear role model — every endpoint's required role is explicit in the route decorator
- Cross-org isolation enforced at three layers: DB (FK), service (filters), API (404)
- Audit trail survives resource deletion — meets compliance-style requirements
- Same error message for missing vs wrong password — no user enumeration
- `jti` enables future revocation without changing token format

**Negative:**
- No token revocation yet (7-day refresh window)
- No rate limiting on `/auth/login` (deferred to Phase 8)
- No OAuth2/OIDC external provider integration (deferred to Phase 12)
- No MFA

## Alternatives considered

- **Session cookies** — rejected: stateful, harder to scale, doesn't fit the API-first design
- **API keys only** — rejected: no per-user audit trail; API keys are long-lived and hard to rotate
- **OAuth2/OIDC in Phase 7** — rejected: adds an identity provider (Keycloak) and a whole debugging class before the auth model is validated. Planned for Phase 12 as a "swap the token source" exercise.
- **403 for cross-org access** — rejected: leaks the existence of the resource in another tenant. 404 is standard for BOLA mitigation.

## References

- OWASP API Security Top 10 (2023) — API1 BOLA, API2 Broken Auth, API3 BOPLA
- RFC 7519 (JWT) — `jti` claim
- RFC 6750 (Bearer tokens) — `WWW-Authenticate: Bearer` on 401
- argon2-cffi — password hashing defaults
