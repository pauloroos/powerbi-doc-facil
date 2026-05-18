export type ArtifactKind = "docx" | "extraction_bundle" | "metadata";

export type SyncJobStatus = "pending" | "running" | "done" | "failed";

export type HubConfig = {
  web_api_url: string;
  has_token: boolean;
  device_id?: string;
  last_sync_at?: string | null;
};

export type AuthSession = {
  access_token: string;
  token_type?: string;
};

export type SyncJob = {
  id: string;
  kind: ArtifactKind;
  payload_path: string;
  status: SyncJobStatus;
  created_at: string;
  error?: string | null;
};
