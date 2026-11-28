export function apiRoot() {
  if (process.env.NEXT_PUBLIC_HOSTED_DEMO === "true") return "/api";
  const host = typeof window !== "undefined" && window.location.hostname === "localhost" ? "localhost" : "127.0.0.1";
  return "http://" + host + ":8000/api";
}

export async function apiFetch(url: string, init?: RequestInit) {
  const res = await fetch(url, { ...init, credentials: "include", cache: "no-store" });
  if (res.status === 401 && !url.includes("/auth/") && typeof window !== "undefined") {
    const next = window.location.pathname + window.location.search + window.location.hash;
    window.location.replace("/login?next=" + encodeURIComponent(next));
  }
  return res;
}
