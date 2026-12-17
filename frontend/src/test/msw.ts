// Minimal mock fetch helper for tests — no msw dependency
export function mockFetchOnce(status: number, body: unknown) {
  const isNoContent = status === 204 || status === 205 || status === 304
  globalThis.fetch = vi.fn().mockResolvedValueOnce(
    new Response(isNoContent ? null : JSON.stringify(body), {
      status,
      headers: isNoContent ? undefined : { "Content-Type": "application/json" },
    })
  )
}

export function mockFetchError(status: number, code: string, message: string) {
  globalThis.fetch = vi.fn().mockResolvedValueOnce(
    new Response(JSON.stringify({ error: { code, message } }), {
      status,
      headers: { "Content-Type": "application/json" },
    })
  )
}
