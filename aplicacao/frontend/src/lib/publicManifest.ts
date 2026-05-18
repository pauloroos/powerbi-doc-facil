import {
  getReleaseUpdateInfo,
  getUpdateFromPublicManifest,
  type PublicManifest,
  type ReleaseUpdateInfo,
} from "./version";
import { API, apiFetch } from "../api-base";

export type ContributorTier = "maintainer" | "supporter" | "coffee";

export type Contributor = {
  name: string;
  tier: ContributorTier;
  since?: string;
};

export const DEFAULT_PUBLIC_MANIFEST_URL =
  import.meta.env.VITE_PUBLIC_MANIFEST_URL ||
  "https://raw.githubusercontent.com/pauloroos/powerbi-doc-facil-releases/main/manifest.json";

export const PUBLIC_MANIFEST_CHECK_INTERVAL_MS = 12 * 60 * 60 * 1000;
const LAST_CHECK_KEY = "pbiDocFacil.publicManifest.lastCheck";
const DATA_KEY = "pbiDocFacil.publicManifest.data";

const RELEASE_API_URL =
  "https://api.github.com/repos/pauloroos/powerbi-doc-facil-releases/releases/latest";

function readCachedManifest(): PublicManifest | null {
  try {
    const raw = localStorage.getItem(DATA_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as PublicManifest;
    return parsed?.schema_version === 1 ? parsed : null;
  } catch {
    return null;
  }
}

function writeCachedManifest(manifest: PublicManifest): void {
  localStorage.setItem(DATA_KEY, JSON.stringify(manifest));
}

function shouldRefreshManifest(): boolean {
  const lastCheck = Number(localStorage.getItem(LAST_CHECK_KEY) || 0);
  return Date.now() - lastCheck >= PUBLIC_MANIFEST_CHECK_INTERVAL_MS;
}

async function fetchManifestFromUrl(url: string): Promise<PublicManifest | null> {
  const response = await fetch(url, { headers: { Accept: "application/json" } });
  if (!response.ok) return null;
  const data = (await response.json()) as PublicManifest;
  return data?.schema_version === 1 ? data : null;
}

async function fetchManifestRaw(): Promise<PublicManifest | null> {
  try {
    return await fetchManifestFromUrl(DEFAULT_PUBLIC_MANIFEST_URL);
  } catch {
    return null;
  }
}

async function fetchManifestViaLocalProxy(): Promise<PublicManifest | null> {
  try {
    const response = await apiFetch(`${API}/public_manifest`);
    if (!response.ok) return null;
    const data = (await response.json()) as PublicManifest;
    return data?.schema_version === 1 ? data : null;
  } catch {
    return null;
  }
}

async function fetchManifest(): Promise<PublicManifest | null> {
  const direct = await fetchManifestRaw();
  if (direct) return direct;
  return fetchManifestViaLocalProxy();
}

async function fetchGithubReleaseUpdate(currentVersion: string): Promise<ReleaseUpdateInfo | null> {
  try {
    const response = await fetch(RELEASE_API_URL, {
      headers: { Accept: "application/vnd.github+json" },
    });
    if (!response.ok) return null;
    const release = await response.json();
    return getReleaseUpdateInfo(release, currentVersion);
  } catch {
    return null;
  }
}

export function getCachedContributors(): Contributor[] {
  const manifest = readCachedManifest();
  if (!manifest?.contributors?.length) return [];
  return manifest.contributors.filter(
    (item): item is Contributor =>
      Boolean(item?.name) && ["maintainer", "supporter", "coffee"].includes(item.tier)
  );
}

export function getCachedUpdate(currentVersion: string): ReleaseUpdateInfo | null {
  const manifest = readCachedManifest();
  if (!manifest) return null;
  return getUpdateFromPublicManifest(manifest, currentVersion);
}

export type PublicManifestSyncResult = {
  manifest: PublicManifest | null;
  update: ReleaseUpdateInfo | null;
  refreshed: boolean;
};

export async function syncPublicManifest(currentVersion: string): Promise<PublicManifestSyncResult> {
  const cached = readCachedManifest();
  const cachedUpdate = getCachedUpdate(currentVersion);

  if (!shouldRefreshManifest()) {
    return { manifest: cached, update: cachedUpdate, refreshed: false };
  }

  localStorage.setItem(LAST_CHECK_KEY, String(Date.now()));

  let manifest = await fetchManifest();
  if (manifest) {
    writeCachedManifest(manifest);
  }

  let update = manifest ? getUpdateFromPublicManifest(manifest, currentVersion) : null;
  if (!update) {
    update = await fetchGithubReleaseUpdate(currentVersion);
  }

  return {
    manifest: manifest || cached,
    update,
    refreshed: true,
  };
}
