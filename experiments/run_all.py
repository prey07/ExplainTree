"""Chạy toàn bộ thực nghiệm ExplainTree: N1, N2 (sklearn OHE 10-fold), C4.5, công bằng & R8."""

from __future__ import annotations

import argparse
import cProfile
import csv
import pstats
import random
import statistics
import sys
import time
from io import StringIO
from pathlib import Path

from bench_optimization import run_optimization_benchmark

from explaintree.data import Dataset, apply_imputer, fit_imputer, load_csv, train_test_split
from explaintree.eval import compute_metrics, group_fairness_audit
from explaintree.tree import Criterion, build_tree, predict

DATA_DIR = Path("data")
RESULTS_DIR = Path("experiments/results")
MAX_DEPTH = 8
SEED = 42


def _mean_std(values: list[float]) -> tuple[float, float]:
    """Tính trung bình và độ lệch chuẩn mẫu (hoặc 0.0 nếu < 2 phần tử)."""
    mean = sum(values) / len(values)
    std = statistics.stdev(values) if len(values) >= 2 else 0.0
    return mean, std


def _subset_dataset(dataset: Dataset, indices: list[int]) -> Dataset:
    """Tạo Dataset con từ danh sách chỉ số."""
    rows = [dict(dataset.rows[i]) for i in indices]
    labels = [dataset.labels[i] for i in indices]
    missing_counts = {feat: sum(1 for r in rows if r[feat] is None) for feat in dataset.features}
    return Dataset(
        features=list(dataset.features),
        target=dataset.target,
        feature_types=dict(dataset.feature_types),
        rows=rows,
        labels=labels,
        missing_counts=missing_counts,
    )


def _split_num_cat(
    dataset: Dataset,
    rows: list[dict[str, float | str | None]],
) -> tuple[list[list[float]], list[list[str]]]:
    """Tách cột số và cột rời rạc để mã hóa OneHot cho scikit-learn."""
    num_cols = [f for f in dataset.features if dataset.feature_types[f] == "numeric"]
    cat_cols = [f for f in dataset.features if dataset.feature_types[f] == "categorical"]
    num_matrix = [
        [float(v) if isinstance((v := r[f]), (int, float)) else 0.0 for f in num_cols]
        for r in rows
    ]
    cat_matrix = [[str(r[f]) for f in cat_cols] for r in rows]
    return num_matrix, cat_matrix


