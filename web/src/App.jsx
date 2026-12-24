import React, { useState } from "react";
import TreeView from "./TreeView.jsx";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

const MENU = [
  "Tổng quan",
  "Dữ liệu",
  "Huấn luyện",
  "Cây quyết định",
  "Cắt tỉa",
  "Dự đoán & giải thích",
  "Phản thực tế",
  "Đánh giá",
  "Công bằng",
];

const SAMPLE_CSV = [
  "thu_nhap,ty_le_no,lich_su,gioi_tinh,duyet",
  "12,45,Tot,Nam,Khong",
  "25,30,Tot,Nu,Co",
  "40,15,Xau,Nam,Co",
  "15,60,Xau,Nu,Khong",
  "32,20,Tot,Nam,Co",
  "18,55,Tot,Nu,Khong",
  "45,10,Tot,Nam,Co",
  "28,35,Xau,Nu,Khong",
  "38,18,Xau,Nam,Co",
  "22,40,Tot,Nu,Co",
  "10,65,Xau,Nam,Khong",
  "35,22,Tot,Nu,Co",
].join("\n");

const pct = (x) => `${(Number(x || 0) * 100).toFixed(1)}%`;

function formatApiError(status, detail) {
  if (status === 404) {
    return `${detail || "Không tìm thấy tài nguyên."} Có thể máy chủ vừa khởi động lại — vui lòng tải lại tệp CSV hoặc dựng lại cây.`;
  }
  return detail || `Yêu cầu thất bại (mã lỗi ${status}).`;
}

