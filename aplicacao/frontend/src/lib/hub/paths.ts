export const HUB_AUTH_PATHS = ["/api/v1/auth/login", "/api/auth/login"] as const;

export function hubUrl(base: string, path: string): string {
  return `${base.replace(/\/$/, "")}${path}`;
}
