import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { getAvailableCountries } from "../api/client";

const PROVIDERS = [
  { id: "nfx", name: "Netflix" },
  { id: "prv", name: "Amazon Prime Video" },
  { id: "dnp", name: "Disney+" },
  { id: "atp", name: "Apple TV+" },
  { id: "hbm", name: "Max" },
  { id: "hlu", name: "Hulu" },
  { id: "mgl", name: "MUBI" },
  { id: "par", name: "Paramount+" },
  { id: "pct", name: "Peacock" },
  { id: "wow", name: "WOW" },
  { id: "sky", name: "Sky Go" },
  { id: "plv", name: "Pluto TV" },
  { id: "cru", name: "Crunchyroll" },
];

type ScreenStatus = "idle" | "running" | "done" | "error";

interface ScreenStep {
  type: string;
  source?: string;
  message: string;
  progress: number;
}

function toggle<T>(arr: T[], item: T): T[] {
  return arr.includes(item) ? arr.filter((x) => x !== item) : [...arr, item];
}

export default function ScreeningPanel() {
  const qc = useQueryClient();

  const [selectedSources, setSelectedSources] = useState<string[]>(["tvmaze", "justwatch"]);
  const [selectedProviders, setSelectedProviders] = useState<string[]>(["nfx", "prv", "dnp"]);
  const [selectedCountries, setSelectedCountries] = useState<string[]>([]);
  const [days, setDays] = useState(1);
  const [countrySearch, setCountrySearch] = useState("");

  const [screenStatus, setScreenStatus] = useState<ScreenStatus>("idle");
  const [screenProgress, setScreenProgress] = useState(0);
  const [screenSteps, setScreenSteps] = useState<ScreenStep[]>([]);
  const [doneData, setDoneData] = useState<{ broadcasts_created: number; violations_created: number } | null>(null);
  const [screenError, setScreenError] = useState<string | null>(null);

  const esRef = useRef<EventSource | null>(null);
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => () => { esRef.current?.close(); }, []);

  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight;
    }
  }, [screenSteps]);

  const { data: countriesData, isLoading: countriesLoading } = useQuery({
    queryKey: ["available-countries"],
    queryFn: getAvailableCountries,
    staleTime: Infinity,
  });

  const hasJustWatch = selectedSources.includes("justwatch");
  const hasTVmaze = selectedSources.includes("tvmaze");
  const canRun = selectedSources.length > 0 && selectedCountries.length > 0 && screenStatus !== "running";

  const handleRun = () => {
    esRef.current?.close();
    setScreenStatus("running");
    setScreenProgress(0);
    setScreenSteps([]);
    setDoneData(null);
    setScreenError(null);

    const params = new URLSearchParams({
      sources: selectedSources.join(","),
      countries: selectedCountries.join(","),
      providers: hasJustWatch ? selectedProviders.join(",") : "",
      days: String(hasTVmaze ? days : 1),
    });

    let finished = false;
    const es = new EventSource(`http://localhost:8000/api/ingest/screen-stream?${params}`);
    esRef.current = es;

    es.onmessage = (e) => {
      const event = JSON.parse(e.data) as Record<string, unknown>;
      const progress = typeof event.progress === "number" ? Math.round(event.progress * 100) : undefined;
      if (progress != null) setScreenProgress(progress);

      if (event.type === "done") {
        finished = true;
        setScreenStatus("done");
        setScreenProgress(100);
        setDoneData({
          broadcasts_created: (event.broadcasts_created as number) ?? 0,
          violations_created: (event.violations_created as number) ?? 0,
        });
        qc.invalidateQueries({ queryKey: ["stats"] });
        qc.invalidateQueries({ queryKey: ["violations"] });
        qc.invalidateQueries({ queryKey: ["broadcasts"] });
        es.close();
        esRef.current = null;
      } else if (event.type === "error") {
        finished = true;
        setScreenStatus("error");
        setScreenError((event.message as string) ?? "Screening failed");
        es.close();
        esRef.current = null;
      } else if (event.message) {
        setScreenSteps((prev) => [
          ...prev.slice(-49),
          {
            source: event.source as string | undefined,
            type: event.type as string,
            message: event.message as string,
            progress: typeof event.progress === "number" ? event.progress : 0,
          },
        ]);
      }
    };

    es.onerror = () => {
      if (!finished) {
        setScreenStatus("error");
        setScreenError("Connection to server lost");
      }
      es.close();
      esRef.current = null;
    };
  };

  const filteredRegions = (countriesData?.regions ?? []).map((region) => ({
    ...region,
    countries: region.countries.filter(
      (c) =>
        c.name.toLowerCase().includes(countrySearch.toLowerCase()) ||
        c.code.toLowerCase().includes(countrySearch.toLowerCase())
    ),
  })).filter((r) => r.countries.length > 0);

  const toggleRegionAll = (_: unknown, visible: { code: string }[]) => {
    const visibleCodes = visible.map((c) => c.code);
    const allSelected = visibleCodes.every((code) => selectedCountries.includes(code));
    if (allSelected) {
      setSelectedCountries((prev) => prev.filter((c) => !visibleCodes.includes(c)));
    } else {
      setSelectedCountries((prev) => [...new Set([...prev, ...visibleCodes])]);
    }
  };

  return (
    <div className="rounded-lg border border-gray-200 bg-white shadow-sm">
      <div className="border-b border-gray-100 px-5 py-3">
        <h2 className="text-sm font-semibold text-gray-700">Broadcast Screening</h2>
        <p className="mt-0.5 text-xs text-gray-400">
          Select sources and countries, then run a compliance scan.
        </p>
      </div>

      <div className="px-5 py-4 space-y-5">
        {/* Sources */}
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-gray-500 mb-2">Sources</p>
          <div className="flex flex-wrap gap-3">
            {[
              { id: "tvmaze", label: "TV Schedules (TVmaze)" },
              { id: "justwatch", label: "Streaming Platforms (JustWatch)" },
            ].map(({ id, label }) => (
              <label key={id} className="flex items-center gap-2 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={selectedSources.includes(id)}
                  onChange={() => setSelectedSources((prev) => toggle(prev, id))}
                  className="h-4 w-4 rounded border-gray-300 text-brand-600 focus:ring-brand-500"
                />
                <span className="text-sm text-gray-700">{label}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Providers (JustWatch only) */}
        {hasJustWatch && (
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-gray-500 mb-2">
              Streaming Providers
            </p>
            <div className="flex flex-wrap gap-x-4 gap-y-2">
              {PROVIDERS.map(({ id, name }) => (
                <label key={id} className="flex items-center gap-1.5 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={selectedProviders.includes(id)}
                    onChange={() => setSelectedProviders((prev) => toggle(prev, id))}
                    className="h-3.5 w-3.5 rounded border-gray-300 text-brand-600 focus:ring-brand-500"
                  />
                  <span className="text-xs text-gray-600">{name}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        {/* Days (TVmaze only) */}
        {hasTVmaze && (
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-gray-500 mb-2">
              Days to fetch (TVmaze)
            </p>
            <div className="flex gap-3">
              {[1, 3, 7].map((d) => (
                <label key={d} className="flex items-center gap-1.5 cursor-pointer select-none">
                  <input
                    type="radio"
                    checked={days === d}
                    onChange={() => setDays(d)}
                    className="h-4 w-4 border-gray-300 text-brand-600 focus:ring-brand-500"
                  />
                  <span className="text-sm text-gray-700">{d} day{d > 1 ? "s" : ""}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        {/* Country selector */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <p className="text-xs font-medium uppercase tracking-wide text-gray-500">
              Countries{selectedCountries.length > 0 ? ` (${selectedCountries.length} selected)` : ""}
            </p>
            {selectedCountries.length > 0 && (
              <button
                onClick={() => setSelectedCountries([])}
                className="text-xs text-gray-400 hover:text-gray-600"
              >
                Clear all
              </button>
            )}
          </div>

          <input
            type="text"
            placeholder="Search countries…"
            value={countrySearch}
            onChange={(e) => setCountrySearch(e.target.value)}
            className="mb-3 w-full rounded-md border border-gray-300 px-3 py-1.5 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
          />

          {countriesLoading ? (
            <p className="text-sm text-gray-400">Loading countries…</p>
          ) : (
            <div className="max-h-64 overflow-y-auto space-y-4 pr-1">
              {filteredRegions.map((region) => {
                const allSelected = region.countries.every((c) =>
                  selectedCountries.includes(c.code)
                );
                return (
                  <div key={region.name}>
                    <div className="flex items-center justify-between mb-1">
                      <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">
                        {region.name}
                      </p>
                      <button
                        onClick={() => toggleRegionAll(region.countries, region.countries)}
                        className="text-xs text-brand-600 hover:text-brand-700"
                      >
                        {allSelected ? "Deselect all" : "Select all"}
                      </button>
                    </div>
                    <div className="grid grid-cols-2 gap-x-6 gap-y-1.5 sm:grid-cols-3 lg:grid-cols-4">
                      {region.countries.map((country) => {
                        const jwOnly = !country.sources.justwatch && hasJustWatch && hasTVmaze;
                        return (
                          <label
                            key={country.code}
                            className="flex items-center gap-1.5 cursor-pointer select-none"
                          >
                            <input
                              type="checkbox"
                              checked={selectedCountries.includes(country.code)}
                              onChange={() =>
                                setSelectedCountries((prev) => toggle(prev, country.code))
                              }
                              className="h-3.5 w-3.5 rounded border-gray-300 text-brand-600 focus:ring-brand-500 flex-shrink-0"
                            />
                            <span className="text-xs text-gray-700 truncate">
                              {country.flag} {country.name}
                              {jwOnly && (
                                <span className="ml-1 text-gray-400 font-normal">(TV only)</span>
                              )}
                            </span>
                          </label>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
              {filteredRegions.length === 0 && (
                <p className="text-sm text-gray-400">No countries match your search.</p>
              )}
            </div>
          )}
        </div>

        {/* Run button */}
        <div className="flex items-center gap-3 pt-1">
          <button
            onClick={handleRun}
            disabled={!canRun}
            className="rounded-md bg-brand-600 px-5 py-2 text-sm font-medium text-white shadow-sm hover:bg-brand-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {screenStatus === "running" ? (
              <span className="flex items-center gap-2">
                <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
                Screening…
              </span>
            ) : (
              "Run Screening"
            )}
          </button>
          {!canRun && screenStatus !== "running" && (
            <p className="text-xs text-gray-400">
              {selectedSources.length === 0
                ? "Select at least one source."
                : "Select at least one country."}
            </p>
          )}
        </div>

        {/* Progress section */}
        {screenStatus !== "idle" && (
          <div className="space-y-2 pt-1">
            {/* Progress bar */}
            <div className="flex items-center gap-3">
              <div className="flex-1 h-2 rounded-full bg-gray-100 overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-300 ${
                    screenStatus === "error"
                      ? "bg-red-400"
                      : screenStatus === "done"
                      ? "bg-green-500"
                      : "bg-brand-500"
                  }`}
                  style={{ width: `${screenProgress}%` }}
                />
              </div>
              <span className="w-9 text-right text-xs font-mono text-gray-500">
                {screenProgress}%
              </span>
            </div>

            {/* Step log */}
            <div
              ref={logRef}
              className="max-h-44 overflow-y-auto rounded border border-gray-100 bg-gray-50 p-2 space-y-0.5"
            >
              {screenSteps.length === 0 ? (
                <p className="py-0.5 pl-1 text-xs text-gray-400">Initializing…</p>
              ) : (
                screenSteps.map((step, i) => {
                  const isLast = i === screenSteps.length - 1 && screenStatus === "running";
                  const isDone = step.type === "phase_done";
                  return (
                    <div key={i} className="flex items-start gap-1.5 leading-tight">
                      <span
                        className={`mt-0.5 text-[10px] ${
                          isDone
                            ? "text-green-500"
                            : isLast
                            ? "text-brand-500"
                            : "text-gray-300"
                        }`}
                      >
                        {isDone ? "✓" : isLast ? "●" : "·"}
                      </span>
                      <span
                        className={`text-xs ${
                          isDone
                            ? "text-green-700"
                            : isLast
                            ? "font-medium text-gray-800"
                            : "text-gray-400"
                        }`}
                      >
                        {step.message}
                      </span>
                    </div>
                  );
                })
              )}
            </div>

            {/* Error */}
            {screenStatus === "error" && screenError && (
              <p className="text-xs text-red-600">{screenError}</p>
            )}

            {/* Done summary */}
            {screenStatus === "done" && doneData && (
              <div className="rounded border border-green-200 bg-green-50 px-3 py-2 text-sm text-green-800">
                <span className="font-semibold">{doneData.broadcasts_created}</span>{" "}
                broadcast{doneData.broadcasts_created !== 1 ? "s" : ""} recorded
                {" · "}
                <span className="font-semibold">{doneData.violations_created}</span>{" "}
                violation{doneData.violations_created !== 1 ? "s" : ""} detected
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
