import { useQuery } from "@tanstack/react-query";
import { getStats, getViolations } from "../api/client";
import ScreeningPanel from "../components/ScreeningPanel";
import StatusPill from "../components/StatusPill";
import ViolationBadge from "../components/ViolationBadge";

function KpiCard({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
      <p className="text-xs font-medium uppercase tracking-wide text-gray-500">{label}</p>
      <p className="mt-1 text-3xl font-semibold text-gray-900">{value}</p>
    </div>
  );
}

export default function Dashboard() {
  const { data: stats } = useQuery({ queryKey: ["stats"], queryFn: getStats });
  const { data: violations } = useQuery({
    queryKey: ["violations", { status: "open" }],
    queryFn: () => getViolations({ status: "open" }),
  });

  const recent = violations?.slice(0, 10) ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-gray-900">Dashboard</h1>
        <p className="mt-0.5 text-sm text-gray-500">TV rights compliance overview</p>
      </div>

      <ScreeningPanel />

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <KpiCard label="Total programs" value={stats?.total_programs ?? "—"} />
        <KpiCard label="Broadcasts (7 days)" value={stats?.broadcasts_7d ?? "—"} />
        <KpiCard label="Open violations" value={stats?.open_violations ?? "—"} />
        <KpiCard label="Programs at risk" value={stats?.programs_at_risk ?? "—"} />
      </div>

      <div className="rounded-lg border border-gray-200 bg-white shadow-sm">
        <div className="border-b border-gray-100 px-5 py-3">
          <h2 className="text-sm font-semibold text-gray-700">Recent open violations</h2>
        </div>
        {recent.length === 0 ? (
          <p className="px-5 py-8 text-center text-sm text-gray-400">No open violations.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-100 text-left text-xs font-medium uppercase tracking-wide text-gray-400">
                <th className="px-5 py-3">Program ID</th>
                <th className="px-5 py-3">Type</th>
                <th className="px-5 py-3">Detected</th>
                <th className="px-5 py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {recent.map((v) => (
                <tr key={v.id} className="border-b border-gray-50 last:border-0 hover:bg-gray-50">
                  <td className="px-5 py-3 font-medium">#{v.program_id}</td>
                  <td className="px-5 py-3">
                    <ViolationBadge type={v.violation_type} />
                  </td>
                  <td className="px-5 py-3 text-gray-500">{new Date(v.detected_at).toLocaleDateString()}</td>
                  <td className="px-5 py-3">
                    <StatusPill status={v.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
