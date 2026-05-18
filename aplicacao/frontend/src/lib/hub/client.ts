import type { AuthSession } from "./types";
import { HUB_AUTH_PATHS, hubUrl } from "./paths";

export class HubClient {
  constructor(private readonly baseUrl: string) {}

  async login(email: string, password: string): Promise<AuthSession> {
    const body = JSON.stringify({ email: email.trim(), password });
    let lastError: Error | null = null;

    for (const path of HUB_AUTH_PATHS) {
      try {
        const response = await fetch(hubUrl(this.baseUrl, path), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body,
        });
        if (response.status === 404) continue;
        if (!response.ok) {
          const err = await response.json().catch(() => ({}));
          throw new Error(typeof err.detail === "string" ? err.detail : "Login failed");
        }
        const data = (await response.json()) as AuthSession;
        if (!data.access_token) throw new Error("Login failed");
        return data;
      } catch (error) {
        lastError = error instanceof Error ? error : new Error("Login failed");
        if (path === HUB_AUTH_PATHS[HUB_AUTH_PATHS.length - 1]) throw lastError;
      }
    }

    throw lastError || new Error("Login failed");
  }

  async uploadArtifact(_kind: string, _filePath: string): Promise<void> {
    throw new Error("Hub artifact upload is not implemented yet");
  }
}
