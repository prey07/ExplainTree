"""Kiểm thử đơn vị cho cắt tỉa (F3), giải thích (F4, F5) và đánh giá (N1, MR)."""

from __future__ import annotations

import pytest

from explaintree.data import DataFormatError, load_csv
from explaintree.data.loader import ValueType
from explaintree.eval import (
    compute_metrics,
    group_fairness_audit,
    k_fold_cross_validate,
)
from explaintree.explain import (
    explain_prediction,
    extract_rules,
    find_counterfactual,
    predict_with_rules,
)
from explaintree.prune import reduced_error_prune
from explaintree.tree import build_tree, predict


def test_reduced_error_prune_reduces_or_keeps_nodes() -> None:
    train_csv = (
        "a,b,y\n"
        "0,0,no\n"
        "0,1,no\n"
        "1,0,no\n"
        "1,1,yes\n"
    )
    # Tập kiểm định toàn bộ nhãn 'no' -> cắt tỉa sẽ gộp nhánh con để tăng accuracy trên val.
    val_csv = "a,b,y\n0,0,no\n0,1,no\n1,0,no\n1,1,no\n"
    train_ds = load_csv(
        train_csv, "y", from_text=True, column_types={"a": "categorical", "b": "categorical"}
    )
    val_ds = load_csv(
        val_csv, "y", from_text=True, column_types={"a": "categorical", "b": "categorical"}
    )

    tree = build_tree(train_ds)
    res = reduced_error_prune(tree, val_ds)

    assert res.nodes_after <= res.nodes_before
    assert res.leaves_after <= res.leaves_before
    assert res.val_acc_after >= res.val_acc_before
    assert res.pruned_count >= 1
    assert tree.count_nodes() == res.nodes_before

    empty_val = load_csv("a,b,y\n0,0,no\n", "y", from_text=True)
    empty_val.rows.clear()
    empty_val.labels.clear()
    with pytest.raises(DataFormatError, match="rỗng"):
        reduced_error_prune(tree, empty_val)


def test_rules_extract_and_explain() -> None:
    csv_text = "x,cat,y\n1,a,no\n2,a,no\n10,a,yes\n1,b,yes\n"
    ds = load_csv(csv_text, "y", from_text=True)
    tree = build_tree(ds)
    rules = extract_rules(tree)

    # Mỗi lá một quy tắc; quy tắc mặc định (giá trị lạ) được đánh dấu riêng.
    assert len([r for r in rules if not r.is_default]) == tree.count_leaves()
    for row, expected in zip(ds.rows, predict(tree, ds.rows), strict=True):
        assert predict_with_rules(rules, row) == expected
        expl = explain_prediction(tree, row)
        assert expl.label == expected
        assert "NẾU" in expl.rule_text or "MẶC ĐỊNH" in expl.rule_text

    # Hồ sơ gặp giá trị chưa thấy -> fallback_used = True
    fallback_expl = explain_prediction(tree, {"x": 5.0, "cat": "unknown"})
    assert fallback_expl.fallback_used or fallback_expl.label != ""


def test_counterfactual_basic_and_same_label() -> None:
    csv_text = "tuoi,diem,ketqua\n25,5,Rot\n25,9,Dau\n40,4,Dau\n40,8,Dau\n"
    ds = load_csv(csv_text, "ketqua", from_text=True)
    tree = build_tree(ds)

    row: dict[str, ValueType] = {"tuoi": 25.0, "diem": 5.0}
    cf = find_counterfactual(tree, row, target_label="Dau")
    assert cf is not None
    assert cf.num_changes == 1
    assert "Dau" in cf.to_vietnamese()

    same = find_counterfactual(tree, row, target_label="Rot")
    assert same is not None
    assert same.num_changes == 0
    assert "Không cần" in same.to_vietnamese()

    missing_target = find_counterfactual(tree, row, target_label="KhongTonTai")
    assert missing_target is None


def test_eval_metrics_and_cross_validation() -> None:
    m = compute_metrics(["a", "a", "b", "b"], ["a", "b", "b", "b"])
    assert m.accuracy == pytest.approx(0.75)
    assert 0.0 < m.f1_macro < 1.0
    assert 0.0 < m.f1_weighted < 1.0

    with pytest.raises(ValueError):
        compute_metrics(["a"], ["a", "b"])
    assert compute_metrics([], []).accuracy == 0.0

    rows = [f"{i},{'yes' if i >= 5 else 'no'}" for i in range(10)]
    ds = load_csv("x,y\n" + "\n".join(rows), "y", from_text=True)
    cv = k_fold_cross_validate(ds, k=5, criterion="id3", seed=42)
    assert cv.k == 5
    assert len(cv.accuracies) == 5
    assert 0.0 <= cv.mean_accuracy <= 1.0

    with pytest.raises(DataFormatError):
        k_fold_cross_validate(ds, k=1)
    with pytest.raises(DataFormatError):
        k_fold_cross_validate(ds, k=20)


def test_group_fairness_audit() -> None:
    preds = ["yes", "yes", "no", "no", "yes", "no"]
    groups = ["M", "M", "M", "F", "F", "F"]
    report = group_fairness_audit(
        preds, groups, sensitive_feature="sex", positive_label="yes", min_group_size=1
    )
    assert report.group_counts == {"F": 3, "M": 3}
    assert report.positive_rates["M"] == pytest.approx(2 / 3)
    assert report.positive_rates["F"] == pytest.approx(1 / 3)
    assert report.demographic_parity_diff == pytest.approx(1 / 3)

    empty = group_fairness_audit([], [], sensitive_feature="sex", positive_label="yes")
    assert empty.demographic_parity_diff == 0.0

    with pytest.raises(ValueError):
        group_fairness_audit(["yes"], ["M", "F"], sensitive_feature="sex", positive_label="yes")
