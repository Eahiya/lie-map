// Copies case files and MapLibre's worker into public/, so the static site needs no other server.
import { cpSync, existsSync, mkdirSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const cases = join(web, "..", "..", "case-files");
for (const id of readdirSync(cases)) {
  const from = join(cases, id, "investigation.json");
  if (!existsSync(from)) continue;
  mkdirSync(join(web, "public", "case-files"), { recursive: true });
  cpSync(from, join(web, "public", "case-files", `${id}.json`));
}
for (const f of ["maplibre-gl-worker.mjs", "maplibre-gl-shared.mjs"]) {
  cpSync(join(web, "node_modules", "maplibre-gl", "dist", f), join(web, "public", "maplibre", f));
}
