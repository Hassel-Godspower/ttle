"use client";

import { FormEvent, useEffect, useState } from "react";

type Tenant = { id: string; name: string; slug: string; active: boolean };
type Unit = { id: string; name: string; code: string; unit_type: string; parent_id?: string | null };
type Employee = { id: string; employee_number: string; full_name: string; email: string; active: boolean; org_unit_id?: string | null };
type Role = { id: string; code: string; name: string };
type Settings = { legal_name: string; logo_url?: string | null; primary_color: string; secondary_color: string; timezone: string; employee_portal_slug: string };
type Data = { tenants: Tenant[]; units: Unit[]; employees: Employee[]; roles: Role[]; accounts: any[] };

async function api(path: string, method = "GET", payload?: unknown) {
  const response = await fetch(`/api/ttle/${path}`, {
    method, headers: payload ? { "Content-Type": "application/json" } : undefined,
    body: payload === undefined ? undefined : JSON.stringify(payload), cache: "no-store"
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || "The request could not be completed");
  return body;
}

const emptySettings: Settings = { legal_name: "", logo_url: "", primary_color: "#101b31", secondary_color: "#d9ad54", timezone: "UTC", employee_portal_slug: "" };

export default function ManagementConsole() {
  const [key, setKey] = useState("");
  const [authenticated, setAuthenticated] = useState(false);
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [tenantId, setTenantId] = useState("");
  const [data, setData] = useState<Data>({ tenants: [], units: [], employees: [], roles: [], accounts: [] });
  const [settings, setSettings] = useState<Settings>(emptySettings);
  const [section, setSection] = useState("overview");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [inviteUrl, setInviteUrl] = useState("");
  const [qrUrl, setQrUrl] = useState("");

  async function loadTenants() {
    const rows = await api("tenants") as Tenant[];
    setTenants(rows); setData(d => ({ ...d, tenants: rows }));
    if (!tenantId && rows.length) setTenantId(rows[0].id);
  }
  async function loadTenant(id: string) {
    if (!id) return;
    const [s, units, employees, roles, accounts] = await Promise.all([
      api(`tenants/${id}/settings`), api(`tenants/${id}/org-units`),
      api(`tenants/${id}/employees`), api(`tenants/${id}/roles`), api(`tenants/${id}/accounts`)
    ]);
    setSettings(s as Settings);
    setData({ tenants, units, employees, roles, accounts });
  }
  useEffect(() => {
    api("tenants").then(rows => { setAuthenticated(true); setTenants(rows); setData(d => ({ ...d, tenants: rows })); if (rows.length) setTenantId(rows[0].id); }).catch(() => undefined);
  }, []);
  useEffect(() => { if (authenticated && tenantId) loadTenant(tenantId).catch(e => setError(e.message)); }, [authenticated, tenantId]);

  async function run(action: () => Promise<void>, success: string) {
    setBusy(true); setError(""); setNotice("");
    try { await action(); setNotice(success); }
    catch (e) { setError(e instanceof Error ? e.message : "Operation failed"); }
    finally { setBusy(false); }
  }
  async function signIn(e: FormEvent) {
    e.preventDefault();
    await run(async () => {
      await api("management/session", "POST", { management_key: key });
      setAuthenticated(true); setKey(""); await loadTenants();
    }, "Management session established.");
  }
  async function createTenant(e: FormEvent) {
    e.preventDefault();
    const form = new FormData(e.currentTarget as HTMLFormElement);
    await run(async () => {
      const created = await api("tenants", "POST", { name: form.get("name"), slug: form.get("slug") });
      setTenantId(created.id); await loadTenants();
      setSection("settings");
    }, "Customer workspace created.");
  }
  async function saveSettings(e: FormEvent) {
    e.preventDefault();
    await run(async () => {
      await api(`tenants/${tenantId}/settings`, "PUT", settings);
      await loadTenant(tenantId);
    }, "Company profile and employee portal branding saved.");
  }
  async function createUnit(e: FormEvent) {
    e.preventDefault(); const f = new FormData(e.currentTarget as HTMLFormElement);
    await run(async () => {
      await api(`tenants/${tenantId}/org-units`, "POST", { unit_type: f.get("unit_type"), code: f.get("code"), name: f.get("name"), parent_id: f.get("parent_id") || null });
      await loadTenant(tenantId); (e.target as HTMLFormElement).reset();
    }, "Organizational unit created.");
  }
  async function createEmployee(e: FormEvent) {
    e.preventDefault(); const f = new FormData(e.currentTarget as HTMLFormElement);
    await run(async () => {
      const employee = await api(`tenants/${tenantId}/employees`, "POST", {
        employee_number: f.get("employee_number"), full_name: f.get("full_name"),
        email: f.get("email"), phone: f.get("phone") || null,
        org_unit_id: f.get("org_unit_id") || null, manager_id: f.get("manager_id") || null
      });
      const invitation = await api(`tenants/${tenantId}/employees/${employee.id}/invite`, "POST", {});
      setInviteUrl(invitation.activation_url); await loadTenant(tenantId); (e.target as HTMLFormElement).reset();
    }, "Employee created and one-time activation invitation generated.");
  }
  async function createRole(e: FormEvent) {
    e.preventDefault(); const f = new FormData(e.currentTarget as HTMLFormElement);
    await run(async () => {
      await api(`tenants/${tenantId}/roles`, "POST", { code: f.get("code"), name: f.get("name"), description: f.get("description") || null });
      await loadTenant(tenantId); (e.target as HTMLFormElement).reset();
    }, "Role created.");
  }
  async function grantRole(e: FormEvent) {
    e.preventDefault(); const f = new FormData(e.currentTarget as HTMLFormElement);
    await run(async () => {
      await api(`tenants/${tenantId}/accounts/${f.get("account_id")}/roles`, "POST", { role_id: f.get("role_id"), scope_type: f.get("scope_type"), scope_id: f.get("scope_id") || null });
      await loadTenant(tenantId); (e.target as HTMLFormElement).reset();
    }, "Role assignment created.");
  }
  async function issueQr(e: FormEvent) {
    e.preventDefault(); const f = new FormData(e.currentTarget as HTMLFormElement);
    await run(async () => {
      const qr = await api(`tenants/${tenantId}/qr-identities`, "POST", { subject_type: f.get("subject_type"), subject_id: f.get("subject_id"), issued_by: f.get("issued_by") });
      setQrUrl(qr.resolver_url);
    }, "QR identity issued. Print the resolver URL as a QR label using your approved label workflow.");
  }
  async function signOut() {
    await fetch("/api/ttle/management/session/logout", { method: "POST" });
    setAuthenticated(false); setTenants([]); setTenantId(""); setData({ tenants: [], units: [], employees: [], roles: [], accounts: [] });
  }

  if (!authenticated) return <main className="mg-login"><div className="mg-login-card"><div className="mg-brand"><span>T</span> TTLE <small>MANAGEMENT CONSOLE</small></div><p className="mg-eyebrow">AUTHORIZED ADMINISTRATORS</p><h1>Manage your operations network.</h1><p className="mg-muted">Sign in with the installation's bootstrap management key. This transitional access method must be replaced by individually authenticated administrators before production.</p><form onSubmit={signIn}><label>Management API key</label><input type="password" value={key} onChange={e => setKey(e.target.value)} required autoComplete="current-password" placeholder="Enter management key"/><button disabled={busy}>{busy ? "Verifying…" : "Open management console"} <b>→</b></button></form>{error && <p className="mg-error">{error}</p>}<footer>TTLE · TRACEABILITY, TRACKING & LOGISTICS ENGINEERING</footer></div></main>;

  const selected = tenants.find(t => t.id === tenantId);
  return <main className="mg-shell">
    <aside className="mg-sidebar"><div className="mg-brand"><span>T</span> TTLE <small>CONTROL PLANE</small></div><div className="mg-install"><i/> CUSTOMER INSTALLATION<br/><b>Management workspace</b></div><p className="mg-nav-label">ADMINISTRATION</p>
      {[["overview","Overview"],["customers","Customer workspaces"],["settings","Company & branding"],["structure","Departments & facilities"],["people","Employees & invitations"],["access","Roles & permissions"],["identity","QR identities"]].map(([id,label])=><button key={id} className={section===id?"selected":""} onClick={()=>setSection(id)}>{label}</button>)}
      <div className="mg-side-bottom"><span>Bootstrap administrator session</span><button onClick={signOut}>Sign out ↗</button></div>
    </aside>
    <section className="mg-main"><header className="mg-top"><div><small>TTLE / MANAGEMENT</small><strong>{selected?.name || "Customer administration"}</strong></div><div className="mg-session"><i/> SECURE SESSION</div></header>
      <div className="mg-content"><div className="mg-title"><div><p className="mg-eyebrow">ORGANIZATION CONTROL</p><h1>{({overview:"Operations overview",customers:"Customer workspaces",settings:"Company identity & branding",structure:"Organizational structure",people:"Employee administration",access:"Roles & access governance",identity:"QR identity registry"} as Record<string,string>)[section]}</h1><p className="mg-muted">Configure a customer installation and administer its people, structure and identity.</p></div>
      {section!=="customers" && <select value={tenantId} onChange={e=>setTenantId(e.target.value)} aria-label="Select customer workspace">{tenants.map(t=><option key={t.id} value={t.id}>{t.name}</option>)}</select>}</div>
      {error && <div className="mg-alert error">{error}</div>}{notice && <div className="mg-alert success">{notice}</div>}
      {section==="overview" && <><div className="mg-stats"><article><small>CUSTOMER WORKSPACES</small><strong>{tenants.length}</strong><span>Configured in this installation</span></article><article><small>EMPLOYEES</small><strong>{data.employees.length}</strong><span>Registered profiles</span></article><article><small>ORG UNITS</small><strong>{data.units.length}</strong><span>Departments, facilities and teams</span></article><article><small>USER ACCOUNTS</small><strong>{data.accounts.length}</strong><span>Invited and active identities</span></article></div><div className="mg-panel"><h2>Selected customer</h2><div className="mg-detail-grid"><div><small>LEGAL / DISPLAY NAME</small><b>{settings.legal_name || selected?.name}</b></div><div><small>COMPANY SLUG</small><b>{selected?.slug}</b></div><div><small>EMPLOYEE PORTAL</small><b>/portal/{settings.employee_portal_slug}</b></div><div><small>STATUS</small><b>{selected?.active ? "Active" : "Inactive"}</b></div></div></div><div className="mg-panel"><h2>Recommended setup sequence</h2><ol className="mg-steps"><li>Create the customer workspace.</li><li>Configure its company identity, branding and employee portal slug.</li><li>Build departments, facilities and teams.</li><li>Register employees and issue their one-time activation invitations.</li><li>Create roles and assign scoped permissions.</li><li>Issue QR identities only for authorized operational subjects.</li></ol></div></>}
      {section==="customers" && <div className="mg-two"><div className="mg-panel"><h2>Create customer workspace</h2><p className="mg-muted">Create a separate tenant and data boundary inside this TTLE installation.</p><form onSubmit={createTenant}><label>Organization name</label><input name="name" required minLength={2} placeholder="e.g. Northstar Logistics Ltd"/><label>Unique company slug</label><input name="slug" required pattern="[a-z0-9]+(-[a-z0-9]+)*" placeholder="northstar-logistics"/><button disabled={busy}>Create customer workspace</button></form></div><div className="mg-panel"><h2>Installed customers</h2>{tenants.map(t=><button className="mg-list-row" key={t.id} onClick={()=>{setTenantId(t.id);setSection("overview")}}><span><b>{t.name}</b><small>{t.slug}</small></span><em>{t.active?"ACTIVE":"INACTIVE"}</em></button>)}</div></div>}
      {section==="settings" && <div className="mg-panel mg-form-panel"><h2>Company profile</h2><p className="mg-muted">These settings personalize the employee portal for this customer.</p><form onSubmit={saveSettings} className="mg-form-grid"><div className="wide"><label>Legal / display name</label><input value={settings.legal_name || ""} onChange={e=>setSettings({...settings,legal_name:e.target.value})} required/></div><div className="wide"><label>Logo URL</label><input value={settings.logo_url || ""} onChange={e=>setSettings({...settings,logo_url:e.target.value})} placeholder="https://…"/></div><div><label>Primary color</label><input type="color" value={settings.primary_color} onChange={e=>setSettings({...settings,primary_color:e.target.value})}/></div><div><label>Accent color</label><input type="color" value={settings.secondary_color} onChange={e=>setSettings({...settings,secondary_color:e.target.value})}/></div><div><label>Timezone</label><input value={settings.timezone} onChange={e=>setSettings({...settings,timezone:e.target.value})} placeholder="Africa/Lagos"/></div><div><label>Employee portal slug</label><input value={settings.employee_portal_slug} onChange={e=>setSettings({...settings,employee_portal_slug:e.target.value})} required pattern="[a-z0-9-]+"/></div><div className="wide"><button disabled={busy}>Save company configuration</button></div></form><div className="mg-preview"><span style={{background:settings.primary_color}}>{settings.legal_name || selected?.name || "Company name"}</span><b style={{background:settings.secondary_color}}>EMPLOYEE PORTAL PREVIEW</b><small>https://your-ttle-host/portal/{settings.employee_portal_slug}</small></div></div>}
      {section==="structure" && <div className="mg-two"><div className="mg-panel"><h2>Create organizational unit</h2><form onSubmit={createUnit}><label>Unit type</label><select name="unit_type"><option value="department">Department</option><option value="facility">Facility</option><option value="team">Team</option></select><label>Unit code</label><input name="code" required placeholder="OPS-LAG"/><label>Unit name</label><input name="name" required placeholder="Operations Lagos"/><label>Parent unit (optional)</label><select name="parent_id"><option value="">No parent</option>{data.units.map(u=><option value={u.id} key={u.id}>{u.name} · {u.unit_type}</option>)}</select><button disabled={busy}>Create organizational unit</button></form></div><div className="mg-panel"><h2>Organization directory</h2>{data.units.map(u=><div className="mg-table-row" key={u.id}><span><b>{u.name}</b><small>{u.code}</small></span><em>{u.unit_type}</em></div>)}{!data.units.length&&<p className="mg-muted">No organizational units created yet.</p>}</div></div>}
      {section==="people" && <div className="mg-two"><div className="mg-panel"><h2>Register employee</h2><p className="mg-muted">Creates an employee and generates a one-time 24-hour activation link.</p><form onSubmit={createEmployee}><label>Employee number</label><input name="employee_number" required/><label>Full name</label><input name="full_name" required/><label>Work email</label><input type="email" name="email" required/><label>Phone</label><input name="phone"/><label>Department / unit</label><select name="org_unit_id"><option value="">Unassigned</option>{data.units.map(u=><option key={u.id} value={u.id}>{u.name}</option>)}</select><label>Reports to</label><select name="manager_id"><option value="">No manager</option>{data.employees.filter(e=>e.active).map(e=><option key={e.id} value={e.id}>{e.full_name}</option>)}</select><button disabled={busy}>Register employee & generate invitation</button></form>{inviteUrl&&<div className="mg-generated"><b>Activation link generated</b><p>{inviteUrl}</p><button type="button" onClick={()=>navigator.clipboard.writeText(inviteUrl)}>Copy invitation link</button></div>}</div><div className="mg-panel"><h2>Employee register <span>{data.employees.length}</span></h2>{data.employees.map(e=><div className="mg-table-row" key={e.id}><span><b>{e.full_name}</b><small>{e.employee_number} · {e.email}</small></span><em>{e.active?"ACTIVE":"INACTIVE"}</em></div>)}</div></div>}
      {section==="access" && <div className="mg-two"><div className="mg-panel"><h2>Create role</h2><form onSubmit={createRole}><label>Role code</label><input name="code" required pattern="[a-z][a-z0-9_]*" placeholder="warehouse_supervisor"/><label>Display name</label><input name="name" required placeholder="Warehouse Supervisor"/><label>Description</label><input name="description"/><button disabled={busy}>Create role</button></form><hr/><h2>Assign role to account</h2><form onSubmit={grantRole}><label>Employee account</label><select name="account_id" required>{data.accounts.map(a=><option key={a.account_id} value={a.account_id}>{a.full_name} · {a.email} ({a.status})</option>)}</select><label>Role</label><select name="role_id" required>{data.roles.map(r=><option key={r.id} value={r.id}>{r.name} ({r.code})</option>)}</select><label>Scope</label><select name="scope_type"><option value="tenant">Entire customer</option><option value="department">Department</option><option value="facility">Facility</option><option value="team">Team</option></select><label>Scope unit ID</label><select name="scope_id"><option value="">Tenant-wide / choose below</option>{data.units.map(u=><option key={u.id} value={u.id}>{u.name} · {u.id}</option>)}</select><button disabled={busy}>Assign role</button></form></div><div className="mg-panel"><h2>Defined roles</h2>{data.roles.map(r=><div className="mg-table-row" key={r.id}><span><b>{r.name}</b><small>{r.code}</small></span></div>)}<hr/><h2>Account register</h2>{data.accounts.map(a=><div className="mg-table-row" key={a.account_id}><span><b>{a.full_name}</b><small>{a.email}</small></span><em>{a.status}</em></div>)}</div></div>}
      {section==="identity" && <div className="mg-two"><div className="mg-panel"><h2>Issue QR identity</h2><p className="mg-muted">QR identities are issued only by authorized management. The QR contains an opaque resolver identifier, not personal information.</p><form onSubmit={issueQr}><label>Subject type</label><select name="subject_type"><option value="consignment">Consignment</option><option value="asset">Asset</option><option value="inventory_item">Inventory item</option><option value="pallet">Pallet</option><option value="warehouse_location">Warehouse location</option><option value="vehicle">Vehicle</option></select><label>Subject ID</label><input name="subject_id" required placeholder="e.g. CONS-2027-001"/><label>Issued by (admin reference)</label><input name="issued_by" required placeholder="Management operator ID"/><button disabled={busy}>Issue QR identity</button></form>{qrUrl&&<div className="mg-generated"><b>QR resolver issued</b><p>{qrUrl}</p><button type="button" onClick={()=>navigator.clipboard.writeText(qrUrl)}>Copy resolver URL</button></div>}</div><div className="mg-panel"><h2>Identity governance</h2><ul className="mg-steps"><li>QR identifiers are random and opaque.</li><li>Scanning does not authenticate the person holding the label.</li><li>Every protected workflow requires employee authentication and authorization.</li><li>QR lifecycle operations remain management-controlled.</li><li>Revoke and replacement workflows will be added to the identity registry module.</li></ul></div></div>}
      <footer className="mg-footer">TTLE CONTROL PLANE <span>Tenant-scoped administration · Audit and authorization requirements apply.</span></footer>
    </div></section>
  </main>;
}
