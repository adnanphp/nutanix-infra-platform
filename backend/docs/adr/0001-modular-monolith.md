# ADR-001: Modular Monolith Over Microservices

- **Status:** Accepted
- **Date:** 2026-12-11
- **Deciders:** Adnan (project owner)
- **Context:** Phase 6 begins the backend for the Nutanix Infrastructure Management Platform.

## Decision

Build the backend as a **modular monolith** with clean architecture layers:
api → application → domain ← infrastructure

text

Single deployable unit, single database, but strict internal boundaries enforced by architecture tests (`tests/unit/test_architecture.py`).

## Consequences

**Positive:**
- Simpler deployment, debugging, and testing than microservices
- Layer boundaries give most of the modularity benefit without distributed-systems complexity
- Refactoring to microservices later is possible if a module's load profile justifies it — the domain layer stays unchanged
- One CI pipeline, one Docker image, one log stream

**Negative:**
- Independent scaling requires extracting modules first
- Shared database can encourage cross-module coupling if discipline lapses — mitigated by the architecture test

## Alternatives considered

- **Microservices from day one** — rejected: no load evidence justifies the operational cost, and distributed transactions (saga) would dominate development time before the first feature ships
- **Single-layer app** (FastAPI routes call SQLAlchemy directly) — rejected: does not demonstrate the DDD/SOLID/clean-architecture capability this phase is meant to prove

## References

- Martin Fowler, *Patterns of Enterprise Application Architecture*
- Alistair Cockburn, *Hexagonal Architecture (Ports & Adapters)*
