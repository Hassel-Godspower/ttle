"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

type Branding = { company_name: string; logo_url?: string | null; primary_color: string; secondary_color: string; portal_slug: string };
type Profile = { company: { name: string; logo_url?: string | null; primary_color: string; secondary_color: string }; employee: { id: string; employee_number: string; full_name: string; email: string; phone?: string | null; department?: string | null; org_unit?: string | null; manager?: string | null }; roles: string[] };
type Team = { manager: string; direct_reports: { id: string; employee_number: string; full_name: string; email: string; org_unit_id?: string | null }[] };

async function api(path: string, method = "GET", payload?: unknown) {
  const response = await fetch(`/api/ttle/${path}`, {
    method, headers: payload ? { "Content-Type": "application/json" } : undefined,
    body: payload ? JSON.stringify(payload) : undefined, cache: "no-store"
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Request could not be completed");
  return data;
}

export default function Portal() {
  const [slug, setSlug] = useState("");
  const [branding, setBranding] = useState<Branding | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [team, setTeam] = useState<Team | null>(null);
  const [view, setView] = useState<"overview" | "team">("overview");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tenantSlug, setTenantSlug] = useState("");
  const [activationToken, setActivationToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [mode, setMode] = useState<"signin" | "activate">("signin");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const primary = profile?.company.primary_color || branding?.primary_color || "#101b31";
  const accent = profile?.company.secondary_color || branding?.secondary_color || "#d9ad54";
  const company = profile?.company.name || branding?.company_name || "TTLE";
  const initials = useMemo(() => profile?.employee.full_name.split(/\s+/).map(x => x[0]).slice(0, 2).join("").toUpperCase() || "ME", [profile]);

  async function loadProfile() {
    const result = await api("portal/me");
    setProfile(result as Profile);
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const pathParts = window.location.pathname.split("/").filter(Boolean);\n    const pathSlug = pathParts[0] === "portal" ? pathParts[1] : pathParts[0];\n    const portalSlug = params.get("company") || pathSlug || "";
    const token = params.get("token");
    if (token) { setActivationToken(token); setMode("activate"); }
    if (portalSlug && portalSlug !== "api") {
      setSlug(portalSlug);
      api(`portal/${encodeURIComponent(portalSlug)}/branding`).then(x => {
        setBranding(x as Branding);
        setTenantSlug(portalSlug);
      }).catch(() => { /* A tenant slug can also be entered on the sign-in form. */ });
    }
    loadProfile().then(() => setError("")).catch(() => undefined);
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      if (mode === "signin") {
        await api("auth/login", "POST", { tenant_slug: tenantSlug.trim(), email: email.trim(), password });
        await loadProfile();
        setMessage("You are securely signed in.");
        setPassword("");
      } else {
        await api("accounts/activate", "POST", { token: activationToken.trim(), password: newPassword });
        setMessage("Your account is activated. Sign in with your company and email.");
        setMode("signin"); setNewPassword(""); setActivationToken("");
      }
    } catch (e) { setError(e instanceof Error ? e.message : "Something went wrong"); }
    finally { setBusy(false); }
  }

  async function signOut() {
    setBusy(true); setError("");
    try { await api("auth/logout", "POST", {}); } catch { /* The session cookie is cleared by the portal proxy. */ }
    setProfile(null); setTeam(null); setView("overview"); setBusy(false);
  }

  async function openTeam() {
    setBusy(true); setError("");
    try { setTeam(await api("portal/team") as Team); setView("team"); }
    catch (e) { setError(e instanceof Error ? e.message : "Unable to load team"); }
    finally { setBusy(false); }
  }

  if (!profile) return (
    <main className="auth-shell" style={{ "--brand": primary, "--accent": accent } as React.CSSProperties}>
      <section className="auth-aside">
        <div className="brand-lockup"><div className="brand-mark">T</div><span>TTLE <small>OPERATIONS NETWORK</small></span></div>
        <div className="aside-copy">
          <p className="eyebrow">ONE ORGANIZATION. ONE CONNECTED WORKFORCE.</p>
          <h1>Every movement.<br/><em>Accounted for.</em></h1>
          <p className="aside-description">A secure workspace for your people, operations, instructions and work in motion.</p>
          <div className="aside-foot"><span className="pulse"></span> Enterprise operations platform</div>
        </div>
        <div className="aside-grid" aria-hidden="true"></div>
      </section>
      <section className="auth-main">
        <div className="auth-topline"><span>{company}</span><span>EMPLOYEE ACCESS</span></div>
        <div className="auth-card">
          <div className="mobile-brand">TTLE <span>EMPLOYEE PORTAL</span></div>
          <p className="eyebrow">{mode === "signin" ? "WELCOME BACK" : "ACCOUNT SETUP"}</p>
          <h2>{mode === "signin" ? "Sign in to your workspace" : "Activate your account"}</h2>
          <p className="muted">{mode === "signin" ? "Use the credentials issued by your organization." : "Create a secure password to activate your employee account."}</p>
          <form onSubmit={submit}>
            {mode === "signin" ? <>
              <label>Company portal ID</label>
              <input value={tenantSlug} onChange={e => setTenantSlug(e.target.value)} placeholder="e.g. your-company" required autoComplete="organization" />
              <label>Work email</label>
              <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="name@company.com" required autoComplete="username" />
              <label>Password</label>
              <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Enter your password" required autoComplete="current-password" />
            </> : <>
              <label>Invitation token</label>
              <input value={activationToken} onChange={e => setActivationToken(e.target.value)} placeholder="Paste your invitation token" required />
              <label>Create password</label>
              <input type="password" minLength={12} value={newPassword} onChange={e => setNewPassword(e.target.value)} placeholder="At least 12 characters" required autoComplete="new-password" />
            </>}
            {error && <div className="notice error" role="alert">{error}</div>}
            {message && <div className="notice success" role="status">{message}</div>}
            <button className="primary-button" disabled={busy}>{busy ? "Please wait…" : mode === "signin" ? "Sign in securely" : "Activate account"} <span>→</span></button>
          </form>
          <div className="auth-switch">
            {mode === "signin" ? <>Have an invitation? <button onClick={() => { setMode("activate"); setError(""); setMessage(""); }}>Activate account</button></> : <>Already activated? <button onClick={() => { setMode("signin"); setError(""); setMessage(""); }}>Back to sign in</button></>}
          </div>
          <div className="security-note"><span>◇</span> Protected organization access · Encrypted session</div>
        </div>
        <footer className="auth-footer">TTLE · TRACEABILITY, TRACKING & LOGISTICS ENGINEERING <span>© 2027</span></footer>
      </section>
    </main>
  );

  return (
    <main className="workspace" style={{ "--brand": primary, "--accent": accent } as React.CSSProperties}>
      <aside className="sidebar">
        <div className="side-brand"><div className="brand-mark">T</div><div>TTLE <small>WORKSPACE</small></div></div>
        <div className="side-tenant"><span className="tenant-dot"></span><div><small>ORGANIZATION</small><strong>{company}</strong></div></div>
        <nav>
          <p className="nav-label">WORKSPACE</p>
          <button className={view === "overview" ? "nav-item active" : "nav-item"} onClick={() => setView("overview")}><span>▦</span> Overview</button>
          <button className="nav-item" onClick={() => setError("The task centre is scheduled for the next TTLE module release.")}><span>☷</span> My assignments <i>SOON</i></button>
          <button className="nav-item" onClick={() => setError("Organizational communications are scheduled for the next TTLE module release.")}><span>◉</span> Communications <i>SOON</i></button>
          <p className="nav-label second">ORGANIZATION</p>
          <button className="nav-item" onClick={openTeam}><span>♧</span> My team</button>
          <button className="nav-item" onClick={() => setError("Your employee directory will appear when the directory module is enabled.")}><span>☷</span> Directory <i>SOON</i></button>
        </nav>
        <div className="sidebar-bottom"><div className="secure-badge">⌑ <span>Secure company environment</span></div><button className="signout" onClick={signOut} disabled={busy}>↗ Sign out</button></div>
      </aside>
      <section className="main-panel">
        <header className="topbar"><div><span className="crumb">Workspace</span><span className="crumb-sep">/</span><strong>{view === "team" ? "My team" : "Overview"}</strong></div><div className="top-actions"><span className="status-pill"><i></i> Account active</span><div className="avatar">{initials}</div></div></header>
        <div className="content">
          <div className="welcome-row"><div><p className="eyebrow">EMPLOYEE WORKSPACE</p><h1>{view === "team" ? "Your team" : `Good day, ${profile.employee.full_name.split(" ")[0]}.`}</h1><p className="muted">{view === "team" ? "Your direct reporting line." : "Your organization, role and work identity at a glance."}</p></div><div className="date-chip"><span>◷</span> Secure employee session</div></div>
          {error && <div className="notice error workspace-notice" role="alert">{error}<button onClick={() => setError("")}>×</button></div>}
          {message && <div className="notice success workspace-notice" role="status">{message}</div>}
          {view === "overview" ? <>
            <section className="profile-banner"><div className="profile-monogram">{initials}</div><div className="profile-text"><span>EMPLOYEE PROFILE</span><h2>{profile.employee.full_name}</h2><p>{profile.employee.department || profile.employee.org_unit || "Organization member"} <b>·</b> {profile.employee.employee_number}</p></div><div className="profile-state"><i></i> Active employee</div></section>
            <div className="section-heading"><div><h3>My information</h3><p>Your registered organization details.</p></div><span className="subtle-tag">LIVE PROFILE</span></div>
            <div className="info-grid">
              <article className="info-card"><span className="info-icon">◎</span><small>WORK EMAIL</small><strong>{profile.employee.email}</strong></article>
              <article className="info-card"><span className="info-icon">⌖</span><small>DEPARTMENT</small><strong>{profile.employee.department || "Not assigned"}</strong></article>
              <article className="info-card"><span className="info-icon">♙</span><small>REPORTS TO</small><strong>{profile.employee.manager || "Not assigned"}</strong></article>
              <article className="info-card"><span className="info-icon">▤</span><small>ORGANIZATION UNIT</small><strong>{profile.employee.org_unit || "Not assigned"}</strong></article>
            </div>
            <div className="section-heading roles-heading"><div><h3>Access & responsibilities</h3><p>Permissions currently associated with your account.</p></div></div>
            <div className="roles-card">{profile.roles.length ? profile.roles.map(role => <span className="role-chip" key={role}>{role.replaceAll("_", " ")}</span>) : <span className="muted">No additional role assignments.</span>}</div>
            <div className="notice info"><span>✦</span><div><strong>Your work, connected.</strong><p>Operational assignments, QR workflows, custody events and communications will appear here as your organization enables TTLE modules.</p></div></div>
          </> : <section className="team-card"><div className="team-head"><div><h3>Direct reports</h3><p>Employees who report directly to you.</p></div><span>{team?.direct_reports.length || 0} MEMBERS</span></div>{team?.direct_reports.length ? team.direct_reports.map(person => <div className="person-row" key={person.id}><div className="person-avatar">{person.full_name.split(/\s+/).map(x => x[0]).slice(0,2).join("").toUpperCase()}</div><div><strong>{person.full_name}</strong><small>{person.employee_number} · {person.email}</small></div><span className="person-active">Active</span></div>) : <div className="empty-state">No direct reports are currently assigned to your account.</div>}</section>}
          <footer className="workspace-footer">TTLE OPERATIONS NETWORK <span>Organization data is access-controlled and audited.</span></footer>
        </div>
      </section>
    </main>
  );
}
