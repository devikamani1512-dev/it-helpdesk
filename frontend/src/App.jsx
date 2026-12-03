import { useState, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import "./App.css";

const API = import.meta.env.VITE_API_URL;
const KEY = import.meta.env.VITE_API_KEY;
const sid = "s" + Math.random().toString(36).slice(2, 10);

const TOPICS = [
  { name: "Network", icon: "🌐", items: [
    ["VPN not connecting", "My VPN is not connecting from home"],
    ["WiFi no internet", "my wifi has no internet"],
    ["Slow internet", "My internet is very slow today"],
    ["Shared drive access", "I cannot open the shared drive"],
    ["🚨 Company VPN down (Critical)", "entire company VPN is down, nobody can work"],
  ]},
  { name: "Account", icon: "🔑", items: [
    ["Forgot password", "I forgot my password, my username is devi"],
    ["Account locked", "My account is locked after wrong password attempts"],
    ["MFA code not coming", "I am not getting the MFA verification code"],
  ]},
  { name: "Software", icon: "💻", items: [
    ["Outlook problem", "Outlook is not opening on my laptop"],
    ["Install software", "How do I get new software installed?"],
    ["Teams/Zoom audio", "No sound in Teams meeting"],
    ["Windows update", "Windows update is stuck"],
  ]},
  { name: "Hardware", icon: "🖨️", items: [
    ["Printer", "My printer is not printing"],
    ["Monitor", "My monitor shows no display"],
    ["Mouse / keyboard", "My mouse and keyboard are not working"],
    ["Bluetooth", "Bluetooth headset is not pairing"],
    ["Disk full", "My disk is almost full"],
    ["Slow laptop", "My laptop is very slow"],
    ["Blue screen", "My laptop shows a blue screen error"],
  ]},
  { name: "Security", icon: "🛡️", items: [
    ["Phishing email", "I got a suspicious email asking for my login"],
    ["Antivirus alert", "My antivirus shows a virus warning"],
  ]},
];

async function call(path, body) {
  const r = await fetch(API + path, {
    method: body ? "POST" : "GET",
    headers: { "X-API-Key": KEY, "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    throw new Error(typeof e.detail === "string" ? e.detail : "Request failed");
  }
  return r.headers.get("content-type")?.includes("json") ? r.json() : r.text();
}

function Chat({ onDone }) {
  const [msgs, setMsgs] = useState([]);
  const [text, setText] = useState("");
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);
  const [file, setFile] = useState(null);   // {file_id, filename}
  const add = (role, content) => setMsgs((m) => [...m, { role, content }]);

  const handle = (r) => {
    if (r.status === "approval_required") {
      setPending(r);
      add("agent", `⚠️ Approval needed: **${r.action}(${r.arg})**`);
    } else {
      setPending(null);
      add("agent", `${r.answer}\n\n*${r.category} | ${r.severity} | ${r.status}${r.ticket_id ? " | " + r.ticket_id : ""}*`);
    }
  };
  const run = async (fn) => {
    setBusy(true);
    try { handle(await fn()); } catch (e) { add("agent", "❌ " + e.message); }
        setBusy(false);
    if (onDone) onDone();
  };

    const upload = async (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f || busy) return;
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("file", f);
      const r = await fetch(API + "/upload", { method: "POST", headers: { "X-API-Key": KEY }, body: fd });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(typeof d.detail === "string" ? d.detail : "Upload failed");
      setFile({ file_id: d.file_id, filename: d.filename });
    } catch (err) {
      add("agent", "❌ " + err.message);
    }
    setBusy(false);
  };
  const send = () => {
    const t = text.trim();
    if (!t || busy) return;
        const f = file;
    setText(""); setFile(null);
    add("user", f ? `📎 ${f.filename}\n\n${t}` : t);
    run(() => call("/chat", { session_id: sid, message: t, ...(f ? { file_id: f.file_id } : {}) }));
  };
  const decide = (approve) => {
    const p = pending;
    setPending(null);
    add("user", approve ? "✅ Approved" : "❌ Rejected");
    run(() => call("/approve", { session_id: sid, run_id: p.run_id, approve }));
  };

  return (
    <div className="layout">
      <div className="panel chatbox">
        <div className="msgs">
          {msgs.length === 0 && (
            <div className="empty">
              <div className="orb">🤖</div>
              <h2>How can I help you today?</h2>
              <p>Describe your IT issue or pick a topic from the right.</p>
            </div>
          )}
          {msgs.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
            </div>
          ))}
          {busy && (
            <div className="msg agent typing"><span></span><span></span><span></span> Agent thinking...</div>
          )}
        </div>
        {pending && (
          <div className="row approve-row">
            <button className="ok" onClick={() => decide(true)}>Approve</button>
            <button className="no" onClick={() => decide(false)}>Reject</button>
          </div>
        )}
               {file && (
          <div className="filechip">
            📎 {file.filename}
            <button onClick={() => setFile(null)} title="Remove">✕</button>
          </div>
        )}
        <div className="row">
          <label className={`clip ${busy || pending ? "off" : ""}`} title="Attach .txt / .log / .pdf">
            📎
            <input type="file" accept=".txt,.log,.pdf" hidden onChange={upload} disabled={busy || !!pending} />
          </label>
          <input value={text} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            placeholder="Describe your IT issue..." disabled={!!pending} />
          <button className="send" onClick={send} disabled={busy || !!pending}>Send</button>
        </div>
      </div>

      <aside className="panel topics">
        <h3>Quick topics</h3>
        <p className="hint">Click a topic to fill the question, then press Send.</p>
        {TOPICS.map((c) => (
          <div key={c.name} className="cat">
            <div className="cat-title">{c.icon} {c.name}</div>
            <div className="chips">
              {c.items.map(([label, q]) => (
                <button key={label} className="chip" disabled={busy || !!pending}
                  onClick={() => setText(q)}>{label}</button>
              ))}
            </div>
          </div>
        ))}
      </aside>
    </div>
  );
}

