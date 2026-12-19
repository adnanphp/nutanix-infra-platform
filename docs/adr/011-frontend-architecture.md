# ADR-011: Frontend Architecture Decisions

## Status

Accepted

## Context

Phase 10 built the frontend for the Nutanix Infrastructure Platform.
Several decisions were made under constraints that future developers
need to understand: SSE authentication cannot use EventSource, toast
libraries have evolved, dark mode needs persistence, and i18n must
support EN/FR from day one.

## Decision

### 1. SSE Authentication: fetch + ReadableStream

The backend requires `Authorization: Bearer` headers on SSE endpoints.
Browser `EventSource` cannot send custom headers. We use
`fetch` + `ReadableStream` to parse SSE frames manually, implemented
in `useOperationEvents`.

### 2. Toast: Sonner

shadcn/ui now ships Sonner as its toast primitive. We use Sonner
instead of the deprecated Radix Toast + `useToast()` hook. Toasts are
mounted once in `main.tsx` and called via `toast.success/error` from
mutation callbacks.

### 3. Dark Mode: ThemeProvider + `.dark` class + localStorage

Follows the shadcn Vite dark mode pattern. `ThemeProvider` reads/writes
`localStorage` key `vite-ui-theme`, toggles `.dark` on `<html>`, and
supports `light`/`dark`/`system`.

### 4. i18n: i18next + react-i18next

Official react-i18next setup with JSON resource files. Languages: `en`
and `fr`. Language persisted to `localStorage` key `app-lang`.
Translation keys are namespaced (`vms.*`, `operations.*`, `events.*`,
`common.*`).

### 5. Loading State: Skeleton only when `isLoading && !data`

Avoids flicker during refetches. Pattern:
if (error) → ErrorState
if (isLoading && !data) → Skeleton
if (!data?.length) → EmptyState
return <Content data={data} />

text

### 6. E2E: Playwright, 5 key flows

Playwright with `webServer` launching the Vite dev server. Tests cover:
VM create → operation tracking, VM filters, VM detail, events log, dark
mode persistence. CI runs Playwright with backend started via
`docker compose`.

## Consequences

### Positive

- SSE works with authenticated backends without token-in-URL hacks.
- Sonner provides promise toasts, actions, and consistent styling.
- Dark mode persists across reloads and respects OS preference.
- i18n infrastructure is in place; adding languages is a JSON file.
- Skeleton loading avoids perceived flicker on refetch.
- E2E tests lock down critical user journeys before Phase 11.

### Negative / Trade-offs

- Manual SSE parsing means we maintain frame splitting logic
  (`\n\n` delimiter, `data: ` prefix).
- i18n key replacement is incremental; not all strings are translated
  in the first pass.
- Playwright E2E requires a running backend; CI must start
  `docker compose` before running tests.
- Sonner is a third-party dependency outside shadcn's core.
