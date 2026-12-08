import React from "react";

function layerColor(layer) {
  const map = {
    JWT:               "#f87171",
    RBAC:              "#fb923c",
    SLM:               "#facc15",
    SCHEMA:            "#c084fc",
    CONTEXT_SANITIZER: "#38bdf8",
  };
  return map[layer] || "#6b7280";
}

function EventRow({ e }) {
  const icon   = e.allowed ? "✅" : "❌";
  const layer  = e.blocked_by || (e.allowed ? "PASS" : "UNKNOWN");
  const color  = e.allowed ? "#4ade80" : layerColor(e.blocked_by);

  return (
    <div className={`feed-row ${e.allowed ? "feed-allowed" : "feed-blocked"}`}>
      <span className="feed-icon">{icon}</span>
      <span className="feed-tool">{e.tool}</span>
      <span className="feed-identity">{e.identity || "—"}</span>
      <span className="feed-role">{e.role || "—"}</span>
      <span className="feed-layer" style={{ color }}>{layer}</span>
      <span className="feed-latency">{e.latency_ms}ms</span>
      <span className="feed-reason">{e.reason?.slice(0, 60)}</span>
    </div>
  );
}

export default function LiveFeed({ events }) {
  const list = [...(events || [])].reverse().slice(0, 80);
  return (
    <div className="live-feed">
      <div className="feed-header">
        <span>Tool</span>
        <span>Identity</span>
        <span>Role</span>
        <span>Layer</span>
        <span>Latency</span>
        <span>Reason</span>
      </div>
      {list.length === 0 && (
        <div className="feed-empty">No events yet — run an attack to see live decisions</div>
      )}
      {list.map((e, i) => <EventRow key={i} e={e} />)}
    </div>
  );
}
