import { API, apiFetch } from "../../api-base";
import type { ArtifactKind, HubConfig, SyncJob } from "./types";

export async function fetchHubConfig(): Promise<HubConfig> {
  const response = await apiFetch(`${API}/hub/config`);
  if (!response.ok) throw new Error("Failed to load Hub config");
  return response.json();
}

export async function saveHubConfig(patch: Partial<HubConfig> & { token?: string }): Promise<void> {
  const response = await apiFetch(`${API}/hub/config`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
  if (!response.ok) throw new Error("Failed to save Hub config");
}

export async function listSyncJobs(): Promise<SyncJob[]> {
  const response = await apiFetch(`${API}/hub/sync/queue`);
  if (!response.ok) throw new Error("Failed to load sync queue");
  const data = await response.json();
  return data.jobs || [];
}

export async function enqueueSyncJob(kind: ArtifactKind, payloadPath: string): Promise<SyncJob> {
  const response = await apiFetch(`${API}/hub/sync/queue`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ kind, payload_path: payloadPath }),
  });
  if (!response.ok) throw new Error("Failed to enqueue sync job");
  const data = await response.json();
  return data.job;
}

export async function runSyncQueue(): Promise<{ processed: number; message: string }> {
  const response = await apiFetch(`${API}/hub/sync/run`, { method: "POST" });
  if (!response.ok) throw new Error("Failed to run sync queue");
  return response.json();
}
