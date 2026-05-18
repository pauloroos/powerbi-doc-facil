import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import test from "node:test";
import ts from "typescript";

const sourcePath = new URL("../src/lib/version.ts", import.meta.url);
const source = await readFile(sourcePath, "utf-8");
const compiled = ts.transpileModule(source, {
  compilerOptions: {
    module: ts.ModuleKind.ES2022,
    target: ts.ScriptTarget.ES2020,
  },
});

const outputPath = join(tmpdir(), `pbi-doc-version-utils-${Date.now()}.mjs`);
await import("node:fs/promises").then(({ writeFile }) => writeFile(outputPath, compiled.outputText, "utf-8"));
const versionUtils = await import(pathToFileURL(outputPath).href);

test("compara versoes semanticas estaveis", () => {
  assert.equal(versionUtils.compareSemanticVersions("1.0.1", "1.0.0"), 1);
  assert.equal(versionUtils.compareSemanticVersions("1.1.0", "1.0.9"), 1);
  assert.equal(versionUtils.compareSemanticVersions("2.0.0", "1.9.9"), 1);
});

test("aceita tags com prefixo v como a mesma versao", () => {
  assert.equal(versionUtils.compareSemanticVersions("v1.2.3", "1.2.3"), 0);
});

test("identifica quando existe uma versao mais nova", () => {
  assert.equal(versionUtils.isVersionNewer("v1.2.3", "1.2.2"), true);
  assert.equal(versionUtils.isVersionNewer("v1.2.3", "1.2.3"), false);
  assert.equal(versionUtils.isVersionNewer("1.2.2", "1.2.3"), false);
});

test("monta informacoes de atualizacao a partir da release do GitHub", () => {
  const updateInfo = versionUtils.getReleaseUpdateInfo(
    {
      tag_name: "v1.2.3",
      html_url: "https://github.com/pauloroos/powerbi-doc-facil-releases/releases/tag/v1.2.3",
      assets: [
        {
          name: "Power-BI-Doc-Facil-Setup-1.2.3.exe",
          browser_download_url: "https://github.com/download/setup.exe",
        },
      ],
    },
    "1.2.2"
  );

  assert.deepEqual(updateInfo, {
    version: "1.2.3",
    downloadUrl: "https://github.com/download/setup.exe",
    releasePageUrl: "https://github.com/pauloroos/powerbi-doc-facil-releases/releases/tag/v1.2.3",
  });
});

test("monta atualizacao a partir do manifest publico", () => {
  const updateInfo = versionUtils.getUpdateFromPublicManifest(
    {
      schema_version: 1,
      app: {
        latest_version: "2.0.0",
        download_url: "https://github.com/download/setup-2.exe",
        release_page_url: "https://github.com/releases/tag/v2.0.0",
      },
      contributors: [{ name: "Ana", tier: "maintainer" }],
    },
    "1.9.9"
  );

  assert.deepEqual(updateInfo, {
    version: "2.0.0",
    downloadUrl: "https://github.com/download/setup-2.exe",
    releasePageUrl: "https://github.com/releases/tag/v2.0.0",
  });
});

test("ignora manifest sem versao nova", () => {
  assert.equal(
    versionUtils.getUpdateFromPublicManifest(
      {
        schema_version: 1,
        app: {
          latest_version: "1.0.0",
          download_url: "https://github.com/download/setup.exe",
        },
      },
      "1.0.0"
    ),
    null
  );
});

test("ignora release sem versao nova ou sem asset do instalador", () => {
  assert.equal(
    versionUtils.getReleaseUpdateInfo(
      {
        tag_name: "v1.2.3",
        html_url: "https://github.com/pauloroos/powerbi-doc-facil-releases/releases/tag/v1.2.3",
        assets: [],
      },
      "1.2.2"
    ),
    null
  );
  assert.equal(
    versionUtils.getReleaseUpdateInfo(
      {
        tag_name: "v1.2.3",
        html_url: "https://github.com/pauloroos/powerbi-doc-facil-releases/releases/tag/v1.2.3",
        assets: [
          {
            name: "Power-BI-Doc-Facil-Setup-1.2.3.exe",
            browser_download_url: "https://github.com/download/setup.exe",
          },
        ],
      },
      "1.2.3"
    ),
    null
  );
});
