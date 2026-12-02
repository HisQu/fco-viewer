#!/usr/bin/env node
// Copies DMW's regest view into src/dmw/ and its texts into src/texts/, from a DMW frontend
// at one commit. The files listed in dmw-files.txt are copied byte for byte; nothing in them is
// edited here. Everything else under src/dmw/ is a stand-in (see src/dmw/README.md).
//
//   node scripts/sync-from-dmw.mjs <DMW checkout>/frontend/src          copy
//   node scripts/sync-from-dmw.mjs <DMW checkout>/frontend/src --check  report differences only
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
const [source, flag] = process.argv.slice(2);
if (source === undefined || !existsSync(source)) {
  console.error("usage: sync-from-dmw.mjs <DMW frontend/src> [--check]");
  process.exit(2);
}
const check = flag === "--check";
const files = readFileSync(join(here, "dmw-files.txt"), "utf8").split("\n").map((line) => line.trim()).filter(Boolean);
let differing = 0;
for (const file of files) {
  const from = readFileSync(join(source, file), "utf8");
  const to = join(root, "src", "dmw", file);
  const current = existsSync(to) ? readFileSync(to, "utf8") : null;
  if (current === from) continue;
  differing += 1;
  if (check) { console.log(`differs: ${file}`); continue; }
  mkdirSync(dirname(to), { recursive: true });
  writeFileSync(to, from);
}

// The texts: every key the copied code names, from DMW's locale files (one JSON per area).
const code = files.filter((file) => /\.tsx?$/.test(file)).map((file) => readFileSync(join(source, file), "utf8")).join("\n");
const named = new Set([...code.matchAll(/["'`]([a-z][A-Za-z0-9]*(?:\.[A-Za-z0-9_]+)+)\.?(?:\$\{)?/g)].map((match) => match[1]));
for (const language of ["en", "de"]) {
  const folder = join(source, "i18n", "locales", language);
  const tree = Object.fromEntries(readdirSync(folder).filter((name) => name.endsWith(".json")).map((name) => [name.slice(0, -5), JSON.parse(readFileSync(join(folder, name), "utf8"))]));
  const picked = {};
  const put = (path, value) => {
    let node = picked;
    path.slice(0, -1).forEach((part) => { node = node[part] ??= {}; });
    node[path.at(-1)] = value;
  };
  for (const key of named) {
    const path = key.split(".");
    const parent = path.slice(0, -1).reduce((node, part) => (node && typeof node === "object" ? node[part] : undefined), tree);
    if (parent === undefined || typeof parent !== "object") continue;
    const last = path.at(-1);
    // The key itself (a text or a group of texts a template key reads), and its plural forms.
    for (const name of Object.keys(parent).filter((each) => each === last || each.startsWith(`${last}_`))) put([...path.slice(0, -1), name], parent[name]);
  }
  const out = join(root, "src", "texts", `${language}.json`);
  const text = `${JSON.stringify(picked, null, 2)}\n`;
  if (existsSync(out) && readFileSync(out, "utf8") === text) continue;
  differing += 1;
  if (check) { console.log(`differs: src/texts/${language}.json`); continue; }
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, text);
}
if (check && differing > 0) process.exit(1);
console.log(check ? "in step with DMW" : `copied; ${String(differing)} file(s) changed`);
