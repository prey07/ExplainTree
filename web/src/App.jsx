import React, { useState } from "react";
import TreeView from "./TreeView.jsx";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export default function App() {
  const [error, setError] = useState("");
  const [dataset, setDataset] = useState(null);
  const [target, setTarget] = useState("");
  const [criterion, setCriterion] = useState("id3");
  const [maxDepth, setMaxDepth] = useState("");
  const [minSamplesLeaf, setMinSamplesLeaf] = useState(1);
  const [treeData, setTreeData] = useState(null);
  const [pruneStats, setPruneStats] = useState(null);
  const [rules, setRules] = useState([]);
  const [formRow, setFormRow] = useState({});
  const [prediction, setPrediction] = useState(null);
  const [targetLabel, setTargetLabel] = useState("");
  const [cfResult, setCfResult] = useState(null);
  const [expandSignal, setExpandSignal] = useState({ open: true, seq: 0 });
  const [missingTokensInput, setMissingTokensInput] = useState("?,NA,na,N/A,null,None");
  const [valRatio, setValRatio] = useState(0.2);
  const [testRatio, setTestRatio] = useState(0.2);

  async function handleUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    const fd = new FormData();
    fd.append("file", file);
    if (missingTokensInput.trim()) {
      fd.append("missing_tokens", missingTokensInput.trim());
    }
    try {
      const res = await fetch(`${API_BASE}/datasets`, { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Không tải được CSV.");
      setDataset(data);
      const defaultTarget = data.columns[data.columns.length - 1];
      setTarget(defaultTarget);
      const initRow = {};
      data.columns.forEach((c) => {
        if (c !== defaultTarget) initRow[c] = "";
      });
      setFormRow(initRow);
      setTreeData(null);
      setPruneStats(null);
      setRules([]);
      setPrediction(null);
      setCfResult(null);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleBuildTree() {
    if (!dataset) return;
    setError("");
    try {
      const res = await fetch(`${API_BASE}/trees`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          dataset_id: dataset.dataset_id,
          target_column: target,
          criterion,
          max_depth: maxDepth === "" ? null : Number(maxDepth),
          min_samples_leaf: Number(minSamplesLeaf),
          val_ratio: Number(valRatio),
          test_ratio: Number(testRatio),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Không dựng được cây.");
      setTreeData(data);
      setPruneStats(null);
      setPrediction(null);
      setCfResult(null);
      const rulesRes = await fetch(`${API_BASE}/trees/${data.tree_id}/rules`);
      const rulesJson = await rulesRes.json();
      if (rulesRes.ok) setRules(rulesJson.rules || []);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handlePrune() {
    if (!treeData) return;
    setError("");
    try {
      const res = await fetch(`${API_BASE}/trees/${treeData.tree_id}/prune`, { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Không cắt tỉa được cây.");
      setPruneStats(data);
      setTreeData({
        ...treeData,
        tree: data.tree,
        nodes: data.nodes_after,
        leaves: data.leaves_after,
      });
      const rulesRes = await fetch(`${API_BASE}/trees/${treeData.tree_id}/rules`);
      const rulesJson = await rulesRes.json();
      if (rulesRes.ok) setRules(rulesJson.rules || []);
    } catch (err) {
      setError(err.message);
    }
  }

  function buildTypedRow() {
    const out = {};
    Object.entries(formRow).forEach(([k, v]) => {
      if (v === "") {
        out[k] = null;
      } else if (dataset?.column_types?.[k] === "numeric") {
        out[k] = Number(v);
      } else {
        out[k] = v;
      }
    });
    return out;
  }

  async function handlePredict() {
    if (!treeData) return;
    setError("");
    try {
      const res = await fetch(`${API_BASE}/trees/${treeData.tree_id}/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ row: buildTypedRow() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Không dự đoán được.");
      setPrediction(data);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleCounterfactual() {
    if (!treeData) return;
    setError("");
    try {
      const res = await fetch(`${API_BASE}/trees/${treeData.tree_id}/counterfactual`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          row: buildTypedRow(),
          target_label: targetLabel.trim() || null,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Không tìm được phản thực tế.");
      setCfResult(data);
    } catch (err) {
      setError(err.message);
    }
  }

  const featureCols = (dataset?.columns || []).filter((c) => c !== target);

  return (
    <div className="container">
      <header>
        <h1>ExplainTree</h1>
        <p>Hệ hỗ trợ quyết định bằng cây quyết định có giải thích (Đề tài 32)</p>
      </header>

      {error && <div className="alert-error">{error}</div>}

      <section className="card">
        <h2>1. Tải dữ liệu CSV</h2>
        <div className="controls">
          <label>
            Chọn tệp CSV
            <input type="file" accept=".csv" onChange={handleUpload} />
          </label>
          <label>
            Ký hiệu ô trống (cách nhau dấu phẩy)
            <input
              value={missingTokensInput}
              onChange={(e) => setMissingTokensInput(e.target.value)}
              placeholder="?,NA,N/A,null,None"
            />
          </label>
        </div>
        {dataset && (
          <p className="muted">
            Đã tải <strong>{dataset.row_count}</strong> dòng, <strong>{dataset.columns.length}</strong> cột.
          </p>
        )}
      </section>

      {dataset && (
        <section className="card">
          <h2>2. Cấu hình và dựng cây</h2>
          <div className="controls">
            <label>
              Cột mục tiêu
              <select value={target} onChange={(e) => setTarget(e.target.value)}>
                {dataset.columns.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </label>
            <label>
              Thuật toán
              <select value={criterion} onChange={(e) => setCriterion(e.target.value)}>
                <option value="id3">ID3 (độ lợi thông tin IG)</option>
                <option value="c45">C4.5 (tỷ số độ lợi GR)</option>
              </select>
            </label>
            <label>
              Độ sâu tối đa
              <input type="number" min="0" placeholder="Không giới hạn" value={maxDepth} onChange={(e) => setMaxDepth(e.target.value)} />
            </label>
            <label>
              Số mẫu tối thiểu ở lá
              <input type="number" min="1" value={minSamplesLeaf} onChange={(e) => setMinSamplesLeaf(e.target.value)} />
            </label>
            <label>
              Tỷ lệ kiểm định (REP)
              <input type="number" min="0.05" max="0.8" step="0.05" value={valRatio} onChange={(e) => setValRatio(e.target.value)} />
            </label>
            <label>
              Tỷ lệ kiểm tra
              <input type="number" min="0.05" max="0.8" step="0.05" value={testRatio} onChange={(e) => setTestRatio(e.target.value)} />
            </label>
          </div>
          <div className="btn-row">
            <button onClick={handleBuildTree} type="button">Dựng cây</button>
            {treeData && (
              <button className="secondary" onClick={handlePrune} type="button">
                Cắt tỉa giảm lỗi (REP)
              </button>
            )}
          </div>
        </section>
      )}

      {treeData && (
        <section className="card">
          <h2>3. Cây quyết định tương tác</h2>
          <div className="tree-toolbar">
            <p className="muted">
              Số nút: <strong>{treeData.nodes}</strong> | Số lá: <strong>{treeData.leaves}</strong> | Độ sâu: <strong>{treeData.depth}</strong> | Acc huấn luyện: <strong>{(treeData.train_accuracy * 100).toFixed(1)}%</strong> | Acc kiểm định: <strong>{(treeData.val_accuracy * 100).toFixed(1)}%</strong> | Acc kiểm tra: <strong>{(treeData.test_accuracy * 100).toFixed(1)}%</strong>
            </p>
            <div className="btn-row">
              <button
                className="secondary btn-sm"
                onClick={() => setExpandSignal((s) => ({ open: true, seq: s.seq + 1 }))}
                type="button"
              >
                Mở hết
              </button>
              <button
                className="secondary btn-sm"
                onClick={() => setExpandSignal((s) => ({ open: false, seq: s.seq + 1 }))}
                type="button"
              >
                Thu gọn
              </button>
            </div>
          </div>
          {pruneStats && (
            <div className="alert-info">
              Sau cắt tỉa: số nút {pruneStats.nodes_before} → <strong>{pruneStats.nodes_after}</strong>.
              Tập kiểm định: {(pruneStats.val_accuracy_before * 100).toFixed(1)}% → <strong>{(pruneStats.val_accuracy_after * 100).toFixed(1)}%</strong> |
              Tập kiểm tra: {(pruneStats.test_accuracy_before * 100).toFixed(1)}% → <strong>{(pruneStats.test_accuracy_after * 100).toFixed(1)}%</strong>.
            </div>
          )}
          <div className="tree-container">
            <TreeView
              node={treeData.tree}
              highlightPath={prediction ? prediction.path : null}
              isHighlighted={Boolean(prediction)}
              expandSignal={expandSignal}
            />
          </div>
        </section>
      )}

      {treeData && (
        <section className="card">
          <h2>4. Dự đoán, giải thích và phản thực tế</h2>
          <div className="controls">
            {featureCols.map((col) => (
              <label key={col}>
                {col} ({dataset.column_types[col]})
                <input
                  value={formRow[col] ?? ""}
                  onChange={(e) => setFormRow({ ...formRow, [col]: e.target.value })}
                  placeholder="Nhập giá trị"
                />
              </label>
            ))}
            <label>
              Nhãn mục tiêu phản thực tế (tùy chọn)
              <input value={targetLabel} onChange={(e) => setTargetLabel(e.target.value)} placeholder="Bỏ trống = bất kỳ nhãn khác" />
            </label>
          </div>
          <div className="btn-row">
            <button onClick={handlePredict} type="button">Dự đoán & Giải thích</button>
            <button className="secondary" onClick={handleCounterfactual} type="button">Tìm phản thực tế</button>
          </div>
          {prediction && (
            <div className="alert-info">
              <strong>Dự đoán:</strong> {prediction.label}<br />
              <strong>Quy tắc:</strong> {prediction.rule_text}
            </div>
          )}
          {cfResult && (
            <div className="alert-info">
              <strong>Phản thực tế:</strong> {cfResult.message}
            </div>
          )}
        </section>
      )}

      {rules.length > 0 && (
        <section className="card">
          <h2>5. Tập quy tắc toàn cây ({rules.length} quy tắc)</h2>
          <ul className="rules-list">
            {rules.map((r, i) => (
              <li key={i}>{r.rule_text}</li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
