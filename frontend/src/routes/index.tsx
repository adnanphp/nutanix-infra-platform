import { createBrowserRouter } from "react-router"
import { MainLayout } from "@/components/layout/MainLayout"
import { ProtectedRoute } from "@/components/ProtectedRoute"
import { LoginPage } from "@/features/auth/LoginPage"
import { DashboardPage } from "@/features/dashboard/DashboardPage"
import { VMsPage } from "@/features/vms/VMsPage"
import { VMDetailPage } from "@/features/vms/VMDetailPage"
import { OperationsPage } from "@/features/operations/OperationsPage"
import { EventsPage } from "@/features/events/EventsPage"
import { MetricsPage } from "@/features/metrics/MetricsPage"
import { NotFoundPage } from "@/features/NotFoundPage"

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <MainLayout />,
        children: [
          { index: true, element: <DashboardPage /> },
          { path: "vms", element: <VMsPage /> },
          { path: "vms/:id", element: <VMDetailPage /> },
          { path: "operations", element: <OperationsPage /> },
          { path: "events", element: <EventsPage /> },
          { path: "metrics", element: <MetricsPage /> },
        ],
      },
    ],
  },
  { path: "*", element: <NotFoundPage /> },
])
