import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000/api",
  headers: { "Content-Type": "application/json" },
});

// --- Types ---

export interface Program {
  id: number;
  title: string;
  type: string;
  allowed_channels: string[];
  allowed_svod: boolean;
  allowed_avod: boolean;
  allowed_fvod: boolean;
  allowed_countries: string[];
  max_diffusions: number | null;
  contract_start: string | null;
  contract_end: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProgramPayload {
  title: string;
  type: string;
  allowed_channels: string[];
  allowed_svod: boolean;
  allowed_avod: boolean;
  allowed_fvod: boolean;
  allowed_countries: string[];
  max_diffusions: number | null;
  contract_start: string | null;
  contract_end: string | null;
  notes: string | null;
}

export interface Broadcast {
  id: number;
  program_id: number | null;
  raw_title: string;
  channel: string;
  platform_type: string;
  country: string;
  air_date: string;
  air_time: string | null;
  source: string;
  matched: boolean;
  match_score: number | null;
  ingested_at: string;
}

export interface Violation {
  id: number;
  program_id: number;
  broadcast_id: number;
  violation_type: string;
  description: string;
  detected_at: string;
  status: string;
  notes: string | null;
}

export interface Stats {
  total_programs: number;
  broadcasts_7d: number;
  open_violations: number;
  programs_at_risk: number;
  violations_by_type: Record<string, number>;
}

// --- Programs ---

export const getPrograms = () => api.get<Program[]>("/programs").then((r) => r.data);
export const getProgram = (id: number) => api.get<Program>(`/programs/${id}`).then((r) => r.data);
export const createProgram = (data: ProgramPayload) => api.post<Program>("/programs", data).then((r) => r.data);
export const updateProgram = (id: number, data: ProgramPayload) =>
  api.put<Program>(`/programs/${id}`, data).then((r) => r.data);
export const deleteProgram = (id: number) => api.delete(`/programs/${id}`);

// --- Broadcasts ---

export interface BroadcastFilters {
  program_id?: number;
  matched?: boolean;
  date_from?: string;
  date_to?: string;
  source?: string;
  country?: string;
  platform_type?: string;
  channel?: string;
  title?: string;
}

export const getBroadcasts = (filters?: BroadcastFilters) =>
  api.get<Broadcast[]>("/broadcasts", { params: filters }).then((r) => r.data);

// --- Violations ---

export interface ViolationFilters {
  program_id?: number;
  status?: string;
  violation_type?: string;
}

export const getViolations = (filters?: ViolationFilters) =>
  api.get<Violation[]>("/violations", { params: filters }).then((r) => r.data);

export const patchViolation = (id: number, status: string, notes?: string) =>
  api.patch<Violation>(`/violations/${id}`, { status, notes }).then((r) => r.data);

// --- Ingestion ---

export const runIngestion = (days = 7) => api.post(`/ingest/run?days=${days}`).then((r) => r.data);
export const runPlatformIngestion = () => api.post("/ingest/platforms").then((r) => r.data);
export const getIngestStatus = () => api.get("/ingest/status").then((r) => r.data);

// --- Stats ---

export const getStats = () => api.get<Stats>("/stats").then((r) => r.data);

// --- Screening ---

export interface ScreenParams {
  sources: string[];
  countries: string[];
  days?: number;
  providers?: string[];
}

export interface ScreenSourceResult {
  entries_fetched: number;
  broadcasts_created: number;
  broadcasts_skipped: number;
  violations_created: number;
  ran_at: string;
}

export interface ScreenResult {
  sources_run: string[];
  countries: string[];
  tvmaze: (ScreenSourceResult & { countries_fetched: number }) | null;
  justwatch: (ScreenSourceResult & { providers_checked: string[]; countries_checked: string[] }) | null;
}

export interface CountryEntry {
  code: string;
  name: string;
  flag: string;
  sources: { tvmaze: boolean; justwatch: boolean };
}

export interface AvailableCountriesResponse {
  regions: { name: string; countries: CountryEntry[] }[];
}

export const screenBroadcasts = (params: ScreenParams) =>
  api.post<ScreenResult>("/ingest/screen", params).then((r) => r.data);

export const getAvailableCountries = () =>
  api.get<AvailableCountriesResponse>("/ingest/available-countries").then((r) => r.data);
