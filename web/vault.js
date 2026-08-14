// Port of scripts/vault.py + build.py's parse_note() (M-Web WEB-002).
// Consumes {path, content} pairs (as returned by github-client.js's fetchAllNotes)
// and produces note objects with the exact same shape as Python's build.collect().
"use strict";

// Mirrors vault.py's FM_RE. JS's `s` (dotAll) flag replaces Python's re.DOTALL.
const FM_RE = /^---\s*\n(.*?)\n---\s*\n(.*)$/s;
// Mirrors vault.py's WIKILINK_RE. `g` flag needed for repeated matching (Python's findall).
const WIKILINK_RE = /\[\[([^\]|]+)(?:\|[^\]]+)?\]\]/g;
// Mirrors vault.py's DEFINITION_RE.
const DEFINITION_RE = /## 정의\s*\n(.*?)(?:\n##|$)/s;

// Mirrors vault.iter_note_paths(): excludes any path with a `_`-prefixed segment
// (derived files like _index.md, staging dirs like notes/_inbox/) -- not just a
// `_`-prefixed filename, since notes/_inbox/foo.md's filename doesn't start with `_`
// (the same real bug this project hit once in the Python version, 2026-08-11).
function filterNotePaths(files) {
  return files.filter((f) => {
    const parts = f.path.split("/").slice(1); // drop leading "notes"
    return !parts.some((part) => part.startsWith("_"));
  });
}

// Mirrors vault.split_frontmatter(): returns [fmYaml, body] or null.
function splitFrontmatter(raw) {
  const m = FM_RE.exec(raw);
  if (!m) return null;
  return [m[1], m[2]];
}

// Mirrors vault.extract_definition().
function extractDefinition(body) {
  const m = DEFINITION_RE.exec(body);
  return m ? m[1].trim() : "";
}

function parseIsoDate(s) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  if (!m) return null;
  const y = +m[1], mo = +m[2], d = +m[3];
  const date = new Date(Date.UTC(y, mo - 1, d));
  // Date.UTC silently normalizes out-of-range values (e.g. month 13) instead of
  // rejecting them like Python's date.fromisoformat raises ValueError -- reject here too.
  if (date.getUTCFullYear() !== y || date.getUTCMonth() !== mo - 1 || date.getUTCDate() !== d) return null;
  return date;
}

function todayUtc() {
  const now = new Date();
  return new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()));
}

// Mirrors vault.days_until_review(). `today` (a Date, UTC midnight) defaults to now.
function daysUntilReview(review, today) {
  const r = review || {};
  if (!r.last) return null;
  const lastDate = parseIsoDate(String(r.last));
  if (!lastDate) return null;
  const t = today || todayUtc();
  const interval = Number(r.interval || 0);
  const due = new Date(lastDate.getTime() + interval * 86400000);
  return Math.round((due.getTime() - t.getTime()) / 86400000);
}

// Mirrors build.parse_note(): {path, content} -> note object, or null (skip, matching
// the same "frontmatter 없음"/"term 없음" skip conditions Python prints and skips on).
function parseNote(file, warn) {
  const split = splitFrontmatter(file.content);
  if (!split) {
    if (warn) warn(`frontmatter 없음: ${file.path}`);
    return null;
  }
  const [fmYaml, rawBody] = split;
  let meta;
  try {
    meta = jsyaml.load(fmYaml) || {};
  } catch (err) {
    if (warn) warn(`YAML 파싱 실패: ${file.path}: ${err.message}`);
    return null;
  }
  const body = rawBody.trim();
  if (!("term" in meta)) {
    if (warn) warn(`term 없음: ${file.path}`);
    return null;
  }
  const parts = file.path.split("/").slice(1); // drop leading "notes"
  const fmLinks = (meta.links || []).map(String);
  const wikiLinks = [...body.matchAll(WIKILINK_RE)].map((m) => m[1]);
  return {
    term: String(meta.term),
    aliases: (meta.aliases || []).map(String),
    tags: meta.tags || [],
    links: fmLinks.concat(wikiLinks),
    created: String(meta.created ?? ""),
    review: meta.review || {},
    year: parts[0] || "?",
    week: parts[1] || "?",
    body,
    path: file.path,
  };
}

// Mirrors build.collect(): raw {path, content} files -> parsed note objects.
function collect(files, warn) {
  const notes = [];
  for (const file of filterNotePaths(files)) {
    const note = parseNote(file, warn);
    if (note) notes.push(note);
  }
  return notes;
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    filterNotePaths,
    splitFrontmatter,
    extractDefinition,
    daysUntilReview,
    parseIsoDate,
    parseNote,
    collect,
  };
}
