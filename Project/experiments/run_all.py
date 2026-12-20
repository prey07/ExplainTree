"""Chạy toàn bộ thực nghiệm ExplainTree: N1 (10-fold CV), N2 (so sánh sklearn), công bằng & cProfile."""

from __future__ import annotations

import cProfile
import csv
import pstats
import random
import statistics
import time
from io import StringIO
from pathlib import Path

from explaintree.data import Dataset, apply_imputer, fit_imputer, load_csv, train_test_split
from explaintree.eval import compute_metrics, group_fairness_audit, k_fold_cross_validate
from explaintree.tree import build_tree, predict

DATA_DIR = Path("data")
RESULTS_DIR = Path("experiments/results")


def _load_or_skip(path: Path, target: str) -> Dataset | None:
    if not path.is_file():
        print(f"[BỎ QUA] Chưa có tệp dữ liệu: {path}")
        return None
    return load_csv(path, target_column=target)


def _compare_with_sklearn(dataset: Dataset, seed: int = 42) -> dict[str, float] | None:
    """So sánh độ chính xác trên cùng chia train/test với DecisionTreeClassifier (N2)."""
    try:
        from sklearn.tree import DecisionTreeClassifier  # type: ignore[import-untyped]
    except ImportError:
        print("[BỎ QUA] Chưa cài scikit-learn.")
        return None

    train_raw, test_raw = train_test_split(dataset, test_ratio=0.2, seed=seed)
    plan = fit_imputer(train_raw)
    train_clean = apply_imputer(train_raw, plan)
    test_clean = apply_imputer(test_raw, plan)

    ours = build_tree(train_clean, criterion="id3", max_depth=8)
    ours_preds = predict(ours, test_clean.rows)
    ours_metrics = compute_metrics(test_clean.labels, ours_preds)

    # Mã hóa rời rạc đơn giản sang số nguyên để truyền cho sklearn (chỉ để đối chứng).
    vocab: dict[str, dict[str, int]] = {}
    def encode(rows: list[dict[str, float | str | None]]) -> list[list[float]]:
        encoded: list[list[float]] = []
        for r in rows:
            vec: list[float] = []
            for f in dataset.features:
                val = r[f]
                if dataset.feature_types[f] == "numeric":
                    vec.append(float(val) if isinstance(val, (int, float)) else 0.0)
                else:
                    mapping = vocab.setdefault(f, {})
                    key = str(val)
                    if key not in mapping:
                        mapping[key] = len(mapping)
                    vec.append(float(mapping[key]))
            encoded.append(vec)
        return encoded

    clf = DecisionTreeClassifier(criterion="entropy", max_depth=8, random_state=seed)
    clf.fit(encode(train_clean.rows), train_clean.labels)
    sk_preds = list(clf.predict(encode(test_clean.rows)))
    sk_metrics = compute_metrics(test_clean.labels, sk_preds)

    return {
        "ours_acc": ours_metrics.accuracy,
        "ours_f1_macro": ours_metrics.f1_macro,
        "sklearn_acc": sk_metrics.accuracy,
        "sklearn_f1_macro": sk_metrics.f1_macro,
    }


