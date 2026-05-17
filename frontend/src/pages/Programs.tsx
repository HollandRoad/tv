import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { type Program, type ProgramPayload, createProgram, deleteProgram, getBroadcasts, getPrograms, updateProgram } from "../api/client";

const EMPTY_FORM: ProgramPayload = {
  title: "",
  type: "movie",
  allowed_channels: [],
  allowed_svod: false,
  allowed_avod: false,
  allowed_fvod: false,
  allowed_countries: [],
  max_diffusions: null,
  contract_start: null,
  contract_end: null,
  notes: null,
};

function ProgramModal({
  initial,
  onClose,
}: {
  initial: ProgramPayload & { id?: number };
  onClose: () => void;
}) {
  const qc = useQueryClient();
  const [form, setForm] = useState(initial);

  const isEdit = !!initial.id;

  const save = useMutation({
    mutationFn: () =>
      isEdit ? updateProgram(initial.id!, form) : createProgram(form),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["programs"] });
      onClose();
    },
  });

  const set = (field: keyof ProgramPayload, value: unknown) =>
    setForm((f) => ({ ...f, [field]: value }));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="w-full max-w-lg rounded-xl bg-white p-6 shadow-xl">
        <h2 className="mb-4 text-lg font-semibold">{isEdit ? "Edit program" : "Add program"}</h2>
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Title</label>
              <input className="input" value={form.title} onChange={(e) => set("title", e.target.value)} />
            </div>
            <div>
              <label className="label">Type</label>
              <select className="input" value={form.type} onChange={(e) => set("type", e.target.value)}>
                <option value="movie">Movie</option>
                <option value="series">Series</option>
                <option value="documentary">Documentary</option>
              </select>
            </div>
          </div>
          <div>
            <label className="label">Allowed channels (comma-separated)</label>
            <input
              className="input"
              value={form.allowed_channels.join(", ")}
              onChange={(e) => set("allowed_channels", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))}
            />
          </div>
          <div>
            <label className="label">Allowed countries (ISO codes, comma-separated)</label>
            <input
              className="input"
              value={form.allowed_countries.join(", ")}
              onChange={(e) => set("allowed_countries", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))}
            />
          </div>
          <div className="flex gap-6">
            {(["allowed_svod", "allowed_avod", "allowed_fvod"] as const).map((k) => (
              <label key={k} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={!!form[k]}
                  onChange={(e) => set(k, e.target.checked)}
                />
                {k.replace("allowed_", "").toUpperCase()}
              </label>
            ))}
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="label">Max diffusions</label>
              <input
                className="input"
                type="number"
                value={form.max_diffusions ?? ""}
                onChange={(e) => set("max_diffusions", e.target.value ? parseInt(e.target.value) : null)}
              />
            </div>
            <div>
              <label className="label">Contract start</label>
              <input
                className="input"
                type="date"
                value={form.contract_start ?? ""}
                onChange={(e) => set("contract_start", e.target.value || null)}
              />
            </div>
            <div>
              <label className="label">Contract end</label>
              <input
                className="input"
                type="date"
                value={form.contract_end ?? ""}
                onChange={(e) => set("contract_end", e.target.value || null)}
              />
            </div>
          </div>
          <div>
            <label className="label">Notes</label>
            <textarea className="input" rows={2} value={form.notes ?? ""} onChange={(e) => set("notes", e.target.value || null)} />
          </div>
        </div>
        <div className="mt-5 flex justify-end gap-2">
          <button onClick={onClose} className="btn-ghost">Cancel</button>
          <button onClick={() => save.mutate()} disabled={save.isPending || !form.title} className="btn-primary">
            {save.isPending ? "Saving…" : "Save"}
          </button>
        </div>
      </div>
    </div>
  );
}

