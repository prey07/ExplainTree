import React from "react";

// Hình minh họa ở trang Tổng quan: một hồ sơ (chấm cam) đi từ gốc xuống lá.
// Chuyển động nằm hết trong animations.css.
const EDGES = [
  [130, 34, 65, 94],
  [130, 34, 195, 94],
  [65, 94, 32, 154],
  [65, 94, 98, 154],
];

const NODES = [
  { x: 130, y: 34, kind: "inner", order: 0 },
  { x: 65, y: 94, kind: "inner", order: 1 },
  { x: 195, y: 94, kind: "yes", order: 1 },
  { x: 32, y: 154, kind: "no", order: 2 },
  { x: 98, y: 154, kind: "yes", order: 2 },
];

export default function HeroTree() {
  return (
    <svg className="hero-tree" viewBox="0 0 230 180" aria-hidden="true">
      {EDGES.map(([x1, y1, x2, y2], i) => (
        <line key={i} className="hero-edge" x1={x1} y1={y1} x2={x2} y2={y2} pathLength="1" />
      ))}
      {NODES.map((n, i) => (
        <g key={i} className="tree-node" style={{ "--depth": n.order }}>
          <circle className={`hero-node ${n.kind}`} cx={n.x} cy={n.y} r="15" />
        </g>
      ))}
      <circle className="hero-dot" cx="130" cy="34" r="6" />
    </svg>
  );
}
