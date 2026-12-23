import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, linkSync, lstatSync, rmSync } from "node:fs";
import { fileURLToPath } from "node:url";

const packageFile = (name) => new URL(name, import.meta.url);
const models = packageFile("models.bin");

// In the source checkout, rebuild before npm packs the current directory.
if (existsSync(packageFile("../workspace.blood"))) {
  execFileSync(fileURLToPath(packageFile("../dev/npm.sh")), [], { stdio: "inherit" });
  const built = packageFile("../out/blood-wasm/");
  for (const name of ["lingua.wasm", "LICENSE"]) {
    copyFileSync(new URL(name, built), packageFile(name));
  }
  rmSync(models, { force: true });
  linkSync(new URL("models.bin", built), models);
}

// The assembled package can also be packed on a machine without the compiler.
for (const name of ["lingua.wasm", "models.bin"]) {
  if (!lstatSync(packageFile(name), { throwIfNoEntry: false })?.isFile()) {
    throw new Error(`Missing ${name}. Build the package from the source checkout.`);
  }
}
