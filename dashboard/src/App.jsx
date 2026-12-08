import React, { useState, useEffect, useRef, useCallback } from "react";
import MetricsBar     from "./components/MetricsBar";
import IdentityBadges from "./components/IdentityBadges";
import LiveFeed       from "./components/LiveFeed";
import AttackPanel    from "./components/AttackPanel";

// nginx (Docker) and the Vite dev server both proxy /ws to the Bouncer.
// Set VITE_WS_URL to point somewhere else.
const WS_URL = import.meta.env.VITE_WS_URL || `ws://${window.location.hostname}/ws`;

export default function App() {
  const [metrics,    setMetrics]    = useState(null);
  const [events,     setEvents]     = useState([]);
  const [wsStatus,   setWsStatus]   = useState("connecting");
  const [activeTab,  setActiveTab]  = useState("attacks");
  const wsRef = useRef(null);

  const connect = useCallback(() => {
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;
    ws.onopen    = () => setWsStatus("connected");
    ws.onmessage = (msg) => {
      try {
        const payload = JSON.parse(msg.data);
        if (payload.type === "metrics") {
          setMetrics(payload.data);
        } else if (payload.type === "decision") {
          const e = payload.data || payload;
          setEvents((prev) => [...prev.slice(-199), e]);
          fetch("/api/metrics").then((r) => r.json()).then(setMetrics).catch(() => {});
        } else if (payload.tool) {
          setEvents((prev) => [...prev.slice(-199), payload]);
        }
      } catch (_) {}
    };
    ws.onclose = () => { setWsStatus("disconnected"); setTimeout(connect, 3000); };
    ws.onerror = () => { setWsStatus("error"); ws.close(); };
  }, []);

  useEffect(() => {
    connect();
    fetch("/api/metrics").then((r) => r.json()).then(setMetrics).catch(() => {});
    return () => wsRef.current?.close();
  }, [connect]);

  const statusColor = { connected: "#4ade80", disconnected: "#f87171", connecting: "#facc15", error: "#f87171" }[wsStatus] || "#6b7280";

  return (
    <div className="app">
      <header className="header">
        <div className="header-left">
          <span className="logo">🛡️ MCP Bouncer</span>
          <span className="tagline">Zero Trust Security Proxy for AI Agent Networks</span>
        </div>
        <div className="header-right">
          <span className="ws-indicator" style={{ color: statusColor }}>● {wsStatus}</span>
        </div>
      </header>
      <MetricsBar metrics={metrics} />
      <IdentityBadges events={events} />
      <nav className="tab-nav">
        <button className={`tab-btn ${activeTab === "attacks" ? "active" : ""}`} onClick={() => setActiveTab("attacks")}>Attacks</button>
        <button className={`tab-btn ${activeTab === "feed" ? "active" : ""}`} onClick={() => setActiveTab("feed")}>
          Live Feed {events.length > 0 && <span className="badge-count">{events.length}</span>}
        </button>
      </nav>
      <main className="main">
        {activeTab === "attacks" && <AttackPanel />}
        {activeTab === "feed"    && <LiveFeed events={events} />}
      </main>
    </div>
  );
}
