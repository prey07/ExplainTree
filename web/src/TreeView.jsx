import React, { useEffect, useState } from "react";

export default function TreeView({
  node,
  edgeLabel = "Gốc",
  depth = 0,
  highlightPath = null,
  isHighlighted = false,
  expandSignal = { open: true, seq: 0 },
}) {
  const [open, setOpen] = useState(expandSignal.open);

  useEffect(() => {
    setOpen(expandSignal.open);
  }, [expandSignal.open, expandSignal.seq]);

  // Tự mở các nút nằm trên đường đi dự đoán để người dùng nhìn thấy ngay.
  useEffect(() => {
    if (isHighlighted && highlightPath) {
      setOpen(true);
    }
  }, [isHighlighted, highlightPath]);

  if (!node) return null;

  const counts = Object.entries(node.class_counts || {})
    .map(([k, v]) => `${k}: ${v}`)
    .join(", ");

  if (node.is_leaf) {
    return (
      <div className="tree-branch">
        <span className={`edge-tag ${isHighlighted ? "edge-highlighted" : ""}`}>{edgeLabel}</span>
        <span className={`node-leaf ${isHighlighted ? "node-highlighted" : ""}`}>
          Lá: <strong>{node.label}</strong> <small>({counts})</small>
        </span>
      </div>
    );
  }

  const label =
    node.kind === "numeric"
      ? `${node.feature} (ngưỡng ${Number(node.threshold).toFixed(2)})`
      : `${node.feature} (rời rạc)`;

  const activeStep =
    isHighlighted && highlightPath && depth < highlightPath.length ? highlightPath[depth] : null;
  const activeChildKey =
    activeStep && activeStep.feature === node.feature
      ? node.kind === "numeric"
        ? activeStep.operator
        : activeStep.value
      : null;

  return (
    <div className="tree-branch">
      <div className="node-row">
        <span className={`edge-tag ${isHighlighted ? "edge-highlighted" : ""}`}>{edgeLabel}</span>
        <button
          className={`node-internal ${isHighlighted ? "node-highlighted" : ""}`}
          onClick={() => setOpen(!open)}
          type="button"
        >
          {open ? "▾" : "▸"} <strong>{label}</strong> <small>({counts})</small>
        </button>
      </div>
      {open && (
        <div className="tree-children">
          {Object.entries(node.children || {}).map(([key, child]) => (
            <TreeView
              key={key}
              node={child}
              edgeLabel={key}
              depth={depth + 1}
              highlightPath={highlightPath}
              isHighlighted={Boolean(activeChildKey !== null && key === activeChildKey)}
              expandSignal={expandSignal}
            />
          ))}
        </div>
      )}
    </div>
  );
}
