import { NavLink, Outlet, useNavigate } from "react-router"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import { clearToken } from "@/lib/auth"
import { useTranslation } from "react-i18next"
import { ModeToggle } from "@/components/mode-toggle"

const NAV_ITEMS = [
  { to: "/", label: "Overview", end: true },
  { to: "/vms", label: "Virtual Machines" },
  { to: "/operations", label: "Operations" },
  { to: "/events", label: "Events" },
]

export function MainLayout() {
  const { t } = useTranslation()
  const navigate = useNavigate()

  function handleLogout() {
    clearToken()
    navigate("/login", { replace: true })
  }

  return (
    <div className="flex min-h-svh">
      <aside className="flex w-64 flex-col border-r bg-muted/40 p-4">
        <div className="mb-6">
          <h2 className="text-lg font-bold">Nutanix Platform</h2>
          <p className="text-xs text-muted-foreground">Infrastructure Management</p>
        </div>

        <Separator className="mb-4" />

        <nav className="flex flex-1 flex-col gap-1">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
</nav>

        <Separator className="my-4" />

        <Button variant="outline" onClick={handleLogout}>
          Logout
        </Button>
      </aside>

      <div className="flex flex-1 flex-col">
        <header className="flex h-16 items-center border-b px-6">
          <h1 className="text-xl font-semibold">Nutanix Infrastructure Platform</h1>
          <ModeToggle />
    </header>

        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