function Incidents() {
  const [rows, setRows] = useState([]);
  const [report, setReport] = useState("");
  const [showAll, setShowAll] = useState(false);
  useEffect(() => { call("/incidents").then(setRows).catch((e) => setReport("❌ " + e.message)); }, []);
  const open = (id) => call(`/report/${id}`).then(setReport).catch((e) => setReport("❌ " + e.message));

  const critical = rows.filter((r) => r.severity === "Critical").length;
  const escalated = rows.filter((r) => r.status === "escalated").length;
  const resolved = rows.filter((r) => r.status === "action_done" || r.status === "suggested_fix").length;
  const stats = [
    ["Total incidents", rows.length, "s-blue"],
    ["Resolved", resolved, "s-green"],
    ["Escalated", escalated, "s-orange"],
    ["Critical", critical, "s-red"],
  ];

  return (
    <div>
      <div className="stats">
        {stats.map(([label, n, cls]) => (
          <div key={label} className={`stat ${cls}`}>
            <div className="stat-n">{n}</div>
            <div className="stat-l">{label}</div>
          </div>
        ))}
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>Issue</th><th>Category</th><th>Severity</th><th>Status</th><th></th></tr></thead>
          <tbody>
            {(showAll ? rows : rows.slice(0, 10)).map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td><td>{r.issue}</td><td>{r.category}</td>
                <td><span className={`tag ${r.severity}`}>{r.severity}</span></td>
                <td>{r.status}</td>
                <td><button className="mini" onClick={() => open(r.id)}>Report</button></td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length > 10 && (
          <button className="mini" style={{ marginTop: 12 }} onClick={() => setShowAll(!showAll)}>
            {showAll ? "Show latest 10" : `Show all (${rows.length})`}
          </button>
        )}
        {report && <div className="report"><ReactMarkdown remarkPlugins={[remarkGfm]}>{report}</ReactMarkdown></div>}
      </div>
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState("chat");
  const [chatKey, setChatKey] = useState(0);
  const [rows, setRows] = useState([]);
  const loadRows = () => call("/incidents").then(setRows).catch(() => {});
  useEffect(() => { loadRows(); }, [tab]);

  const resolved = rows.filter((r) => r.status === "action_done" || r.status === "suggested_fix").length;
  const escalated = rows.filter((r) => r.status === "escalated").length;
  const newChat = () => { setChatKey((k) => k + 1); setTab("chat"); };

  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">
          <div className="logo">🛠️</div>
          <div><b>IT Helpdesk</b><span>Agent</span></div>
        </div>
        <button className="newchat" onClick={newChat}>+ New chat</button>
        <nav>
          <button className={tab === "chat" ? "on" : ""} onClick={() => setTab("chat")}>💬 Chat</button>
          <button className={tab === "inc" ? "on" : ""} onClick={() => setTab("inc")}>📋 Incidents</button>
        </nav>

        <div className="side-title">Recent issues</div>
        <div className="recent">
          {rows.slice(0, 5).map((r) => (
            <button key={r.id} className="recent-item" title={r.issue} onClick={() => setTab("inc")}>
              <i className={`dot ${r.severity}`}></i><span>{r.issue}</span>
            </button>
          ))}
          {rows.length === 0 && <div className="none">No incidents yet</div>}
        </div>

        <div className="live">
          <div><b>{rows.length}</b><span>Total</span></div>
          <div><b>{resolved}</b><span>Resolved</span></div>
          <div><b>{escalated}</b><span>Escalated</span></div>
        </div>

        <div className="side-foot">
          <div>Agentic RAG</div><div>MCP tools</div><div>Human approval</div><div>Auto reports</div>
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <h1>{tab === "chat" ? "Agent Console" : "Incident Dashboard"}</h1>
          <span className="status"><i></i> Agent online</span>
        </header>
        <div hidden={tab !== "chat"}><Chat key={chatKey} onDone={loadRows} /></div>
        {tab === "inc" && <Incidents />}
      </main>
    </div>
  );
}