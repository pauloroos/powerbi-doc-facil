// Embute ícone e metadados no .exe do Electron usando rcedit direto.
// Contorna o problema do winCodeSign que exige symlinks de admin.
const path = require("node:path");
const { rcedit } = require("rcedit");
const { version } = require("../package.json");

const icoPath = path.resolve(__dirname, "..", "build", "icon.ico");

async function patchExecutable(exePath) {
  console.log(`rcedit: ${exePath}`);
  console.log(`  icon: ${icoPath}`);
  await rcedit(exePath, {
    icon: icoPath,
    "version-string": {
      ProductName: "Power BI Doc Facil",
      FileDescription: "Power BI Doc Facil",
      CompanyName: "Power BI Doc Facil",
      LegalCopyright: "",
      OriginalFilename: "Power BI Doc Facil.exe",
    },
    "file-version": version,
    "product-version": version,
  });
  console.log("  OK");
}

module.exports = async function afterPack(context) {
  const exePath = context?.appOutDir
    ? path.join(context.appOutDir, "Power BI Doc Facil.exe")
    : path.resolve(__dirname, "..", "dist-electron", "win-unpacked", "Power BI Doc Facil.exe");
  await patchExecutable(exePath);
};

if (require.main === module) {
  module.exports().catch((err) => {
    console.error(err);
    process.exit(1);
  });
}