function DetailPanel({ program, onClose }: { program: Program; onClose: () => void }) {
  const { data: broadcasts } = useQuery({
    queryKey: ["broadcasts", { title: program.title }],
    queryFn: () => getBroadcasts({ title: program.title }),
  });

  const unmatched = broadcasts?.filter((b) => b.program_id !== program.id) ?? [];

  return (
    <div className="fixed inset-y-0 right-0 z-40 w-96 overflow-y-auto border-l border-gray-200 bg-white p-6 shadow-xl">
      <div className="flex items-start justify-between">
        <h2 className="text-lg font-semibold">{program.title}</h2>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-600">✕</button>
      </div>
      <dl className="mt-4 space-y-2 text-sm">
        <Row label="Type" value={program.type} />
        <Row label="Channels" value={program.allowed_channels.join(", ") || "—"} />
        <Row label="Countries" value={program.allowed_countries.join(", ") || "—"} />
        <Row label="SVOD" value={program.allowed_svod ? "Yes" : "No"} />
        <Row label="AVOD" value={program.allowed_avod ? "Yes" : "No"} />
        <Row label="FVOD" value={program.allowed_fvod ? "Yes" : "No"} />
        <Row label="Max diffusions" value={program.max_diffusions ?? "Unlimited"} />
        <Row label="Contract" value={`${program.contract_start ?? "—"} → ${program.contract_end ?? "—"}`} />
        {program.notes && <Row label="Notes" value={program.notes} />}
      </dl>
      <h3 className="mt-6 text-sm font-semibold text-gray-700">
        Broadcast history
        {broadcasts != null && (
          <span className="ml-2 font-normal text-gray-400 text-xs">
            {broadcasts.length} found
          </span>
        )}
      </h3>
      {!broadcasts?.length ? (
        <p className="mt-2 text-sm text-gray-400">No broadcasts found.</p>
      ) : (
        <ul className="mt-2 space-y-1 text-sm">
          {broadcasts.map((b) => (
            <li
              key={b.id}
              className={`flex justify-between rounded px-1.5 py-1 ${
                b.program_id === program.id
                  ? "text-gray-700"
                  : "bg-amber-50 text-amber-700"
              }`}
            >
              <span className="truncate mr-2">
                {b.air_date} — {b.channel}
                {b.program_id !== program.id && (
                  <span className="ml-1 text-xs text-amber-500 italic">"{b.raw_title}"</span>
                )}
              </span>
              <span className="shrink-0 text-xs text-gray-400">{b.country}</span>
            </li>
          ))}
        </ul>
      )}
      {unmatched.length > 0 && (
        <p className="mt-3 text-xs text-amber-600">
          {unmatched.length} near-match{unmatched.length !== 1 ? "es" : ""} found in EPG but below the match threshold.
        </p>
      )}
    </div>
  );
}

function Row({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="flex justify-between">
      <dt className="text-gray-500">{label}</dt>
      <dd className="font-medium text-gray-800">{value}</dd>
    </div>
  );
}

export default function Programs() {
  const qc = useQueryClient();
  const { data: programs, isLoading } = useQuery({ queryKey: ["programs"], queryFn: getPrograms });
  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState<Program | null>(null);
  const [detail, setDetail] = useState<Program | null>(null);

  const del = useMutation({
    mutationFn: (id: number) => deleteProgram(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["programs"] }),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-gray-900">Programs</h1>
        <button className="btn-primary" onClick={() => { setEditing(null); setShowModal(true); }}>
          + Add program
        </button>
      </div>

      {isLoading ? (
        <p className="text-sm text-gray-400">Loading…</p>
      ) : (
        <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-100 text-left text-xs font-medium uppercase tracking-wide text-gray-400">
                <th className="px-5 py-3">Title</th>
                <th className="px-5 py-3">Type</th>
                <th className="px-5 py-3">Channels</th>
                <th className="px-5 py-3">Platforms</th>
                <th className="px-5 py-3">Max diffusions</th>
                <th className="px-5 py-3">Contract</th>
                <th className="px-5 py-3"></th>
              </tr>
            </thead>
            <tbody>
              {programs?.map((p) => (
                <tr
                  key={p.id}
                  className="cursor-pointer border-b border-gray-50 last:border-0 hover:bg-gray-50"
                  onClick={() => setDetail(p)}
                >
                  <td className="px-5 py-3 font-medium">{p.title}</td>
                  <td className="px-5 py-3 capitalize text-gray-600">{p.type}</td>
                  <td className="px-5 py-3 text-gray-600">{p.allowed_channels.join(", ") || "—"}</td>
                  <td className="px-5 py-3 text-gray-600">
                    {[p.allowed_svod && "SVOD", p.allowed_avod && "AVOD", p.allowed_fvod && "FVOD"].filter(Boolean).join(", ") || "—"}
                  </td>
                  <td className="px-5 py-3 text-gray-600">{p.max_diffusions ?? "∞"}</td>
                  <td className="px-5 py-3 text-gray-500 text-xs">
                    {p.contract_start} → {p.contract_end}
                  </td>
                  <td className="px-5 py-3" onClick={(e) => e.stopPropagation()}>
                    <button
                      className="mr-2 text-xs text-blue-600 hover:underline"
                      onClick={() => { setEditing(p); setShowModal(true); }}
                    >
                      Edit
                    </button>
                    <button
                      className="text-xs text-red-500 hover:underline"
                      onClick={() => del.mutate(p.id)}
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showModal && (
        <ProgramModal
          initial={editing ? { ...editing } : EMPTY_FORM}
          onClose={() => { setShowModal(false); setEditing(null); }}
        />
      )}

      {detail && (
        <>
          <div className="fixed inset-0 z-30" onClick={() => setDetail(null)} />
          <DetailPanel program={detail} onClose={() => setDetail(null)} />
        </>
      )}
    </div>
  );
}
