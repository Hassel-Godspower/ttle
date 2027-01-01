import { NextRequest, NextResponse } from "next/server";

const isEmployeePath = (method: string, path: string[]) => {
  const key = path.join("/");
  if (method === "POST" && ["auth/login", "auth/logout", "accounts/activate"].includes(key)) return true;
  if (method === "GET" && ["portal/me", "portal/team"].includes(key)) return true;
  if (method === "GET" && path.length === 3 && path[0] === "portal" && path[2] === "branding") return true;
  return false;
};
const isManagementPath = (method: string, path: string[]) => {
  if (method === "POST" && path.join("/") === "management/session") return true;
  if (method === "GET" && ["tenants"].includes(path.join("/"))) return true;
  if (method === "POST" && path.join("/") === "tenants") return true;
  if (path[0] !== "tenants" || !path[1]) return false;
  if (method === "GET" && path.length === 2) return true;
  if (method === "GET" && path.length === 3 && ["settings", "org-units", "employees", "roles", "accounts"].includes(path[2])) return true;
  if (method === "PUT" && path.length === 3 && path[2] === "settings") return true;
  if (method === "POST" && path.length === 3 && ["org-units", "employees", "roles", "qr-identities"].includes(path[2])) return true;
  if (method === "POST" && path.length === 4 && path[2] === "employees" && path[3] === "invite") return true;
  if (method === "POST" && path.length === 5 && path[2] === "employees" && path[4] === "invite") return true;
  if (method === "POST" && path.length === 6 && path[2] === "employees" && path[4] === "invite") return true;
  if (method === "POST" && path.length === 5 && path[2] === "employees" && path[4] === "deactivate") return true;
  if (method === "POST" && path.length === 5 && path[2] === "accounts" && path[4] === "roles") return true;
  if (method === "POST" && path.length === 5 && path[2] === "qr-identities" && path[4] === "revoke") return true;
  return false;
};

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  if (request.method === "POST" && path.join("/") === "management/session/logout") {
    const response = NextResponse.json({ status: "signed_out" });
    response.cookies.set("ttle_management", "", { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "strict", path: "/", maxAge: 0 });
    return response;
  }
  const employeeAllowed = isEmployeePath(request.method, path);
  const managementAllowed = isManagementPath(request.method, path);
  if (!employeeAllowed && !managementAllowed) return NextResponse.json({ detail: "Route not available" }, { status: 404 });
  const base = process.env.TTLE_API_URL;
  if (!base) return NextResponse.json({ detail: "TTLE_API_URL is not configured on the portal server" }, { status: 503 });

  const keyLogin = path.join("/") === "management/session" && request.method === "POST";
  const suppliedKey = keyLogin ? (await request.clone().json().catch(() => ({}))).management_key : undefined;
  const managementKey = keyLogin ? suppliedKey : request.cookies.get("ttle_management")?.value;
  if (managementAllowed && (!managementKey || typeof managementKey !== "string")) {
    return NextResponse.json({ detail: "Management session required" }, { status: 401 });
  }
  const token = request.cookies.get("ttle_session")?.value;
  const headers = new Headers({ "Accept": "application/json" });
  if (employeeAllowed && token) headers.set("Authorization", `Bearer ${token}`);
  if (managementAllowed) headers.set("X-TTLE-Management-Key", managementKey as string);
  let body: string | undefined;
  if (request.method !== "GET") {
    headers.set("Content-Type", "application/json");
    body = await request.text();
    if (keyLogin) body = "{}";
  }
  try {
    const upstream = await fetch(`${base.replace(/\/$/, "")}/api/v1/${path.map(encodeURIComponent).join("/")}`, {
      method: request.method, headers, body, cache: "no-store"
    });
    const raw = await upstream.text();
    let data: Record<string, unknown> = {};
    try { data = raw ? JSON.parse(raw) as Record<string, unknown> : {}; }
    catch { return NextResponse.json({ detail: "Invalid response from TTLE API" }, { status: 502 }); }

    if (keyLogin && upstream.ok) {
      const response = NextResponse.json({ status: "authorized" }, { status: upstream.status });
      response.cookies.set("ttle_management", managementKey as string, {
        httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "strict",
        path: "/", maxAge: 1800
      });
      return response;
    }
    if (path.join("/") === "management/session/logout") {
      const response = NextResponse.json({ status: "signed_out" });
      response.cookies.set("ttle_management", "", { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "strict", path: "/", maxAge: 0 });
      return response;
    }
    if (path.join("/") === "auth/login" && upstream.ok && typeof data.access_token === "string") {
      const responseData = { ...data }; delete responseData.access_token;
      const response = NextResponse.json(responseData, { status: upstream.status });
      response.cookies.set("ttle_session", data.access_token, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/", maxAge: Number(data.expires_in) || 900 });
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
export const PUT = proxy;