def _benchmark_build(dataset: Dataset, repeats: int = 5) -> dict[str, float]:
    """Đo thời gian dựng cây lặp lại, báo trung vị và IQR (R8)."""
    plan = fit_imputer(dataset)
    clean = apply_imputer(dataset, plan)
    times: list[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        build_tree(clean, criterion="id3", max_depth=6)
        times.append(time.perf_counter() - t0)
    times.sort()
    median = statistics.median(times)
    q1 = times[len(times) // 4]
    q3 = times[(3 * len(times)) // 4]
    return {"median_s": median, "q1_s": q1, "q3_s": q3}


def _profile_once(dataset: Dataset, out_file: Path) -> None:
    plan = fit_imputer(dataset)
    clean = apply_imputer(dataset, plan)
    prof = cProfile.Profile()
    prof.enable()
    build_tree(clean, criterion="id3", max_depth=6)
    prof.disable()
    buf = StringIO()
    pstats.Stats(prof, stream=buf).sort_stats("tottime").print_stats(15)
    out_file.write_text(buf.getvalue(), encoding="utf-8")


def _run_adult_fairness(adult_ds: Dataset) -> None:
    sensitive_cols = [c for c in ("sex", "race") if c in adult_ds.features]
    if not sensitive_cols:
        return
    # Loại bỏ sex và race khỏi dữ liệu huấn luyện (chỉ dùng kiểm toán).
    kept_features = [f for f in adult_ds.features if f not in sensitive_cols]
    model_ds = Dataset(
        features=kept_features,
        target=adult_ds.target,
        feature_types={f: adult_ds.feature_types[f] for f in kept_features},
        rows=[{f: r[f] for f in kept_features} for r in adult_ds.rows],
        labels=list(adult_ds.labels),
    )
    plan = fit_imputer(model_ds)
    clean = apply_imputer(model_ds, plan)
    tree = build_tree(clean, criterion="id3", max_depth=6)
    preds = predict(tree, clean.rows)

    out_path = RESULTS_DIR / "fairness_adult.csv"
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["sensitive_feature", "group", "count", "positive_rate", "dp_diff"])
        for col in sensitive_cols:
            sens_vals = [str(r[col] or "?") for r in adult_ds.rows]
            rep = group_fairness_audit(
                preds, sens_vals, sensitive_feature=col, positive_label=">50K"
            )
            for grp, rate in rep.positive_rates.items():
                writer.writerow([col, grp, rep.group_counts[grp], f"{rate:.4f}", f"{rep.demographic_parity_diff:.4f}"])


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        ("credit_approval", DATA_DIR / "credit_approval.csv", "A16"),
        ("mushroom", DATA_DIR / "mushroom.csv", "class"),
        ("adult", DATA_DIR / "adult.csv", "income"),
    ]

    summary_rows: list[list[str]] = []
    for name, path, target in specs:
        ds = _load_or_skip(path, target)
        if ds is None:
            continue
        # Giới hạn 2000 dòng cho Adult để 10-fold CV chạy nhanh trên máy cá nhân khi demo.
        if name == "adult" and len(ds) > 2000:
            idx = random.Random(42).sample(range(len(ds)), 2000)
            ds = Dataset(
                features=ds.features,
                target=ds.target,
                feature_types=ds.feature_types,
                rows=[ds.rows[i] for i in idx],
                labels=[ds.labels[i] for i in idx],
            )
        cv = k_fold_cross_validate(ds, k=10, criterion="id3", max_depth=8, seed=42)
        comp = _compare_with_sklearn(ds, seed=42) or {}
        bench = _benchmark_build(ds, repeats=5)
        summary_rows.append([
            name,
            str(len(ds)),
            f"{cv.mean_accuracy:.4f}",
            f"{cv.mean_f1_macro:.4f}",
            f"{cv.mean_f1_weighted:.4f}",
            f"{comp.get('sklearn_acc', 0.0):.4f}",
            f"{bench['median_s']:.4f}",
            f"{bench['q1_s']:.4f}",
            f"{bench['q3_s']:.4f}",
        ])
        if name == "credit_approval":
            _profile_once(ds, RESULTS_DIR / "profile_credit.txt")
        if name == "adult":
            _run_adult_fairness(ds)

    if summary_rows:
        out_csv = RESULTS_DIR / "summary.csv"
        with out_csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "dataset", "n_rows", "cv10_acc", "cv10_f1_macro", "cv10_f1_weighted",
                "sklearn_acc", "bench_median_s", "bench_q1_s", "bench_q3_s",
            ])
            writer.writerows(summary_rows)
        print(f"Đã ghi kết quả vào {out_csv}")
    else:
        print("Chưa có bộ dữ liệu nào trong data/. Không sinh summary.csv.")


if __name__ == "__main__":
    main()
