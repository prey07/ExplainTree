import React, { useState } from "react";
import HeroTree from "./HeroTree.jsx";
import TreeView from "./TreeView.jsx";
import { makeSampleCsv } from "./sampleData.js";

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

const CRITERION_NAMES = { id3: "ID3", c45: "C4.5" };

const pct = (x) => `${(Number(x || 0) * 100).toFixed(1)}%`;

function formatApiError(status, rawDetail) {
  const detail = typeof rawDetail === "string" ? rawDetail : "";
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
  const [excluded, setExcluded] = useState([]);
  const [colTypes, setColTypes] = useState({});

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
      const offline = err instanceof TypeError;
      setError(offline ? "Không kết nối được tới máy chủ API." : err.message);
      return null;
    } finally {
      setBusy(false);
    }
  }

  // Kết quả cũ không còn đúng khi đổi dữ liệu, cột mục tiêu, cột loại trừ hoặc kiểu cột.
  function resetModel() {
    setTreeData(null);
    setPruneStats(null);
    setUsePruned(false);
    setRules([]);
    setPrediction(null);
    setCfResult(null);
    setCvResult(null);
    setFairResult(null);
  }

  function makeInitialRow(data, targetCol) {
    const firstRow = data.preview_rows?.[0] || {};
    const row = {};
    data.columns.forEach((c) => {
      if (c !== targetCol) row[c] = firstRow[c] ?? "";
    });
    return row;
  }

  function firstCategorical(types, targetCol) {
    return Object.keys(types).find((c) => c !== targetCol && types[c] === "categorical") || "";
  }

  function handleTargetChange(newTarget) {
    setTarget(newTarget);
    setExcluded([]);
    setFormRow(makeInitialRow(dataset, newTarget));
    setSensCol(firstCategorical(colTypes, newTarget));
    resetModel();
  }

  function toggleExcluded(col) {
    setExcluded(excluded.includes(col) ? excluded.filter((c) => c !== col) : [...excluded, col]);
    resetModel();
  }

  function handleTypeChange(col, newType) {
    const newTypes = { ...colTypes, [col]: newType };
    setColTypes(newTypes);
    // Giá trị đang gõ có thể không nằm trong danh sách chọn của kiểu mới.
    setFormRow({ ...formRow, [col]: dataset.preview_rows?.[0]?.[col] ?? "" });
    if (newTypes[sensCol] !== "categorical") setSensCol(firstCategorical(newTypes, target));
    resetModel();
  }

  // Chỉ gửi những cột người dùng đã đổi so với kiểu hệ thống tự nhận.
  function changedTypes() {
    return Object.fromEntries(
      Object.entries(colTypes).filter(([c, t]) => c !== target && t !== dataset.column_types[c])
    );
  }

  async function uploadBlob(fileObj, name) {
    const fd = new FormData();
    fd.append("file", fileObj);
    if (missingTokens.trim()) fd.append("missing_tokens", missingTokens.trim());
    const data = await apiFetch("/datasets", { method: "POST", body: fd });
    if (!data) return;

    const defaultTarget = data.columns[data.columns.length - 1];
    setDataset(data);
    setDatasetName(name);
    setTarget(defaultTarget);
    setExcluded([]);
    setColTypes(data.column_types);
    setFormRow(makeInitialRow(data, defaultTarget));
    setSensCol(firstCategorical(data.column_types, defaultTarget));
    resetModel();
  }

  async function handleFileChange(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    await uploadBlob(file, file.name);
  }

  async function handleLoadSample() {
    const blob = new File([makeSampleCsv()], "du_lieu_vay_mau.csv", { type: "text/csv" });
    await uploadBlob(blob, "du_lieu_vay_mau.csv (mẫu giả lập)");
  }

  // Báo lỗi thay vì lặng lẽ thay bằng số mặc định, để người dùng biết cây được dựng với tham số nào.
  function findConfigError() {
    if (maxDepth !== "" && !(Number(maxDepth) >= 0)) {
      return "Độ sâu tối đa phải lớn hơn hoặc bằng 0 (để trống nếu không giới hạn).";
    }
    if (!(Number(minSamplesLeaf) >= 1)) {
      return "Số mẫu tối thiểu ở lá phải lớn hơn hoặc bằng 1.";
    }
    return "";
  }

  function findRatioError() {
    const val = Number(valRatio);
    const test = Number(testRatio);
    if (!(val > 0) || !(test > 0) || val + test >= 1) {
      return "Tỷ lệ kiểm định và tỷ lệ kiểm tra phải lớn hơn 0 và có tổng nhỏ hơn 1.";
    }
    return "";
  }

  async function handleTrain() {
    if (!dataset) return;
    const problem = findConfigError() || findRatioError();
    if (problem) {
      setError(problem);
      return;
    }
    const data = await apiFetch("/trees", {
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
        excluded_features: excluded,
        column_types: changedTypes(),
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
      [CRITERION_NAMES[criterion], maxDepth || "Không giới hạn", minSamplesLeaf, pct(data.test_accuracy)],
      ...prev.slice(0, 7),
    ]);

    await loadRules(data.tree_id, "full");
  }

  async function handlePrune() {
    if (!treeData) return;
    const data = await apiFetch(`/trees/${treeData.tree_id}/prune`, { method: "POST" });
    if (!data) return;
    setPruneStats(data);
    await showVersion(true);
  }

  async function loadRules(treeId, version) {
    const res = await apiFetch(`/trees/${treeId}/rules?version=${version}`);
    if (res) setRules(res.rules || []);
  }

  // Đổi cây đang xem thì mọi kết quả phải tính lại trên đúng cây đó.
  async function showVersion(pruned) {
    setUsePruned(pruned);
    setPrediction(null);
    setCfResult(null);
    setFairResult(null);
    await loadRules(treeData.tree_id, pruned ? "pruned" : "full");
  }

  function buildTypedRow() {
    const out = {};
    for (const c of featureCols) {
      const raw = formRow[c] ?? "";
      if (raw === "") {
        out[c] = null;
      } else if (colTypes[c] === "numeric") {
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
    const data = await apiFetch(`/trees/${treeData.tree_id}/predict?version=${version}`, {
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
    const data = await apiFetch(`/trees/${treeData.tree_id}/counterfactual?version=${version}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ row, target_label: goalLabel || null }),
    });
    if (data) setCfResult(data);
  }

  async function handleCrossValidate() {
    if (!dataset) return;
    const problem = findConfigError();
    if (problem) {
      setError(problem);
      return;
    }
    const data = await apiFetch(`/datasets/${dataset.dataset_id}/cross-validate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        target_column: target,
        criterion,
        max_depth: maxDepth === "" ? null : Number(maxDepth),
        min_samples_leaf: Number(minSamplesLeaf),
        k: 10,
        excluded_features: excluded,
        column_types: changedTypes(),
      }),
    });
    if (data) setCvResult(data);
  }

  async function handleFairness() {
    if (!treeData || !sensCol) return;
    const data = await apiFetch(`/trees/${treeData.tree_id}/fairness?version=${version}`, {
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

  const version = usePruned ? "pruned" : "full";
  // Đã có cây thì hiện thuật toán của chính cây đó, không phải ô đang chọn cho lần huấn luyện sau.
  const shownCriterion = CRITERION_NAMES[treeData?.criterion || criterion];
  const activeDepth = usePruned && pruneStats ? pruneStats.depth_after : treeData?.depth;
  const activeTree = usePruned && pruneStats ? pruneStats.tree : treeData?.tree;
  const activeNodes = usePruned && pruneStats ? pruneStats.nodes_after : treeData?.nodes;
  const activeLeaves = usePruned && pruneStats ? pruneStats.leaves_after : treeData?.leaves;
  const activeTestAcc = usePruned && pruneStats ? pruneStats.test_accuracy_after : treeData?.test_accuracy;
  const allFeatures = (dataset?.columns || []).filter((c) => c !== target);
  const featureCols = allFeatures.filter((c) => !excluded.includes(c));
  const catCols = allFeatures.filter((c) => colTypes[c] === "categorical");

  const renderNeedModel = () => (
    <div className="card">
      <h3>Chưa có mô hình</h3>
      <p>Hãy tải dữ liệu CSV (hoặc nạp dữ liệu mẫu) rồi bấm Huấn luyện mô hình.</p>
      <button onClick={() => setPage(dataset ? 2 : 1)} type="button">
        {dataset ? "Đi tới Huấn luyện" : "Đi tới Tải dữ liệu"}
      </button>
    </div>
  );

  // Nói rõ những chỗ kết quả không dựa hoàn toàn trên hồ sơ người dùng nhập.
  const renderNotices = (result) => {
    const filled = Object.entries(result.filled_values || {});
    return (
      <>
        {filled.length > 0 && (
          <p className="note" role="note">
            Ô để trống được điền bằng giá trị phổ biến của tập huấn luyện:{" "}
            {filled.map(([k, v]) => `${k} = ${v}`).join(", ")}.
          </p>
        )}
        {result.fallback_used && (
          <p className="note" role="note">
            Hồ sơ có giá trị mà cây chưa gặp khi học ở nút này, nên kết quả là nhãn đa số
            của nút. Hãy xem đây là dự đoán kém chắc chắn.
          </p>
        )}
      </>
    );
  };

  const renderRecordInputs = () => (
    <div className="row">
      {featureCols.map((col) => {
        const isNum = colTypes[col] === "numeric";
        const choices = dataset.distinct_values?.[col] || [];
        return (
          <label key={col}>
            {col} ({isNum ? "số" : "rời rạc"})
            {!isNum && choices.length > 0 ? (
              <select
                value={formRow[col] ?? ""}
                onChange={(e) => setFormRow({ ...formRow, [col]: e.target.value })}
              >
                <option value="">(để trống)</option>
                {choices.map((v) => (
                  <option key={v} value={v}>{v}</option>
                ))}
              </select>
            ) : (
              <input
                type={isNum ? "number" : "text"}
                step="any"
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
            {datasetName || "Chưa có dữ liệu"} · {shownCriterion} ·{" "}
            {treeData ? "Đã huấn luyện" : "Chưa huấn luyện"}
          </span>
        </header>

        <h2 key={page}>{MENU[page]}</h2>

        {error && (
          <div className="card alert-error" role="alert">
            {error}
          </div>
        )}

        {/* Khóa mọi nút và ô nhập khi đang chờ máy chủ, để không gửi trùng yêu cầu.
            Đổi key theo trang để hoạt họa chuyển trang chạy lại. */}
        <fieldset key={`page-${page}`} className="page-body" disabled={busy}>
        {page === 0 && (
          <div>
            <div className="row">
              <div className="card stat">Số mẫu<b>{dataset ? dataset.row_count : "–"}</b></div>
              <div className="card stat">Thuộc tính<b>{dataset ? featureCols.length : "–"}</b></div>
              <div className="card stat">Số lớp<b>{treeData ? (treeData.labels || []).length : "–"}</b></div>
              <div className="card stat">Thuật toán<b>{shownCriterion}</b></div>
              <div className="card stat">Acc (test)<b>{treeData ? pct(activeTestAcc) : "–"}</b></div>
              <div className="card stat">
                Nút / lá / sâu<b>{treeData ? `${activeNodes} / ${activeLeaves} / ${activeDepth}` : "–"}</b>
              </div>
            </div>
            {!dataset && (
              <div className="card hero">
                <HeroTree />
                <div>
                  <h3>Bắt đầu nhanh</h3>
                  <p>Chưa có tệp CSV nào được tải lên máy chủ.</p>
                  <button onClick={handleLoadSample} type="button">Nạp dữ liệu vay mẫu</button>
                </div>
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
                  <select value={target} onChange={(e) => handleTargetChange(e.target.value)}>
                    {dataset.columns.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                </label>
                <table>
                  <thead><tr><th>Cột</th><th>Kiểu</th><th>Ô thiếu</th><th>Dùng để huấn luyện</th></tr></thead>
                  <tbody>
                    {dataset.columns.map((c) => (
                      <tr key={c}>
                        <td>{c}</td>
                        <td>
                          {/* Cột có chữ thì không thể so sánh lớn nhỏ, nên không cho đổi sang liên tục. */}
                          {c === target || dataset.column_types[c] !== "numeric" ? (
                            c === target ? "Nhãn" : "Rời rạc"
                          ) : (
                            <select
                              aria-label={`Kiểu của cột ${c}`}
                              value={colTypes[c]}
                              onChange={(e) => handleTypeChange(c, e.target.value)}
                            >
                              <option value="numeric">Liên tục</option>
                              <option value="categorical">Rời rạc</option>
                            </select>
                          )}
                        </td>
                        <td>{dataset.missing_counts[c] ?? 0}</td>
                        <td>
                          {c === target ? "Cột mục tiêu" : (
                            <input
                              type="checkbox"
                              aria-label={`Dùng cột ${c} để huấn luyện`}
                              checked={!excluded.includes(c)}
                              onChange={() => toggleExcluded(c)}
                            />
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <p className="note">
                  Hãy đổi cột số sang Rời rạc khi con số chỉ là mã (ví dụ 1 = Nam, 2 = Nữ). Cột có
                  chữ luôn là Rời rạc; nếu chữ đó nghĩa là ô trống, hãy thêm nó vào ô Ký hiệu ô
                  trống rồi tải lại tệp.
                </p>
                <p className="note">
                  Bỏ chọn cột nhạy cảm (ví dụ giới tính) để cây không học theo cột đó.
                  Cột đã bỏ vẫn dùng được ở mục Công bằng.
                </p>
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
                    Kết quả cây {shownCriterion}: Acc huấn luyện <b>{pct(treeData.train_accuracy)}</b> · Acc kiểm định{" "}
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
              <div className="result" style={{ marginTop: 16 }}>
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
                  <button className={usePruned ? "secondary" : ""} onClick={() => showVersion(false)} type="button">
                    Xem cây đầy đủ
                  </button>
                  <button className={usePruned ? "" : "secondary"} onClick={() => showVersion(true)} type="button">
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
                <div className="result" style={{ marginTop: 14 }}>
                  <h3>{target} = {prediction.label}</h3>
                  <ol>
                    {prediction.path.map((c, i) => (
                      <li key={i}>{c.feature} {c.operator === "not in" ? "không thuộc" : c.operator} {c.value}</li>
                    ))}
                  </ol>
                  <p><b>{prediction.rule_text}</b></p>
                  {renderNotices(prediction)}
                </div>
              )}
            </div>
            <div className="card">
              <h3>Tập quy tắc toàn cây ({rules.length} quy tắc)</h3>
              <p className="note">
                Quy tắc in nghiêng áp dụng khi hồ sơ mang giá trị mà nút đó chưa gặp lúc học.
              </p>
              <ol>
                {rules.map((r, i) => (
                  <li key={i}>{r.is_default ? <i>{r.rule_text}</i> : r.rule_text}</li>
                ))}
              </ol>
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
              <div className="result" style={{ marginTop: 14 }}>
                <p><b>{cfResult.message}</b></p>
                {renderNotices(cfResult)}
                {cfResult.changes?.length > 0 && (
                  <table>
                    <thead><tr><th>Thuộc tính</th><th>Hiện tại</th><th>Đổi thành</th></tr></thead>
                    <tbody>
                      {cfResult.changes.map((c, i) => (
                        <tr key={i}>
                          <td>{c.feature}</td>
                          <td>{String(c.old_value ?? "")}</td>
                          <td>{c.operator === "in" ? "trong khoảng" : c.operator} {c.new_value}</td>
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
                <div className="result" style={{ marginTop: 14 }}>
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
                  <div className="result" style={{ marginTop: 14 }}>
                    {fairResult.used_in_training && (
                      <p className="note" role="note">
                        Cây hiện có dùng cột {fairResult.sensitive_feature} để huấn luyện. Muốn chỉ
                        kiểm toán, hãy bỏ chọn cột này ở mục Dữ liệu rồi huấn luyện lại.
                      </p>
                    )}
                    <p>
                      Chênh lệch tỷ lệ dương (chỉ tính nhóm ≥ {fairResult.min_group_size} mẫu):{" "}
                      <b>
                        {Object.values(fairResult.sufficient_sample).filter(Boolean).length >= 2
                          ? pct(fairResult.demographic_parity_diff)
                          : "chưa so sánh được vì có ít hơn 2 nhóm đủ mẫu"}
                      </b>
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
        </fieldset>
      </main>

      {busy && (
        <div className="busy-toast" role="status">
          <span className="spinner" aria-hidden="true" />
          Đang xử lý, vui lòng đợi…
        </div>
      )}
    </div>
  );
}
