import { NextResponse } from "next/server";

// Forward only the public read operation, without a visitor's account cookies.
export async function POST(request: Request) {
  const data = await request.json().catch(() => null);
  if (!data || typeof data.token !== "string" || !/^[A-Za-z0-9_-]{43}$/.test(data.token))
    return NextResponse.json({ detail: "Invalid share link." }, { status: 404 });
  try {
    const backend = (process.env.BACKEND_ORIGIN || "http://127.0.0.1:8000").replace(/\/$/, "");
    const result = await fetch(backend + "/api/shared/read", { method: "POST", cache: "no-store",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token: data.token }) });
    return new Response(result.body, { status: result.status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
  } catch {
    return NextResponse.json({ detail: "The sharing service is unavailable." }, { status: 503 });
  }
}