def _run_paired_10fold_cv(
    dataset: Dataset,
    *,
    criterion: Criterion,
    k: int = 10,
    max_depth: int = MAX_DEPTH,
    seed: int = SEED,
) -> dict[str, float]:
    """Chạy ExplainTree và scikit-learn (OneHot) trên CÙNG 10 fold và cùng seed."""
    try:
        from sklearn.preprocessing import OneHotEncoder  # type: ignore[import-untyped]
        from sklearn.tree import DecisionTreeClassifier  # type: ignore[import-untyped]
    except ImportError as exc:
        raise RuntimeError(
            "Thiếu thư viện scikit-learn để chạy đối chứng N2. Hãy cài gói 'scikit-learn'."
        ) from exc

    indices = list(range(len(dataset)))
    random.Random(seed).shuffle(indices)
    folds = [indices[i::k] for i in range(k)]

    ours_acc: list[float] = []
    ours_f1: list[float] = []
    sk_acc: list[float] = []
    sk_f1: list[float] = []

    for fold_idx in range(k):
        val_idx = folds[fold_idx]
        train_idx = [idx for j, f in enumerate(folds) if j != fold_idx for idx in f]
        plan = fit_imputer(_subset_dataset(dataset, train_idx))
        train_clean = apply_imputer(_subset_dataset(dataset, train_idx), plan)
        val_clean = apply_imputer(_subset_dataset(dataset, val_idx), plan)

        tree = build_tree(train_clean, criterion=criterion, max_depth=max_depth)
        om = compute_metrics(val_clean.labels, predict(tree, val_clean.rows))
        ours_acc.append(om.accuracy)
        ours_f1.append(om.f1_macro)

        tr_num, tr_cat = _split_num_cat(dataset, train_clean.rows)
        va_num, va_cat = _split_num_cat(dataset, val_clean.rows)
        if tr_cat and tr_cat[0]:
            enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
            tr_ohe = enc.fit_transform(tr_cat).tolist()
            va_ohe = enc.transform(va_cat).tolist()
            x_tr = [n + c for n, c in zip(tr_num, tr_ohe, strict=True)]
            x_va = [n + c for n, c in zip(va_num, va_ohe, strict=True)]
        else:
            x_tr, x_va = tr_num, va_num

        clf = DecisionTreeClassifier(criterion="entropy", max_depth=max_depth, random_state=seed)
        clf.fit(x_tr, train_clean.labels)
        sm = compute_metrics(val_clean.labels, [str(p) for p in clf.predict(x_va)])
        sk_acc.append(sm.accuracy)
        sk_f1.append(sm.f1_macro)

    oa_m, oa_s = _mean_std(ours_acc)
    of_m, of_s = _mean_std(ours_f1)
    sa_m, sa_s = _mean_std(sk_acc)
    sf_m, sf_s = _mean_std(sk_f1)
    return {
        "ours_cv10_acc": oa_m,
        "ours_cv10_acc_std": oa_s,
        "ours_cv10_f1": of_m,
        "ours_cv10_f1_std": of_s,
        "sklearn_cv10_acc": sa_m,
        "sklearn_cv10_acc_std": sa_s,
        "sklearn_cv10_f1": sf_m,
        "sklearn_cv10_f1_std": sf_s,
    }


