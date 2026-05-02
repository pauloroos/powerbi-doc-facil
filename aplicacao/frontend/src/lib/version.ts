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
