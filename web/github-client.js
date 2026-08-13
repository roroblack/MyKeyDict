// GitHub REST API client for MyKeyDict Web (M-Web, WEB-001).
// Runs entirely in the browser -- no backend. A PAT (if provided) is only ever
// attached to requests made directly from this client to api.github.com; this
// file never sends it anywhere else.
"use strict";

const GITHUB_API = "https://api.github.com";

class GitHubApiError extends Error {
  constructor(message, status, rateLimited) {
    super(message);
    this.name = "GitHubApiError";
    this.status = status;
    this.rateLimited = rateLimited;
  }
}

async function ghFetch(path, token) {
  const headers = {
    Accept: "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  let res;
  try {
    res = await fetch(GITHUB_API + path, { headers });
  } catch (networkErr) {
    // Observed in practice (2026-08-13, real unauthenticated burst against github.com):
    // once the rate limit is hit under concurrent load, some in-flight requests fail as an
    // opaque browser-level "Failed to fetch" (connection reset) instead of a parseable 403 --
    // fetch() throws before a Response object even exists, so this can't be handled below.
    throw new GitHubApiError(
      `Network error fetching ${path}: ${networkErr.message} (if this happens repeatedly without a PAT, it is very likely the same 60/hour unauthenticated rate limit, just surfaced as a connection failure instead of a 403 -- add a PAT)`,
      0,
      false
    );
  }
  if (!res.ok) {
    const remaining = res.headers.get("x-ratelimit-remaining");
    const rateLimited = res.status === 403 && remaining === "0";
    let body = "";
    try {
      body = (await res.text()).slice(0, 300);
    } catch (_) {
      /* ignore */
    }
    const hint = rateLimited
      ? " (GitHub API rate limit exceeded -- unauthenticated requests are capped at 60/hour, authenticated at 5000/hour; add a PAT)"
      : "";
    throw new GitHubApiError(
      `GitHub API ${res.status} ${res.statusText} for ${path}${hint}${body ? `: ${body}` : ""}`,
      res.status,
      rateLimited
    );
  }
  return res.json();
}

async function fetchDefaultBranch(owner, repo, token) {
  const info = await ghFetch(`/repos/${owner}/${repo}`, token);
  return info.default_branch;
}

// Returns [{path, sha, size}] for every notes/**/*.md blob in the repo.
async function fetchNotesTree(owner, repo, token, branch) {
  const resolvedBranch = branch || (await fetchDefaultBranch(owner, repo, token));
  const tree = await ghFetch(
    `/repos/${owner}/${repo}/git/trees/${encodeURIComponent(resolvedBranch)}?recursive=1`,
    token
  );
  if (tree.truncated) {
    console.warn(
      "GitHub tree response was truncated (repo too large for one recursive request) -- some notes may be missing."
    );
  }
  return tree.tree
    .filter((item) => item.type === "blob" && item.path.startsWith("notes/") && item.path.endsWith(".md"))
    .map((item) => ({ path: item.path, sha: item.sha, size: item.size }));
}

function base64ToUtf8(b64) {
  const binary = atob(b64.replace(/\n/g, ""));
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return new TextDecoder("utf-8").decode(bytes);
}

async function fetchFileContent(owner, repo, path, token) {
  const data = await ghFetch(`/repos/${owner}/${repo}/contents/${path.split("/").map(encodeURIComponent).join("/")}`, token);
  if (!data.content) {
    // Contents API omits `content` for files over ~1MB; not expected for markdown notes.
    throw new Error(`No content returned for ${path} (file may exceed the Contents API size limit)`);
  }
  return base64ToUtf8(data.content);
}

// Fetches every notes/**/*.md file's content, bounded concurrency, with progress reporting.
async function fetchAllNotes(owner, repo, token, branch, onProgress) {
  const files = await fetchNotesTree(owner, repo, token, branch);
  const results = new Array(files.length);
  const errors = [];
  const concurrency = Math.min(6, files.length) || 1;
  let nextIndex = 0;
  let done = 0;

  async function worker() {
    for (;;) {
      const i = nextIndex++;
      if (i >= files.length) return;
      const file = files[i];
      try {
        const content = await fetchFileContent(owner, repo, file.path, token);
        results[i] = { path: file.path, content };
      } catch (err) {
        errors.push({ path: file.path, error: err });
      }
      done++;
      if (onProgress) onProgress(done, files.length);
    }
  }

  await Promise.all(Array.from({ length: concurrency }, worker));
  return { notes: results.filter(Boolean), errors };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { fetchDefaultBranch, fetchNotesTree, fetchFileContent, fetchAllNotes, base64ToUtf8, GitHubApiError };
}
