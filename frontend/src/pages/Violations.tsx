import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { type Violation, type ViolationFilters, getPrograms, getViolations, patchViolation } from "../api/client";
import StatusPill from "../components/StatusPill";
import ViolationBadge from "../components/ViolationBadge";

const VIOLATION_TYPES = [
  "unauthorized_channel",
  "unauthorized_platform_type",
  "max_diffusions_exceeded",
  "outside_contract_window",
  "unauthorized_country",
];

function ViolationDetail({ violation, onClose }: { violation: Violation; onClose: () => void }) {
  const qc = useQueryClient();
  const update = useMutation({
    mutationFn: (status: string) => patchViolation(violation.id, status),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["violations"] });
      qc.invalidateQueries({ queryKey: ["stats"] });
      onClose();
    },
  });

  return (
    <div className="fixed inset-y-0 right-0 z-40 w-96 overflow-y-auto border-l border-gray-200 bg-white p-6 shadow-xl">
      <div className="flex items-start justify-between">
        <h2 className="text-lg font-semibold">Violation #{violation.id}</h2>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-600">✕</button>
      </div>
      <dl className="mt-4 space-y-3 text-sm">
        <div>
          <dt className="text-gray-500">Type</dt>
          <dd className="mt-1"><ViolationBadge type={violation.violation_type} /></dd>
        </div>
        <div>
          <dt className="text-gray-500">Status</dt>
          <dd className="mt-1"><StatusPill status={violation.status} /></dd>
        </div>
        <div>
          <dt className="text-gray-500">Description</dt>
          <dd className="mt-1 text-gray-800">{violation.description}</dd>
        </div>
        <div>
          <dt className="text-gray-500">Detected</dt>
          <dd className="mt-1 text-gray-600">{new Date(violation.detected_at).toLocaleString()}</dd>
        </div>
        {violation.notes && (
          <div>
            <dt className="text-gray-500">Notes</dt>
            <dd className="mt-1 text-gray-600">{violation.notes}</dd>
          </div>
        )}
      </dl>
      <div className="mt-6 flex flex-col gap-2">
        {violation.status === "open" && (
          <button className="btn-primary" onClick={() => update.mutate("acknowledged")}>
            Acknowledge
          </button>
        )}
        {violation.status !== "resolved" && (
          <button className="btn-ghost border border-green-200 text-green-700 hover:bg-green-50" onClick={() => update.mutate("resolved")}>
            Mark as resolved
          </button>
        )}
        {violation.status !== "open" && (
          <button className="btn-ghost" onClick={() => update.mutate("open")}>
            Reopen
          </button>
        )}
      </div>
    </div>
  );
}

export default function Violations() {
  const [filters, setFilters] = useState<ViolationFilters>({});
  const [selected, setSelected] = useState<Violation | null>(null);

  const { data: programs } = useQuery({ queryKey: ["programs"], queryFn: getPrograms });
  const { data: violations, isLoading } = useQuery({
    queryKey: ["violations", filters],
    queryFn: () => getViolations(filters),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold text-gray-900">Violations</h1>

      <div className="flex flex-wrap gap-3 rounded-lg border border-gray-200 bg-white p-3 shadow-sm">
        <select
          className="input w-48"
          value={filters.program_id ?? ""}
          onChange={(e) => setFilters((f) => ({ ...f, program_id: e.target.value ? parseInt(e.target.value) : undefined }))}
        >
          <option value="">All programs</option>
          {programs?.map((p) => (
            <option key={p.id} value={p.id}>{p.title}</option>
          ))}
        </select>

        <select
          className="input w-40"
          value={filters.status ?? ""}
          onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value || undefined }))}
        >
          <option value="">All statuses</option>
          <option value="open">Open</option>
          <option value="acknowledged">Acknowledged</option>
          <option value="resolved">Resolved</option>
        </select>

        <select
          className="input w-52"
          value={filters.violation_type ?? ""}
          onChange={(e) => setFilters((f) => ({ ...f, violation_type: e.target.value || undefined }))}
        >
          <option value="">All types</option>
          {VIOLATION_TYPES.map((t) => (
            <option key={t} value={t}>{t.replace(/_/g, " ")}</option>
          ))}
        </select>

        <button className="btn-ghost" onClick={() => setFilters({})}>Clear</button>
      </div>

      {isLoading ? (
        <p className="text-sm text-gray-400">Loading…</p>
      ) : (
        <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-100 text-left text-xs font-medium uppercase tracking-wide text-gray-400">
                <th className="px-5 py-3">Program</th>
                <th className="px-5 py-3">Broadcast ID</th>
                <th className="px-5 py-3">Type</th>
                <th className="px-5 py-3">Detected</th>
                <th className="px-5 py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {violations?.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-5 py-8 text-center text-gray-400">No violations found.</td>
                </tr>
              )}
              {violations?.map((v) => (
                <tr
                  key={v.id}
                  className="cursor-pointer border-b border-gray-50 last:border-0 hover:bg-gray-50"
                  onClick={() => setSelected(v)}
                >
                  <td className="px-5 py-3 font-medium">
                    {programs?.find((p) => p.id === v.program_id)?.title ?? `#${v.program_id}`}
                  </td>
                  <td className="px-5 py-3 text-gray-500">#{v.broadcast_id}</td>
                  <td className="px-5 py-3"><ViolationBadge type={v.violation_type} /></td>
                  <td className="px-5 py-3 text-gray-500">{new Date(v.detected_at).toLocaleDateString()}</td>
                  <td className="px-5 py-3"><StatusPill status={v.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {selected && (
        <>
          <div className="fixed inset-0 z-30" onClick={() => setSelected(null)} />
          <ViolationDetail violation={selected} onClose={() => setSelected(null)} />
        </>
      )}
    </div>
  );
}
