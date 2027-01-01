import { NextRequest, NextResponse } from "next/server";

const allowed = (method: string, path: string[]) => {
  const key = path.join("/");
  if (method === "POST" && ["auth/login", "auth/logout", "accounts/activate"].includes(key)) return true;
  if (method === "GET" && key === "portal/me") return true;
  if (method === "GET" && key === "portal/team") return true;
  if (method === "GET" && path.length === 3 && path[0] === "portal" && path[2] === "branding") return true;
  return false;
};

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  if (!allowed(request.method, path)) return NextResponse.json({ detail: "Route not available" }, { status: 404 });
  const base = process.env.TTLE_API_URL;
  if (!base) return NextResponse.json({ detail: "TTLE_API_URL is not configured on the portal server" }, { status: 503 });
  const token = request.cookies.get("ttle_session")?.value;
  const headers = new Headers({ "Accept": "application/json" });
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let body: string | undefined;
  if (request.method !== "GET") {
    headers.set("Content-Type", "application/json");
    body = await request.text();
  }
  try {
    const upstream = await fetch(`${base.replace(/\/$/, "")}/api/v1/${path.map(encodeURIComponent).join("/")}`, {
      method: request.method, headers, body, cache: "no-store"
    });
    const raw = await upstream.text();
    let data: Record<string, unknown> = {};
    try { data = raw ? JSON.parse(raw) as Record<string, unknown> : {}; } catch { return NextResponse.json({ detail: "Invalid response from TTLE API" }, { status: 502 }); }

    if (path.join("/") === "auth/login" && upstream.ok && typeof data.access_token === "string") {
      const responseData = { ...data };
      delete responseData.access_token;
      const response = NextResponse.json(responseData, { status: upstream.status });
      response.cookies.set("ttle_session", data.access_token, {
        httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax",
        path: "/", maxAge: Number(data.expires_in) || 900
      });
      return response;
    }
    const response = NextResponse.json(data, { status: upstream.status });
    if (path.join("/") === "auth/logout" || (path.join("/") === "auth/login" && !upstream.ok)) {
      response.cookies.set("ttle_session", "", { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/", maxAge: 0 });
    }
    return response;
  } catch {
    return NextResponse.json({ detail: "Unable to reach the TTLE API" }, { status: 502 });
  }
}

export const GET = proxy;
export const POST = proxy;
