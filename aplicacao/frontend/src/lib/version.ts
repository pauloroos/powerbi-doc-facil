type SemanticVersion = readonly [number, number, number];

type GithubReleaseAsset = {
  name?: string;
  browser_download_url?: string;
};

type GithubRelease = {
  tag_name?: string;
  html_url?: string;
  assets?: GithubReleaseAsset[];
};

export type ReleaseUpdateInfo = {
  version: string;
  downloadUrl: string;
  releasePageUrl: string;
};

export type PublicManifestApp = {
  latest_version?: string;
  download_url?: string;
  release_page_url?: string;
  release_notes?: string;
};

export type PublicManifestContributor = {
  name: string;
  tier: "maintainer" | "supporter" | "coffee";
  since?: string;
};

export type PublicManifest = {
  schema_version: number;
  updated_at?: string;
  app?: PublicManifestApp;
  contributors?: PublicManifestContributor[];
};

export function normalizeSemanticVersion(value: string): string | null {
  const match = value.trim().match(/^v?(\d+)\.(\d+)\.(\d+)(?:[-+].*)?$/i);
  if (!match) return null;
  return `${Number(match[1])}.${Number(match[2])}.${Number(match[3])}`;
}

function parseSemanticVersion(value: string): SemanticVersion | null {
  const normalized = normalizeSemanticVersion(value);
  if (!normalized) return null;
  const [major, minor, patch] = normalized.split(".").map(Number);
  return [major, minor, patch];
}

export function compareSemanticVersions(left: string, right: string): -1 | 0 | 1 {
  const leftVersion = parseSemanticVersion(left);
  const rightVersion = parseSemanticVersion(right);
  if (!leftVersion || !rightVersion) return 0;

  for (let i = 0; i < 3; i += 1) {
    if (leftVersion[i] > rightVersion[i]) return 1;
    if (leftVersion[i] < rightVersion[i]) return -1;
  }
  return 0;
}

export function isVersionNewer(candidate: string, current: string): boolean {
  return compareSemanticVersions(candidate, current) > 0;
}

export function getReleaseUpdateInfo(release: GithubRelease, currentVersion: string): ReleaseUpdateInfo | null {
  const version = normalizeSemanticVersion(release.tag_name || "");
  if (!version || !isVersionNewer(version, currentVersion)) return null;

  const installerName = `Power-BI-Doc-Facil-Setup-${version}.exe`;
  const installerAsset = (release.assets || []).find(
    (asset) => asset.name === installerName && Boolean(asset.browser_download_url)
  );
  if (!installerAsset?.browser_download_url) return null;

  return {
    version,
    downloadUrl: installerAsset.browser_download_url,
    releasePageUrl: release.html_url || installerAsset.browser_download_url,
  };
}

export function getUpdateFromPublicManifest(
  manifest: PublicManifest,
  currentVersion: string
): ReleaseUpdateInfo | null {
  const app = manifest.app;
  if (!app) return null;

  const version = normalizeSemanticVersion(app.latest_version || "");
  const downloadUrl = (app.download_url || "").trim();
  if (!version || !downloadUrl || !isVersionNewer(version, currentVersion)) return null;

  return {
    version,
    downloadUrl,
    releasePageUrl: (app.release_page_url || downloadUrl).trim(),
  };
}