export default function App() {
  const [page, setPage] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dataset, setDataset] = useState(null);
  const [datasetName, setDatasetName] = useState("");
  const [missingTokens, setMissingTokens] = useState("?,NA,na,N/A,null,None");

  const [target, setTarget] = useState("");
  const [criterion, setCriterion] = useState("c45");
  const [maxDepth, setMaxDepth] = useState("5");
  const [minSamplesLeaf, setMinSamplesLeaf] = useState("1");
  const [valRatio, setValRatio] = useState("0.2");
  const [testRatio, setTestRatio] = useState("0.2");

  const [treeData, setTreeData] = useState(null);
  const [pruneStats, setPruneStats] = useState(null);
  const [usePruned, setUsePruned] = useState(false);
  const [rules, setRules] = useState([]);
  const [showRulesBox, setShowRulesBox] = useState(false);
  const [history, setHistory] = useState([]);

  const [formRow, setFormRow] = useState({});
  const [prediction, setPrediction] = useState(null);
  const [goalLabel, setGoalLabel] = useState("");
  const [cfResult, setCfResult] = useState(null);
  const [cvResult, setCvResult] = useState(null);

  const [sensCol, setSensCol] = useState("");
  const [posLabel, setPosLabel] = useState("");
  const [fairResult, setFairResult] = useState(null);

  async function apiFetch(path, options = {}) {
    setBusy(true);
    setError("");
    try {
      const res = await fetch(`${API_BASE}${path}`, options);
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(formatApiError(res.status, data.detail));
      }
      return data;
    } catch (err) {
      setError(err.message || "Không kết nối được tới máy chủ API.");
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function uploadBlob(fileObj, name) {
    const fd = new FormData();
    fd.append("file", fileObj);
    if (missingTokens.trim()) fd.append("missing_tokens", missingTokens.trim());
    const data = await apiFetch("/datasets", { method: "POST", body: fd });
    if (!data) return;

    const defaultTarget = data.columns[data.columns.length - 1];
    const initRow = {};
    const firstPreview = data.preview_rows?.[0] || {};
    data.columns.forEach((c) => {
      if (c !== defaultTarget) initRow[c] = firstPreview[c] ?? "";
    });

    setDataset(data);
    setDatasetName(name);
    setTarget(defaultTarget);
    setFormRow(initRow);
    setTreeData(null);
    setPruneStats(null);
    setUsePruned(false);
    setRules([]);
    setPrediction(null);
    setCfResult(null);
    setCvResult(null);
    setFairResult(null);
    const catCols = data.columns.filter((c) => c !== defaultTarget && data.column_types[c] === "categorical");
    setSensCol(catCols[0] || "");
  }

  async function handleFileChange(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    await uploadBlob(file, file.name);
  }

  async function handleLoadSample() {
    const blob = new File([SAMPLE_CSV], "du_lieu_vay_mau.csv", { type: "text/csv" });
    await uploadBlob(blob, "du_lieu_vay_mau.csv (mẫu)");
  }

  async function handleTrain() {
    if (!dataset) return;
    const data = await apiFetch("/trees", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        dataset_id: dataset.dataset_id,
        target_column: target,
        criterion,
        max_depth: maxDepth === "" ? null : Number(maxDepth),
        min_samples_leaf: Number(minSamplesLeaf) || 1,
        val_ratio: Number(valRatio) || 0.2,
        test_ratio: Number(testRatio) || 0.2,
      }),
    });
    if (!data) return;

    setTreeData(data);
    setPruneStats(null);
    setUsePruned(false);
    setPrediction(null);
    setCfResult(null);
    setFairResult(null);
    const lbls = data.labels || [];
    setGoalLabel(lbls[0] || "");
    setPosLabel(lbls[0] || "");
    setHistory((prev) => [
      [criterion.toUpperCase(), maxDepth || "Không giới hạn", minSamplesLeaf, pct(data.test_accuracy)],
      ...prev.slice(0, 7),
    ]);

    const rulesRes = await apiFetch(`/trees/${data.tree_id}/rules`);
    if (rulesRes) setRules(rulesRes.rules || []);
  }

  async function handlePrune() {
    if (!treeData) return;
    const data = await apiFetch(`/trees/${treeData.tree_id}/prune`, { method: "POST" });
    if (!data) return;
    setPruneStats(data);
    setUsePruned(true);
    const rulesRes = await apiFetch(`/trees/${treeData.tree_id}/rules`);
    if (rulesRes) setRules(rulesRes.rules || []);
  }

  function buildTypedRow() {
    const out = {};
    const cols = (dataset?.columns || []).filter((c) => c !== target);
    for (const c of cols) {
      const raw = formRow[c] ?? "";
      if (raw === "") {
        out[c] = null;
      } else if (dataset.column_types[c] === "numeric") {
        const num = Number(raw);
        if (Number.isNaN(num)) {
          setError(`Giá trị '${raw}' ở cột '${c}' phải là số hợp lệ.`);
          return null;
        }
        out[c] = num;
      } else {
        out[c] = raw;
      }
    }
    return out;
  }

  async function handlePredict() {
    if (!treeData) return;
    const row = buildTypedRow();
    if (!row) return;
    const data = await apiFetch(`/trees/${treeData.tree_id}/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ row }),
    });
    if (data) setPrediction(data);
  }

  async function handleCounterfactual() {
    if (!treeData) return;
    const row = buildTypedRow();
    if (!row) return;
    const data = await apiFetch(`/trees/${treeData.tree_id}/counterfactual`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ row, target_label: goalLabel || null }),
    });
    if (data) setCfResult(data);
  }

  async function handleCrossValidate() {
    if (!dataset) return;
    const data = await apiFetch(`/datasets/${dataset.dataset_id}/cross-validate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        target_column: target,
        criterion,
        max_depth: maxDepth === "" ? null : Number(maxDepth),
        min_samples_leaf: Number(minSamplesLeaf) || 1,
        k: 10,
      }),
    });
    if (data) setCvResult(data);
  }

  async function handleFairness() {
    if (!treeData || !sensCol) return;
    const data = await apiFetch(`/trees/${treeData.tree_id}/fairness`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        sensitive_feature: sensCol,
        positive_label: posLabel,
        min_group_size: 30,
      }),
    });
    if (data) setFairResult(data);
  }

  const activeTree = usePruned && pruneStats ? pruneStats.tree : treeData?.tree;
  const activeNodes = usePruned && pruneStats ? pruneStats.nodes_after : treeData?.nodes;
  const activeLeaves = usePruned && pruneStats ? pruneStats.leaves_after : treeData?.leaves;
  const activeTestAcc = usePruned && pruneStats ? pruneStats.test_accuracy_after : treeData?.test_accuracy;
  const featureCols = (dataset?.columns || []).filter((c) => c !== target);
  const catCols = featureCols.filter((c) => dataset?.column_types?.[c] === "categorical");

  const renderNeedModel = () => (
    <div className="card">
      <h3>Chưa có mô hình</h3>
      <p>Hãy tải dữ liệu CSV (hoặc nạp dữ liệu mẫu) rồi bấm Huấn luyện mô hình.</p>
      <button onClick={() => setPage(dataset ? 2 : 1)} type="button">
        {dataset ? "Đi tới Huấn luyện" : "Đi tới Tải dữ liệu"}
      </button>
    </div>
  );

  const renderRecordInputs = () => (
    <div className="row">
      {featureCols.map((col) => {
        const isNum = dataset.column_types[col] === "numeric";
        const choices = dataset.distinct_values?.[col] || [];
        return (
          <label key={col}>
            {col} ({isNum ? "số" : "rời rạc"})
            {!isNum && choices.length > 0 ? (
              <select
                value={formRow[col] ?? ""}
                onChange={(e) => setFormRow({ ...formRow, [col]: e.target.value })}
              >
                {choices.map((v) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            ) : (
              <input
                type={isNum ? "number" : "text"}
                value={formRow[col] ?? ""}
                onChange={(e) => setFormRow({ ...formRow, [col]: e.target.value })}
              />
            )}
          </label>
        );
      })}
    </div>
  );

  return (
    <div className="layout">
      <nav>
        <h1>ExplainTree</h1>
        {MENU.map((name, idx) => (
          <button
            key={name}
            className={page === idx ? "on" : ""}
            onClick={() => setPage(idx)}
            type="button"
          >
            {name}
          </button>
        ))}
      </nav>

      <main>
        <header>
          <b>Hệ hỗ trợ quyết định có giải thích (API FastAPI)</b>
          <span>
            {datasetName || "Chưa có dữ liệu"} · {criterion.toUpperCase()} ·{" "}
            {treeData ? "Đã huấn luyện" : "Chưa huấn luyện"}
          </span>
        </header>

        <h2>{MENU[page]}</h2>

        {error && (
          <div className="card alert-error" role="alert">
            {error}
          </div>
        )}

        {page === 0 && (
          <div>
            <div className="row">
              <div className="card stat">Số mẫu<b>{dataset ? dataset.row_count : "–"}</b></div>
              <div className="card stat">Thuộc tính<b>{dataset ? featureCols.length : "–"}</b></div>
              <div className="card stat">Số lớp<b>{treeData ? (treeData.labels || []).length : "–"}</b></div>
              <div className="card stat">Thuật toán<b>{criterion.toUpperCase()}</b></div>
              <div className="card stat">Acc (test)<b>{treeData ? pct(activeTestAcc) : "–"}</b></div>
              <div className="card stat">
                Nút / lá / sâu<b>{treeData ? `${activeNodes} / ${activeLeaves} / ${treeData.depth}` : "–"}</b>
              </div>
            </div>
            {!dataset && (
              <div className="card">
                <h3>Bắt đầu nhanh</h3>
                <p>Chưa có tệp CSV nào được tải lên máy chủ.</p>
                <button onClick={handleLoadSample} type="button">Nạp dữ liệu vay mẫu</button>
              </div>
            )}
            <div className="card">
              <h3>Mô hình gần đây</h3>
              {history.length === 0 ? (
                <p style={{ color: "var(--mute)" }}>Chưa có lần huấn luyện nào.</p>
              ) : (
                <table>
                  <thead>
                    <tr><th>Thuật toán</th><th>Sâu tối đa</th><th>Mẫu/lá</th><th>Acc (test)</th></tr>
                  </thead>
                  <tbody>
                    {history.map((h, i) => (
                      <tr key={i}>{h.map((cell, j) => <td key={j}>{cell}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        )}

        {page === 1 && (
          <div>
            <div className="card">
              <h3>Tải CSV lên máy chủ</h3>
              <div className="row">
                <label>
                  Chọn tệp CSV
                  <input type="file" accept=".csv" onChange={handleFileChange} />
                </label>
                <label>
                  Ký hiệu ô trống (phân tách bằng dấu phẩy)
                  <input value={missingTokens} onChange={(e) => setMissingTokens(e.target.value)} />
                </label>
                <button className="secondary" onClick={handleLoadSample} type="button">
                  Nạp dữ liệu mẫu
                </button>
              </div>
              {dataset && <p>Đang dùng: <b>{datasetName}</b> ({dataset.row_count} dòng)</p>}
            </div>

            {dataset && (
              <div className="card">
                <h3>Cột mục tiêu và thuộc tính</h3>
                <label>
                  Cột mục tiêu
                  <select value={target} onChange={(e) => { setTarget(e.target.value); setTreeData(null); }}>
                    {dataset.columns.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                </label>
                <table>
                  <thead><tr><th>Cột</th><th>Kiểu</th><th>Ô thiếu</th></tr></thead>
                  <tbody>
                    {dataset.columns.map((c) => (
                      <tr key={c}>
                        <td>{c}</td>
                        <td>{dataset.column_types[c] === "numeric" ? "Liên tục" : "Rời rạc"}</td>
                        <td>{dataset.missing_counts[c] ?? 0}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {dataset?.preview_rows?.length > 0 && (
              <div className="card">
                <h3>Xem trước 8 dòng đầu</h3>
                <table>
                  <thead><tr>{dataset.columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
                  <tbody>
                    {dataset.preview_rows.map((r, i) => (
                      <tr key={i}>{dataset.columns.map((c) => <td key={c}>{r[c] ?? ""}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {page === 2 && (
          <div className="card">
            <h3>Cấu hình huấn luyện (chia 3 tập: huấn luyện · kiểm định · kiểm tra)</h3>
            {!dataset ? (
              <p>Vui lòng tải CSV ở mục Dữ liệu trước.</p>
            ) : (
              <div>
                <div className="row">
                  <label>
                    Thuật toán
                    <select value={criterion} onChange={(e) => setCriterion(e.target.value)}>
                      <option value="id3">ID3 (IG)</option>
                      <option value="c45">C4.5 (GR)</option>
                    </select>
                  </label>
                  <label>
                    Độ sâu tối đa
                    <input type="number" min="0" value={maxDepth} onChange={(e) => setMaxDepth(e.target.value)} />
                  </label>
                  <label>
                    Mẫu tối thiểu ở lá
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
                  <button onClick={handleTrain} type="button">Huấn luyện mô hình</button>
                </div>
                {treeData && (
                  <p>
                    Kết quả: Acc huấn luyện <b>{pct(treeData.train_accuracy)}</b> · Acc kiểm định{" "}
                    <b>{pct(treeData.val_accuracy)}</b> · Acc kiểm tra <b>{pct(treeData.test_accuracy)}</b>.
                  </p>
                )}
              </div>
            )}
          </div>
        )}

        {page === 3 && (!treeData ? renderNeedModel() : (
          <div className="card">
            <h3>{usePruned ? "Cây đã cắt tỉa" : "Cây đầy đủ"}</h3>
            <TreeView node={activeTree} highlightPath={prediction?.path || null} />
          </div>
        ))}

        {page === 4 && (!treeData ? renderNeedModel() : (
          <div className="card">
            <h3>Cắt tỉa giảm lỗi (REP trên tập kiểm định riêng)</h3>
            <button onClick={handlePrune} type="button">Chạy cắt tỉa giảm lỗi</button>
            {pruneStats && (
              <div style={{ marginTop: 16 }}>
                <table>
                  <thead>
                    <tr><th>Cây</th><th>Số nút</th><th>Số lá</th><th>Acc kiểm định</th><th>Acc kiểm tra</th></tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Trước cắt tỉa</td>
                      <td>{pruneStats.nodes_before}</td>
                      <td>{pruneStats.leaves_before}</td>
                      <td>{pct(pruneStats.val_accuracy_before)}</td>
                      <td>{pct(pruneStats.test_accuracy_before)}</td>
                    </tr>
                    <tr>
                      <td>Sau cắt tỉa</td>
                      <td>{pruneStats.nodes_after}</td>
                      <td>{pruneStats.leaves_after}</td>
                      <td>{pct(pruneStats.val_accuracy_after)}</td>
                      <td>{pct(pruneStats.test_accuracy_after)}</td>
                    </tr>
                  </tbody>
                </table>
                <div className="row" style={{ marginTop: 12 }}>
                  <button className={usePruned ? "secondary" : ""} onClick={() => setUsePruned(false)} type="button">
                    Xem cây đầy đủ
                  </button>
                  <button className={usePruned ? "" : "secondary"} onClick={() => setUsePruned(true)} type="button">
                    Xem cây đã tỉa
                  </button>
                </div>
              </div>
            )}
          </div>
        ))}

        {page === 5 && (!treeData ? renderNeedModel() : (
          <div>
            <div className="card">
              <h3>Hồ sơ mới</h3>
              {renderRecordInputs()}
              <button onClick={handlePredict} type="button">Dự đoán & Giải thích</button>
              {prediction && (
                <div style={{ marginTop: 14 }}>
                  <h3>{target} = {prediction.label}</h3>
                  <ol>
                    {prediction.path.map((c, i) => (
                      <li key={i}>{c.feature} {c.operator} {c.value}</li>
                    ))}
                  </ol>
                  <p><b>{prediction.rule_text}</b></p>
                </div>
              )}
            </div>
            <div className="card">
              <h3>Tập quy tắc toàn cây ({rules.length} quy tắc)</h3>
              <ol>{rules.map((r, i) => <li key={i}>{r.rule_text}</li>)}</ol>
              <button className="secondary" onClick={() => setShowRulesBox(!showRulesBox)} type="button">
                {showRulesBox ? "Ẩn khung sao chép" : "Hiện quy tắc để sao chép"}
              </button>
              {showRulesBox && (
                <textarea
                  readOnly
                  rows={8}
                  style={{ width: "100%", marginTop: 10 }}
                  value={rules.map((r) => r.rule_text).join("\n")}
                />
              )}
            </div>
          </div>
        ))}

        {page === 6 && (!treeData ? renderNeedModel() : (
          <div className="card">
            <h3>Tìm phản thực tế tối tiểu</h3>
            {renderRecordInputs()}
            <div className="row">
              <label>
                Kết quả mong muốn
                <select value={goalLabel} onChange={(e) => setGoalLabel(e.target.value)}>
                  {(treeData.labels || []).map((lbl) => <option key={lbl} value={lbl}>{lbl}</option>)}
                </select>
              </label>
              <button onClick={handleCounterfactual} type="button">Tìm thay đổi ít nhất</button>
            </div>
            {cfResult && (
              <div style={{ marginTop: 14 }}>
                <p><b>{cfResult.message}</b></p>
                {cfResult.changes?.length > 0 && (
                  <table>
                    <thead><tr><th>Thuộc tính</th><th>Hiện tại</th><th>Đổi thành</th></tr></thead>
                    <tbody>
                      {cfResult.changes.map((c, i) => (
                        <tr key={i}>
                          <td>{c.feature}</td>
                          <td>{String(c.old_value ?? "")}</td>
                          <td>{c.operator} {c.new_value}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            )}
          </div>
        ))}

        {page === 7 && (!dataset ? renderNeedModel() : (
          <div>
            <div className="card">
              <h3>Kiểm chứng chéo 10 lần (gọi backend Python)</h3>
              <button onClick={handleCrossValidate} type="button">Chạy đánh giá 10-fold CV</button>
              {cvResult && (
                <div style={{ marginTop: 14 }}>
                  <table>
                    <thead><tr><th>Accuracy</th><th>F1-macro</th><th>F1-weighted</th></tr></thead>
                    <tbody>
                      <tr>
                        <td>{pct(cvResult.mean_accuracy)}</td>
                        <td>{pct(cvResult.mean_f1_macro)}</td>
                        <td>{pct(cvResult.mean_f1_weighted)}</td>
                      </tr>
                    </tbody>
                  </table>
                  <div style={{ marginTop: 12 }}>
                    Accuracy: {pct(cvResult.mean_accuracy)}
                    <div className="bar" style={{ width: `${cvResult.mean_accuracy * 100}%` }} />
                    F1-macro: {pct(cvResult.mean_f1_macro)}
                    <div className="bar" style={{ width: `${cvResult.mean_f1_macro * 100}%` }} />
                    F1-weighted: {pct(cvResult.mean_f1_weighted)}
                    <div className="bar" style={{ width: `${cvResult.mean_f1_weighted * 100}%` }} />
                  </div>
                </div>
              )}
            </div>
            <div className="card">
              <h3>Giới hạn mô hình</h3>
              <p>Mô hình học lại thiên lệch có trong dữ liệu. Kết quả chỉ hỗ trợ, không thay thế quyết định của chuyên gia.</p>
            </div>
          </div>
        ))}

        {page === 8 && (!treeData ? renderNeedModel() : (
          <div className="card">
            <h3>Kiểm tra công bằng theo nhóm (tập kiểm tra)</h3>
            {catCols.length === 0 ? (
              <p>Không có cột rời rạc để chia nhóm kiểm toán.</p>
            ) : (
              <div>
                <div className="row">
                  <label>
                    Thuộc tính nhạy cảm
                    <select value={sensCol} onChange={(e) => setSensCol(e.target.value)}>
                      {catCols.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </label>
                  <label>
                    Lớp dương
                    <select value={posLabel} onChange={(e) => setPosLabel(e.target.value)}>
                      {(treeData.labels || []).map((lbl) => <option key={lbl} value={lbl}>{lbl}</option>)}
                    </select>
                  </label>
                  <button onClick={handleFairness} type="button">Kiểm tra công bằng</button>
                </div>
                {fairResult && (
                  <div style={{ marginTop: 14 }}>
                    <p>
                      Chênh lệch tỷ lệ dương (chỉ tính nhóm ≥ {fairResult.min_group_size} mẫu):{" "}
                      <b>{pct(fairResult.demographic_parity_diff)}</b>
                    </p>
                    <table>
                      <thead>
                        <tr><th>Nhóm</th><th>Số mẫu</th><th>Tỷ lệ dương</th><th>KTC Wilson 95%</th><th>Đủ mẫu</th></tr>
                      </thead>
                      <tbody>
                        {Object.keys(fairResult.group_counts).map((g) => (
                          <tr key={g}>
                            <td>{g}</td>
                            <td>{fairResult.group_counts[g]}</td>
                            <td>{pct(fairResult.positive_rates[g])}</td>
                            <td>
                              {pct(fairResult.wilson_ci[g][0])} – {pct(fairResult.wilson_ci[g][1])}
                            </td>
                            <td>{fairResult.sufficient_sample[g] ? "Có" : "Không đủ mẫu"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </main>

      {busy && <div className="busy-toast" role="status">Đang xử lý, vui lòng đợi…</div>}
    </div>
  );
}
