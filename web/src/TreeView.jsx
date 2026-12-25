import React, { useEffect, useMemo, useRef, useState } from "react";

function layoutTree(root, highlightPath) {
  const nodes = [];
  const edges = [];
  let leafX = 0;
  let maxDepth = 0;

  function place(node, depth, onPath) {
    maxDepth = Math.max(maxDepth, depth);
    const y = 34 + depth * 92;
    let x = 0;
    const step = onPath && highlightPath && depth < highlightPath.length ? highlightPath[depth] : null;
    const activeKey =
      step && step.feature === node.feature
        ? node.kind === "numeric"
          ? step.operator
          : step.value
        : null;

    if (!node.is_leaf && node.children) {
      const entries = Object.entries(node.children);
      const childPositions = entries.map(([edgeKey, child]) => {
        const childHighlighted = Boolean(activeKey !== null && edgeKey === activeKey);
        const cx = place(child, depth + 1, childHighlighted);
        return { edgeKey, cx, childHighlighted };
      });
      x = (childPositions[0].cx + childPositions[childPositions.length - 1].cx) / 2;
      childPositions.forEach(({ edgeKey, cx, childHighlighted }) => {
        const edgeText =
          node.kind === "numeric" ? `${edgeKey} ${Number(node.threshold)}` : edgeKey;
        edges.push({
          x1: x,
          y1: y + 18,
          x2: cx,
          y2: y + 74,
          label: edgeText,
          highlighted: childHighlighted,
          depth,
        });
      });
    } else {
      x = 80 + 145 * leafX;
      leafX += 1;
    }

    nodes.push({ node, x, y, onPath, depth });
    return x;
  }

  place(root, 0, Boolean(highlightPath));
  const width = Math.max(leafX * 145 + 30, 320);
  const height = maxDepth * 92 + 76;
  const rootX = nodes[nodes.length - 1].x; // Gốc được thêm sau cùng, khi đã biết vị trí các con.
  return { nodes, edges, width, height, rootX };
}

export default function TreeView({ node, highlightPath = null }) {
  const [zoom, setZoom] = useState(100);
  const [selected, setSelected] = useState(null);

  const layout = useMemo(
    () => (node ? layoutTree(node, highlightPath) : null),
    [node, highlightPath]
  );

  // Cây rộng hơn khung thì gốc nằm ngoài tầm nhìn, nên cuộn tới gốc mỗi khi mở một cây.
  const scrollRef = useRef(null);
  useEffect(() => {
    const box = scrollRef.current;
    if (!box || !layout) return;
    box.scrollLeft = (layout.rootX * zoom) / 100 - box.clientWidth / 2;
    box.scrollTop = 0;
  }, [node]);

  if (!layout) return null;

  const selectedCounts = selected
    ? Object.entries(selected.class_counts || {})
        .map(([k, v]) => `${k}: ${v}`)
        .join(", ")
    : "";

  return (
    <div>
      <div className="row" style={{ alignItems: "center", marginBottom: 10 }}>
        <label style={{ margin: 0 }}>
          Thu phóng ({zoom}%)
          <input
            type="range"
            min="50"
            max="160"
            value={zoom}
            onChange={(e) => setZoom(Number(e.target.value))}
          />
        </label>
        <span style={{ color: "var(--mute)" }}>
          {selected
            ? selected.is_leaf
              ? `Lá: ${selected.label} · Phân bố: ${selectedCounts}`
              : `${selected.feature} (${selected.kind === "numeric" ? `ngưỡng ${Number(selected.threshold)}` : "rời rạc"}) · Phân bố: ${selectedCounts}`
            : "Bấm vào một nút trên cây để xem thống kê chi tiết."}
        </span>
      </div>

      <div className="tree-scroll" ref={scrollRef}>
        <svg
          width={(layout.width * zoom) / 100}
          viewBox={`0 0 ${layout.width} ${layout.height}`}
        >
          {layout.edges.map((e, idx) => (
            <g key={idx}>
              <line
                className="tree-edge"
                style={{ "--depth": e.depth }}
                pathLength="1"
                x1={e.x1}
                y1={e.y1}
                x2={e.x2}
                y2={e.y2}
                stroke={e.highlighted ? "#f59e0b" : "#9bbbbb"}
                strokeWidth={e.highlighted ? 3 : 1.6}
              />
              {e.highlighted && (
                <line className="tree-flow" x1={e.x1} y1={e.y1} x2={e.x2} y2={e.y2} />
              )}
              <text
                className="tree-label"
                style={{ "--depth": e.depth }}
                x={(e.x1 + e.x2) / 2}
                y={(e.y1 + e.y2) / 2}
                textAnchor="middle"
              >
                {e.label}
              </text>
            </g>
          ))}

          {layout.nodes.map((item, idx) => {
            const { node: n, x, y, onPath, depth } = item;
            const fill = onPath ? "#fef3c7" : n.is_leaf ? "#d5f0dd" : "#dbeafe";
            const stroke = onPath ? "#f59e0b" : n.is_leaf ? "#16a34a" : "#3b82f6";
            const text = n.is_leaf ? String(n.label) : `${n.feature}?`;
            return (
              <g
                key={idx}
                className={selected === n ? "tree-node selected" : "tree-node"}
                onClick={() => setSelected(n)}
                style={{ cursor: "pointer", "--depth": depth }}
              >
                <rect
                  x={x - 62}
                  y={y - 18}
                  width="124"
                  height="36"
                  rx="9"
                  fill={fill}
                  stroke={stroke}
                  strokeWidth={onPath ? 2.5 : 1.2}
                />
                <text x={x} y={y + 4} textAnchor="middle">
                  {text.length > 16 ? `${text.slice(0, 15)}…` : text}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
