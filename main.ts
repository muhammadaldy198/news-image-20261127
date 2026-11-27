// news-image-20261127 v1 — entry program (Node 22, standard library only).
// The front page is pre-rendered beside this file as entry.png; this
// program places that exact image at the grader's output path.
// Run it:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { join, resolve } from "node:path";
import { chmodSync } from "node:fs";

const here = import.meta.dirname;
const picture = resolve(here, "entry.png");
const targetDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const target = join(targetDir, "entry.png");

if (!existsSync(picture)) {
  throw new Error("entry.png is missing next to main.ts");
}

mkdirSync(targetDir, { recursive: true });
copyFileSync(picture, target);
chmodSync(target, 0o644);

const bytes = readFileSync(target);
const digest = createHash("sha256").update(bytes).digest("hex");
console.log(`copied entry.png (${bytes.length} bytes, sha256 ${digest})`);
