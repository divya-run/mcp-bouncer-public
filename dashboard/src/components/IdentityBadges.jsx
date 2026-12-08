import React from "react";

const AGENTS = [
  { name: "ARIA",  role: "admin",     color: "#4ade80" },
  { name: "FINN",  role: "developer", color: "#60a5fa" },
  { name: "REX",   role: "readonly",  color: "#a78bfa" },
  { name: "ROGUE", role: "no JWT",    color: "#f87171" },
];

export default function IdentityBadges({ events }) {
  // Count recent blocks per identity
  const blockCounts = {};
  (events || []).forEach((e) => {
    if (!e.allowed && e.identity) {
      blockCounts[e.identity] = (blockCounts[e.identity] || 0) + 1;
    }
  });

  return (
    <div className="identity-badges">
      {AGENTS.map((a) => (
        <div key={a.name} className="badge" style={{ borderColor: a.color }}>
          <span className="badge-dot" style={{ background: a.color }} />
          <span className="badge-name">{a.name}</span>
          <span className="badge-role">{a.role}</span>
          {blockCounts[a.name.toLowerCase()] > 0 && (
            <span className="badge-blocks">
              {blockCounts[a.name.toLowerCase()]} blocked
            </span>
          )}
        </div>
      ))}
    </div>
  );
}
