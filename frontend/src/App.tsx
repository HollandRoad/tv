import { NavLink, Route, Routes } from "react-router-dom";
import Broadcasts from "./pages/Broadcasts";
import Dashboard from "./pages/Dashboard";
import Programs from "./pages/Programs";
import Violations from "./pages/Violations";

const NAV = [
  { to: "/", label: "Dashboard", exact: true },
  { to: "/programs", label: "Programs" },
  { to: "/broadcasts", label: "Broadcasts" },
  { to: "/violations", label: "Violations" },
];

export default function App() {
  return (
    <div className="flex h-screen overflow-hidden bg-gray-50">
      {/* Sidebar */}
      <aside className="flex w-52 flex-col border-r border-gray-200 bg-white">
        <div className="border-b border-gray-100 px-5 py-4">
          <p className="text-xs font-semibold uppercase tracking-widest text-gray-400">TV Rights</p>
          <p className="mt-0.5 text-base font-semibold text-brand-600">Monitor</p>
        </div>
        <nav className="flex-1 space-y-0.5 p-3">
          {NAV.map(({ to, label, exact }) => (
            <NavLink
              key={to}
              to={to}
              end={exact}
              className={({ isActive }) =>
                `block rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-brand-50 text-brand-600"
                    : "text-gray-600 hover:bg-gray-100 hover:text-gray-900"
                }`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto p-8">
        <div className="mx-auto max-w-5xl">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/programs" element={<Programs />} />
            <Route path="/broadcasts" element={<Broadcasts />} />
            <Route path="/violations" element={<Violations />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}
