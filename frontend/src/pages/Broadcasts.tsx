import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  type BroadcastFilters,
  type CountryEntry,
  getBroadcasts,
  getAvailableCountries,
  getPrograms,
} from "../api/client";

const SOURCES = [
  { value: "tvmaze", label: "TVmaze (TV schedules)" },
  { value: "justwatch", label: "JustWatch (streaming)" },
  { value: "manual", label: "Manual" },
];

const PLATFORM_TYPES = [
  { value: "tv", label: "TV (broadcast)" },
  { value: "svod", label: "SVOD" },
  { value: "avod", label: "AVOD" },
  { value: "fvod", label: "FVOD" },
];

const PLATFORM_BADGE: Record<string, string> = {
  tv: "bg-blue-50 text-blue-700",
  svod: "bg-purple-50 text-purple-700",
  avod: "bg-orange-50 text-orange-700",
  fvod: "bg-teal-50 text-teal-700",
};

function PlatformBadge({ type }: { type: string }) {
  return (
    <span
      className={`inline-block rounded px-1.5 py-0.5 text-xs font-medium uppercase tracking-wide ${PLATFORM_BADGE[type] ?? "bg-gray-100 text-gray-600"}`}
    >
      {type}
    </span>
  );
}

export default function Broadcasts() {
  const [filters, setFilters] = useState<BroadcastFilters>({});
  const [matchedFilter, setMatchedFilter] = useState("all");
  const [channelInput, setChannelInput] = useState("");
  const [titleInput, setTitleInput] = useState("");

  const { data: programs } = useQuery({ queryKey: ["programs"], queryFn: getPrograms });
  const { data: countriesData } = useQuery({
    queryKey: ["available-countries"],
    queryFn: getAvailableCountries,
    staleTime: Infinity,
  });
  const { data: broadcasts, isLoading } = useQuery({
    queryKey: ["broadcasts", filters],
    queryFn: () => getBroadcasts(filters),
  });

  const allCountries: CountryEntry[] = (countriesData?.regions ?? []).flatMap((r) => r.countries);

  const applyMatchedFilter = (val: string) => {
    setMatchedFilter(val);
    setFilters((f) => ({ ...f, matched: val === "all" ? undefined : val === "matched" }));
  };

  const applyChannelFilter = () => {
    setFilters((f) => ({ ...f, channel: channelInput.trim() || undefined }));
  };

  const applyTitleFilter = () => {
    setFilters((f) => ({ ...f, title: titleInput.trim() || undefined }));
  };

  const clearAll = () => {
    setFilters({});
    setMatchedFilter("all");
    setChannelInput("");
    setTitleInput("");
  };

  const hasActiveFilters =
    Object.values(filters).some((v) => v !== undefined) || matchedFilter !== "all";

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-gray-900">Broadcasts</h1>
        {broadcasts != null && (
          <span className="text-sm text-gray-500">
            {broadcasts.length} result{broadcasts.length !== 1 ? "s" : ""}
          </span>
        )}
      </div>

      {/* Filter bar */}
      <div className="rounded-lg border border-gray-200 bg-white p-3 shadow-sm space-y-3">
        {/* Row 1 */}
        <div className="flex flex-wrap gap-3">
          {/* Source */}
          <select
            className="input w-52"
            value={filters.source ?? ""}
            onChange={(e) =>
              setFilters((f) => ({ ...f, source: e.target.value || undefined }))
            }
          >
            <option value="">All sources</option>
            {SOURCES.map((s) => (
              <option key={s.value} value={s.value}>{s.label}</option>
            ))}
          </select>

          {/* Platform type */}
          <select
            className="input w-44"
            value={filters.platform_type ?? ""}
            onChange={(e) =>
              setFilters((f) => ({ ...f, platform_type: e.target.value || undefined }))
            }
          >
            <option value="">All platforms</option>
            {PLATFORM_TYPES.map((p) => (
              <option key={p.value} value={p.value}>{p.label}</option>
            ))}
          </select>

          {/* Country */}
          <select
            className="input w-52"
            value={filters.country ?? ""}
            onChange={(e) =>
              setFilters((f) => ({ ...f, country: e.target.value || undefined }))
            }
          >
            <option value="">All countries</option>
            {allCountries.map((c) => (
              <option key={c.code} value={c.code}>
                {c.flag} {c.name}
              </option>
            ))}
          </select>

          {/* Program */}
          <select
            className="input w-48"
            value={filters.program_id ?? ""}
            onChange={(e) =>
              setFilters((f) => ({
                ...f,
                program_id: e.target.value ? parseInt(e.target.value) : undefined,
              }))
            }
          >
            <option value="">All programs</option>
            {programs?.map((p) => (
              <option key={p.id} value={p.id}>{p.title}</option>
            ))}
          </select>

          {/* Matched */}
          <select
            className="input w-36"
            value={matchedFilter}
            onChange={(e) => applyMatchedFilter(e.target.value)}
          >
            <option value="all">All matches</option>
            <option value="matched">Matched</option>
            <option value="unmatched">Unmatched</option>
          </select>
        </div>

        {/* Row 2 */}
        <div className="flex flex-wrap gap-3 items-end">
          {/* Title search */}
          <div className="flex gap-1.5">
            <input
              className="input w-48"
              type="text"
              placeholder="Title contains…"
              value={titleInput}
              onChange={(e) => setTitleInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && applyTitleFilter()}
            />
            <button className="btn-ghost" onClick={applyTitleFilter}>
              Search
            </button>
          </div>

          {/* Channel search */}
          <div className="flex gap-1.5">
            <input
              className="input w-44"
              type="text"
              placeholder="Channel contains…"
              value={channelInput}
              onChange={(e) => setChannelInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && applyChannelFilter()}
            />
            <button className="btn-ghost" onClick={applyChannelFilter}>
              Search
            </button>
          </div>

          {/* Date range */}
          <input
            className="input w-40"
            type="date"
            title="Air date from"
            value={filters.date_from ?? ""}
            onChange={(e) =>
              setFilters((f) => ({ ...f, date_from: e.target.value || undefined }))
            }
          />
          <input
            className="input w-40"
            type="date"
            title="Air date to"
            value={filters.date_to ?? ""}
            onChange={(e) =>
              setFilters((f) => ({ ...f, date_to: e.target.value || undefined }))
            }
          />

          {hasActiveFilters && (
            <button className="btn-ghost" onClick={clearAll}>
              Clear all
            </button>
          )}
        </div>
      </div>

      {/* Active filter chips */}
      {hasActiveFilters && (
        <div className="flex flex-wrap gap-2">
          {filters.source && (
            <Chip label={`Source: ${filters.source}`} onRemove={() => setFilters((f) => ({ ...f, source: undefined }))} />
          )}
          {filters.platform_type && (
            <Chip label={`Platform: ${filters.platform_type}`} onRemove={() => setFilters((f) => ({ ...f, platform_type: undefined }))} />
          )}
          {filters.country && (
            <Chip
              label={`Country: ${allCountries.find((c) => c.code === filters.country)?.flag ?? ""} ${filters.country}`}
              onRemove={() => setFilters((f) => ({ ...f, country: undefined }))}
            />
          )}
          {filters.program_id && (
            <Chip
              label={`Program: ${programs?.find((p) => p.id === filters.program_id)?.title ?? filters.program_id}`}
              onRemove={() => setFilters((f) => ({ ...f, program_id: undefined }))}
            />
          )}
          {matchedFilter !== "all" && (
            <Chip label={matchedFilter === "matched" ? "Matched only" : "Unmatched only"} onRemove={() => applyMatchedFilter("all")} />
          )}
          {filters.title && (
            <Chip label={`Title: ${filters.title}`} onRemove={() => { setFilters((f) => ({ ...f, title: undefined })); setTitleInput(""); }} />
          )}
          {filters.channel && (
            <Chip label={`Channel: ${filters.channel}`} onRemove={() => { setFilters((f) => ({ ...f, channel: undefined })); setChannelInput(""); }} />
          )}
          {filters.date_from && (
            <Chip label={`From: ${filters.date_from}`} onRemove={() => setFilters((f) => ({ ...f, date_from: undefined }))} />
          )}
          {filters.date_to && (
            <Chip label={`To: ${filters.date_to}`} onRemove={() => setFilters((f) => ({ ...f, date_to: undefined }))} />
          )}
        </div>
      )}

      {/* Table */}
      {isLoading ? (
        <p className="text-sm text-gray-400">Loading…</p>
      ) : (
        <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-100 text-left text-xs font-medium uppercase tracking-wide text-gray-400">
                <th className="px-5 py-3">Title</th>
                <th className="px-5 py-3">Channel</th>
                <th className="px-5 py-3">Platform</th>
                <th className="px-5 py-3">Country</th>
                <th className="px-5 py-3">Date</th>
                <th className="px-5 py-3">Source</th>
                <th className="px-5 py-3">Match</th>
                <th className="px-5 py-3">Score</th>
              </tr>
            </thead>
            <tbody>
              {broadcasts?.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-5 py-8 text-center text-gray-400">
                    No broadcasts found.
                  </td>
                </tr>
              )}
              {broadcasts?.map((b) => (
                <tr
                  key={b.id}
                  className={`border-b border-gray-50 last:border-0 ${
                    !b.matched ? "bg-amber-50 hover:bg-amber-100" : "hover:bg-gray-50"
                  }`}
                >
                  <td className="px-5 py-3 font-medium text-gray-800">{b.raw_title}</td>
                  <td className="px-5 py-3 text-gray-600">{b.channel}</td>
                  <td className="px-5 py-3">
                    <PlatformBadge type={b.platform_type} />
                  </td>
                  <td className="px-5 py-3 text-gray-500">{b.country}</td>
                  <td className="px-5 py-3 text-gray-500">{b.air_date}</td>
                  <td className="px-5 py-3 text-gray-400 text-xs">{b.source}</td>
                  <td className="px-5 py-3">
                    {b.matched ? (
                      <span className="text-green-600 text-xs font-medium">Matched</span>
                    ) : (
                      <span className="text-amber-600 text-xs font-medium">Unmatched</span>
                    )}
                  </td>
                  <td className="px-5 py-3 text-gray-400 text-xs">
                    {b.match_score != null ? `${(b.match_score * 100).toFixed(0)}%` : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function Chip({ label, onRemove }: { label: string; onRemove: () => void }) {
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-gray-100 px-2.5 py-0.5 text-xs text-gray-700">
      {label}
      <button onClick={onRemove} className="text-gray-400 hover:text-gray-600 leading-none">
        ×
      </button>
    </span>
  );
}
