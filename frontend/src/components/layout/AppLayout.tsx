import { LogOut, Shield, UserRound } from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../../auth/AuthProvider";
import { Button } from "../ui/Button";
import { canAccessInvestigations, isAdmin, isCitizen } from "../../utils/roles";

interface NavItem {
  label: string;
  to: string;
  show: boolean;
}

export function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const navItems: NavItem[] = [
    { label: "Dashboard", to: "/dashboard", show: true },
    { label: "Complaints", to: "/complaints", show: true },
    { label: "New Complaint", to: "/complaints/new", show: isCitizen(user?.role) },
    { label: "Investigations", to: "/investigations", show: canAccessInvestigations(user?.role) },
    { label: "Analytics", to: "/analytics", show: canAccessInvestigations(user?.role) },
    { label: "Graph", to: "/graph", show: canAccessInvestigations(user?.role) },
    { label: "Audit Logs", to: "/audit-logs", show: isAdmin(user?.role) },
    { label: "Profile", to: "/profile", show: true },
  ];

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <aside className="fixed inset-y-0 left-0 hidden w-72 border-r border-slate-800 bg-slate-950/95 px-5 py-6 lg:block">
        <NavLink to="/dashboard" className="flex items-center gap-3">
          <div className="rounded-2xl border border-cyan-400/30 bg-cyan-400/10 p-3 text-cyan-300">
            <Shield size={24} />
          </div>
          <div>
            <p className="text-lg font-bold tracking-wide text-white">CYBER-INTEL</p>
            <p className="text-xs uppercase tracking-[0.25em] text-cyan-300">Secure Console</p>
          </div>
        </NavLink>

        <nav className="mt-10 space-y-2">
          {navItems
            .filter((item) => item.show)
            .map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `block rounded-xl px-4 py-3 text-sm font-semibold transition ${
                    isActive
                      ? "border border-cyan-400/30 bg-cyan-400/10 text-cyan-100"
                      : "text-slate-400 hover:bg-slate-900 hover:text-white"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
        </nav>

        <div className="absolute bottom-6 left-5 right-5 rounded-2xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center gap-3">
            <div className="rounded-full bg-slate-800 p-2 text-cyan-300">
              <UserRound size={18} />
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-white">{user?.full_name}</p>
              <p className="text-xs text-slate-400">{user?.role}</p>
            </div>
          </div>
          <Button className="mt-4" variant="secondary" fullWidth onClick={handleLogout}>
            <LogOut className="mr-2" size={16} /> Logout
          </Button>
        </div>
      </aside>

      <div className="lg:pl-72">
        <header className="sticky top-0 z-10 border-b border-slate-800 bg-slate-950/90 px-4 py-4 backdrop-blur lg:hidden">
          <div className="flex items-center justify-between">
            <NavLink to="/dashboard" className="font-bold text-white">CYBER-INTEL</NavLink>
            <Button variant="secondary" onClick={handleLogout}>Logout</Button>
          </div>
          <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
            {navItems
              .filter((item) => item.show)
              .map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `shrink-0 rounded-full px-3 py-2 text-xs font-semibold ${
                      isActive ? "bg-cyan-400 text-slate-950" : "bg-slate-900 text-slate-300"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
          </div>
        </header>

        <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