def _benchmark_build(dataset: Dataset, criterion: Criterion, repeats: int = 5) -> dict[str, float]:
    """Đo thời gian dựng cây lặp lại với cùng MAX_DEPTH, báo trung vị và IQR (R8)."""
    plan = fit_imputer(dataset)
    clean = apply_imputer(dataset, plan)
    times: list[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        build_tree(clean, criterion=criterion, max_depth=MAX_DEPTH)
        times.append(time.perf_counter() - t0)
    times.sort()
    return {
        "median_s": statistics.median(times),
        "q1_s": times[len(times) // 4],
        "q3_s": times[(3 * len(times)) // 4],
    }


def _sanitize_profile(text: str) -> str:
    """Ẩn đường dẫn cá nhân tuyệt đối trong kết quả cProfile."""
    cwd = str(Path.cwd().resolve())
    prefix = str(Path(sys.prefix).resolve())
    base_prefix = str(Path(sys.base_prefix).resolve())
    home = str(Path.home().resolve())
    for root, alias in ((cwd, "<repo>"), (prefix, "<venv>"), (base_prefix, "<python>"), (home, "~")):
        text = text.replace(root + "\\", alias + "/").replace(root + "/", alias + "/").replace(root, alias)
    return text.replace("\\", "/")


def _profile_once(dataset: Dataset, out_file: Path) -> None:
    plan = fit_imputer(dataset)
    clean = apply_imputer(dataset, plan)
    prof = cProfile.Profile()
    prof.enable()
    build_tree(clean, criterion="id3", max_depth=MAX_DEPTH)
    prof.disable()
    buf = StringIO()
    pstats.Stats(prof, stream=buf).sort_stats("tottime").print_stats(15)
    out_file.write_text(_sanitize_profile(buf.getvalue()), encoding="utf-8")


def _run_adult_fairness(adult_ds: Dataset) -> None:
    """Kiểm toán công bằng trên TẬP KIỂM TRA (20%), loại bỏ sex/race khỏi huấn luyện."""
    sensitive_cols = [c for c in ("sex", "race") if c in adult_ds.features]
    if not sensitive_cols:
        return
    train_raw, test_raw = train_test_split(adult_ds, test_ratio=0.2, seed=SEED)
    kept = [f for f in adult_ds.features if f not in sensitive_cols]

    def strip_sensitive(ds: Dataset) -> Dataset:
        return Dataset(
            features=kept,
            target=ds.target,
            feature_types={f: ds.feature_types[f] for f in kept},
            rows=[{f: r[f] for f in kept} for r in ds.rows],
            labels=list(ds.labels),
        )

    plan = fit_imputer(strip_sensitive(train_raw))
    train_clean = apply_imputer(strip_sensitive(train_raw), plan)
    test_clean = apply_imputer(strip_sensitive(test_raw), plan)
    tree = build_tree(train_clean, criterion="id3", max_depth=MAX_DEPTH)
    preds = predict(tree, test_clean.rows)

    out_path = RESULTS_DIR / "fairness_adult.csv"
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "sensitive_feature", "group", "count", "positive_rate",
            "ci95_low", "ci95_high", "sufficient_sample", "eligible_dp_diff",
        ])
        for col in sensitive_cols:
            sens_vals = [str(r[col] or "?") for r in test_raw.rows]
            rep = group_fairness_audit(
                preds, sens_vals, sensitive_feature=col, positive_label=">50K", min_group_size=30
            )
            for grp, rate in rep.positive_rates.items():
                lo, hi = rep.wilson_ci[grp]
                writer.writerow([
                    col, grp, rep.group_counts[grp], f"{rate:.4f}",
                    f"{lo:.4f}", f"{hi:.4f}", str(rep.sufficient_sample[grp]),
                    f"{rep.demographic_parity_diff:.4f}",
                ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy thực nghiệm ExplainTree.")
    parser.add_argument("--full-adult", action="store_true", help="Dùng toàn bộ 32.561 dòng Adult.")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        ("credit_approval", DATA_DIR / "credit_approval.csv", "A16"),
        ("mushroom", DATA_DIR / "mushroom.csv", "class"),
        ("adult", DATA_DIR / "adult.csv", "income"),
    ]
    summary_rows: list[list[str]] = []
    for name, path, target in specs:
        if not path.is_file():
            raise FileNotFoundError(f"Thiếu tệp dữ liệu: {path}")
        ds = load_csv(path, target_column=target)
        if name == "adult" and not args.full_adult and len(ds) > 2000:
            idx = random.Random(SEED).sample(range(len(ds)), 2000)
            ds = _subset_dataset(ds, idx)

        criteria: tuple[Criterion, ...] = ("id3", "c45")
        for criterion in criteria:
            cv = _run_paired_10fold_cv(ds, criterion=criterion)
            bench = _benchmark_build(ds, criterion=criterion)
            summary_rows.append([
                name, str(len(ds)), criterion,
                f"{cv['ours_cv10_acc']:.4f}", f"{cv['ours_cv10_acc_std']:.4f}",
                f"{cv['ours_cv10_f1']:.4f}", f"{cv['ours_cv10_f1_std']:.4f}",
                f"{cv['sklearn_cv10_acc']:.4f}", f"{cv['sklearn_cv10_acc_std']:.4f}",
                f"{cv['sklearn_cv10_f1']:.4f}", f"{cv['sklearn_cv10_f1_std']:.4f}",
                f"{bench['median_s']:.4f}", f"{bench['q1_s']:.4f}", f"{bench['q3_s']:.4f}",
            ])
        if name == "credit_approval":
            _profile_once(ds, RESULTS_DIR / "profile_credit.txt")
        if name == "adult":
            _run_adult_fairness(ds)

    out_csv = RESULTS_DIR / "summary.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "dataset", "n_rows", "criterion",
            "ours_cv10_acc", "ours_cv10_acc_std", "ours_cv10_f1", "ours_cv10_f1_std",
            "sklearn_cv10_acc", "sklearn_cv10_acc_std", "sklearn_cv10_f1", "sklearn_cv10_f1_std",
            "bench_median_s", "bench_q1_s", "bench_q3_s",
        ])
        writer.writerows(summary_rows)
    print(f"Đã ghi kết quả vào {out_csv}")
    run_optimization_benchmark()


if __name__ == "__main__":
    main()
