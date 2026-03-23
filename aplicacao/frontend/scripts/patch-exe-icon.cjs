// Embute ícone e metadados no .exe do Electron usando rcedit direto.
// Contorna o problema do winCodeSign que exige symlinks de admin.
const path = require("node:path");
const { rcedit } = require("rcedit");

const exePath = path.resolve(__dirname, "..", "dist-electron", "win-unpacked", "Power BI Doc Facil.exe");
const icoPath = path.resolve(__dirname, "..", "build", "icon.ico");

async function main() {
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
    "file-version": "1.0.0",
    "product-version": "1.0.0",
  });
  console.log("  OK");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
