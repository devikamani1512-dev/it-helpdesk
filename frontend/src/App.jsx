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

function Chat() {
  const [msgs, setMsgs] = useState([]);
  const [text, setText] = useState("");
  const [pending, setPending] = useState(null);
  const [busy, setBusy] = useState(false);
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
  };
  const send = () => {
    const t = text.trim();
    if (!t || busy) return;
    setText(""); add("user", t);
    run(() => call("/chat", { session_id: sid, message: t }));
  };
  const decide = (approve) => {
    const p = pending;
    setPending(null);
    add("user", approve ? "✅ Approved" : "❌ Rejected");
    run(() => call("/approve", { session_id: sid, run_id: p.run_id, approve }));
  };

  return (
    <div className="layout">
      <aside className="topics">
        <h3>What can I help with?</h3>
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

      <div className="box chatbox">
        <div className="msgs">
          {msgs.length === 0 && (
            <div className="empty">👋 Hi! Describe your IT issue or pick a topic from the left.</div>
          )}
          {msgs.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
            </div>
          ))}
          {busy && <div className="msg agent">Agent thinking...</div>}
        </div>
        {pending && (
          <div className="row">
            <button className="ok" onClick={() => decide(true)}>Approve</button>
            <button className="no" onClick={() => decide(false)}>Reject</button>
          </div>
        )}
        <div className="row">
          <input value={text} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            placeholder="Describe your IT issue..." disabled={!!pending} />
          <button onClick={send} disabled={busy || !!pending}>Send</button>
        </div>
      </div>
    </div>
  );
}

function Incidents() {
  const [rows, setRows] = useState([]);
  const [report, setReport] = useState("");
  const [showAll, setShowAll] = useState(false);
  useEffect(() => { call("/incidents").then(setRows).catch((e) => setReport("❌ " + e.message)); }, []);
  const open = (id) => call(`/report/${id}`).then(setReport).catch((e) => setReport("❌ " + e.message));

  return (
    <div className="box">
      <table>
        <thead><tr><th>ID</th><th>Issue</th><th>Category</th><th>Severity</th><th>Status</th><th></th></tr></thead>
        <tbody>
          {(showAll ? rows : rows.slice(0, 10)).map((r) => (
            <tr key={r.id}>
              <td>{r.id}</td><td>{r.issue}</td><td>{r.category}</td>
              <td><span className={`tag ${r.severity}`}>{r.severity}</span></td>
              <td>{r.status}</td>
              <td><button onClick={() => open(r.id)}>Report</button></td>
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length > 10 && (
  <button style={{ marginTop: 10 }} onClick={() => setShowAll(!showAll)}>
    {showAll ? "Show latest 10" : `Show all (${rows.length})`}
  </button>
)}
      {report && <div className="report"><ReactMarkdown remarkPlugins={[remarkGfm]}>{report}</ReactMarkdown></div>}
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState("chat");
  return (
    <div className="app">
      <header className="top">
        <h1>🛠️ IT Helpdesk Agent</h1>
        <p>Agentic RAG · MCP tools · Human approval · Auto incident reports</p>
      </header>
      <nav>
        <button className={tab === "chat" ? "on" : ""} onClick={() => setTab("chat")}>💬 Chat</button>
        <button className={tab === "inc" ? "on" : ""} onClick={() => setTab("inc")}>📋 Incidents</button>
      </nav>
      <div hidden={tab !== "chat"}><Chat /></div>
      {tab === "inc" && <Incidents />}
    </div>
  );
}