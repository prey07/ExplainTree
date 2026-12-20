import React, { useState } from "react";

export default function TreeView({ node, edgeLabel = "Gốc" }) {
  const [open, setOpen] = useState(true);
  if (!node) return null;

  const counts = Object.entries(node.class_counts || {})
    .map(([k, v]) => `${k}: ${v}`)
    .join(", ");

  if (node.is_leaf) {
    return (
      <div className="tree-branch">
        <span className="edge-tag">{edgeLabel}</span>
        <span className="node-leaf">
          Lá: <strong>{node.label}</strong> <small>({counts})</small>
        </span>
      </div>
    );
  }

  const label =
    node.kind === "numeric"
      ? `${node.feature} (ngưỡng ${Number(node.threshold).toFixed(2)})`
      : `${node.feature} (rời rạc)`;

  return (
    <div className="tree-branch">
      <div className="node-row">
        <span className="edge-tag">{edgeLabel}</span>
        <button className="node-internal" onClick={() => setOpen(!open)} type="button">
          {open ? "▾" : "▸"} <strong>{label}</strong> <small>({counts})</small>
        </button>
      </div>
      {open && (
        <div className="tree-children">
          {Object.entries(node.children || {}).map(([key, child]) => (
            <TreeView key={key} node={child} edgeLabel={key} />
          ))}
        </div>
      )}
    </div>
  );
}
