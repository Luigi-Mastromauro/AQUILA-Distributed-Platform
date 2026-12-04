import { useCallback, useEffect, useRef, useState } from "react";

// The API runs on the head node next to the GUI. Override with
// REACT_APP_API_URL=http://host:port at build time if it lives elsewhere.
export const API_URL =
  process.env.REACT_APP_API_URL ||
  `${window.location.protocol}//${window.location.hostname}:8432`;

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, options);
  } catch (err) {
    throw new Error(`Cannot reach the Aquila API at ${API_URL}`);
  }
  const isJson = (response.headers.get("content-type") || "").includes("application/json");
  const body = isJson ? await response.json() : await response.text();
  if (!response.ok) {
    const detail = isJson && body && body.detail ? body.detail : body;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return body;
}

export const api = {
  get: (path) => request(path),
  postForm: (path, form) => request(path, { method: "POST", body: form }),
  putForm: (path, form) => request(path, { method: "PUT", body: form }),
  post: (path) => request(path, { method: "POST" }),
  putJson: (path, data) =>
    request(path, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }),
  del: (path) => request(path, { method: "DELETE" }),
  url: (path) => `${API_URL}${path}`,
};

/**
 * Fetch `path` now and every `interval` ms. Returns { data, error, loading, refresh }.
 * Polling pauses while the browser tab is hidden.
 */
export function usePoll(path, interval = 2000) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const alive = useRef(true);

  const refresh = useCallback(async () => {
    if (!path) return;
    try {
      const result = await api.get(path);
      if (alive.current) {
        setData(result);
        setError(null);
      }
    } catch (err) {
      if (alive.current) setError(err.message);
    } finally {
      if (alive.current) setLoading(false);
    }
  }, [path]);

  useEffect(() => {
    alive.current = true;
    refresh();
    const id = setInterval(() => {
      if (!document.hidden) refresh();
    }, interval);
    return () => {
      alive.current = false;
      clearInterval(id);
    };
  }, [refresh, interval]);

  return { data, error, loading, refresh };
}

// ---- formatting helpers ---------------------------------------------------

export function formatDate(ts) {
  if (!ts) return "—";
  return new Date(ts * 1000).toLocaleString();
}

export function formatTime(ts) {
  if (!ts) return "—";
  return new Date(ts * 1000).toLocaleTimeString();
}

export function timeAgo(ts) {
  if (!ts) return "never";
  const s = Math.max(0, Math.round(Date.now() / 1000 - ts));
  if (s < 60) return `${s}s ago`;
  if (s < 3600) return `${Math.round(s / 60)}m ago`;
  if (s < 86400) return `${Math.round(s / 3600)}h ago`;
  return `${Math.round(s / 86400)}d ago`;
}

export function formatMs(ms) {
  if (ms === null || ms === undefined) return "—";
  if (ms < 1000) return `${Math.round(ms)} ms`;
  return `${(ms / 1000).toFixed(2)} s`;
}

/** "1-10, 15" -> [1..10, 15]; throws Error on invalid input. */
export function parseFpgaSpec(spec, max = 40) {
  const ids = new Set();
  String(spec)
    .split(/[,;]/)
    .map((s) => s.trim())
    .filter(Boolean)
    .forEach((item) => {
      const m = item.match(/^(\d+)\s*-\s*(\d+)$/);
      if (m) {
        let [lo, hi] = [parseInt(m[1], 10), parseInt(m[2], 10)];
        if (lo > hi) [lo, hi] = [hi, lo];
        for (let i = lo; i <= hi; i++) ids.add(i);
      } else if (/^\d+$/.test(item)) {
        ids.add(parseInt(item, 10));
      } else {
        throw new Error(`Invalid selection "${item}"`);
      }
    });
  const bad = [...ids].filter((i) => i < 1 || i > max);
  if (bad.length) throw new Error(`FPGA ids must be between 1 and ${max}`);
  return [...ids].sort((a, b) => a - b);
}

/** [1,2,3,5] -> "1-3, 5" */
export function formatFpgaSpec(ids) {
  const sorted = [...ids].sort((a, b) => a - b);
  const parts = [];
  let start = null;
  let prev = null;
  sorted.forEach((i) => {
    if (start === null) {
      start = prev = i;
    } else if (i === prev + 1) {
      prev = i;
    } else {
      parts.push(start === prev ? `${start}` : `${start}-${prev}`);
      start = prev = i;
    }
  });
  if (start !== null) parts.push(start === prev ? `${start}` : `${start}-${prev}`);
  return parts.join(", ");
}
