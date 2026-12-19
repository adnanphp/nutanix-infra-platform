/**
 * Pact consumer test — defines the contract between frontend and backend.
 * Run with: npx jest contracts/consumer/vms.pact.test.ts
 * Generates pacts/frontend-backend.json
 */
import { PactV3, MatchersV3 } from "@pact-foundation/pact"
import path from "path"

const { like, eachLike } = MatchersV3

const provider = new PactV3({
  consumer: "frontend",
  provider: "backend",
  dir: path.resolve(process.cwd(), "pacts"),
})

describe("VM API contract", () => {
  test("GET /api/v1/vms returns a list of VMs", async () => {
    provider
      .given("VMs exist")
      .uponReceiving("a request for the VM list")
      .withRequest({
        method: "GET",
        path: "/api/v1/vms",
        headers: { Authorization: like("Bearer token") },
      })
      .willRespondWith({
        status: 200,
        body: {
          data: eachLike({
            id: like(1),
            name: like("test-vm"),
            power_state: like("ON"),
            memory_size_mib: like(1024),
          }),
          total: like(1),
          limit: like(50),
          offset: like(0),
        },
      })

    await provider.executeTest(async (mockServer) => {
      const res = await fetch(`${mockServer.url}/api/v1/vms`, {
        headers: { Authorization: "Bearer token" },
      })
      expect(res.status).toBe(200)
      const body = await res.json()
      expect(body.data).toBeInstanceOf(Array)
    })
  })

  test("POST /api/v1/vms creates a VM and returns an operation", async () => {
    provider
      .given("AHV is available")
      .uponReceiving("a request to create a VM")
      .withRequest({
        method: "POST",
        path: "/api/v1/vms",
        headers: { Authorization: like("Bearer token") },
        body: {
          name: "pact-vm",
          cluster_ext_id: "mock-cluster-001",
          memory_size_mib: 1024,
        },
      })
      .willRespondWith({
        status: 202,
        body: {
          operation_id: like(42),
          status: like("pending"),
          status_url: like("/api/v1/operations/42"),
        },
      })

    await provider.executeTest(async (mockServer) => {
      const res = await fetch(`${mockServer.url}/api/v1/vms`, {
        method: "POST",
        headers: {
          Authorization: "Bearer token",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name: "pact-vm",
          cluster_ext_id: "mock-cluster-001",
          memory_size_mib: 1024,
        }),
      })
      expect(res.status).toBe(202)
      const body = await res.json()
      expect(body.operation_id).toBeDefined()
    })
  })
})
