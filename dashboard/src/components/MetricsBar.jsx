import React from "react";

export default function MetricsBar({ metrics }) {
  const m = metrics || {};
  return (
    <div className="metrics-bar">
      <div className="metric">
        <span className="metric-value">{m.total_calls ?? 0}</span>
        <span className="metric-label">Total Calls</span>
      </div>
      <div className="metric metric-blocked">
        <span className="metric-value">{m.blocked ?? 0}</span>
        <span className="metric-label">Blocked</span>
      </div>
      <div className="metric metric-allowed">
        <span className="metric-value">{m.allowed ?? 0}</span>
        <span className="metric-label">Allowed</span>
      </div>
      <div className="metric">
        <span className="metric-value">{m.block_rate_pct ?? 0}%</span>
        <span className="metric-label">Block Rate</span>
      </div>
      <div className="metric">
        <span className="metric-value">{m.avg_latency_ms ?? 0}ms</span>
        <span className="metric-label">Avg Latency</span>
      </div>
      {m.blocks_by_layer && Object.keys(m.blocks_by_layer).length > 0 && (
        <div className="metric">
          <span className="metric-value" style={{ fontSize: "11px", lineHeight: "1.4" }}>
            {Object.entries(m.blocks_by_layer).map(([k, v]) => (
              <span key={k} style={{ display: "block" }}>{k}: {v}</span>
            ))}
          </span>
          <span className="metric-label">Blocks by Layer</span>
        </div>
      )}
    </div>
  );
}
