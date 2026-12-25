"""Đo tốc độ dựng cây trước và sau khi tối ưu trên cùng máy, cùng dữ liệu (R8).

Bản "trước" lấy từ lịch sử git nên ai có kho mã cũng đo lại được. Mỗi bản chạy trong tiến
trình riêng, các vòng đo xen kẽ nhau để máy nóng hay bận không làm lợi cho một bản.
"""

from __future__ import annotations

import cProfile
import csv
import hashlib
import io
import json
import os
import platform
import pstats
import random
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

BASE_COMMIT = "91992e1"  # Commit cuối cùng trước vòng tối ưu.
RESULTS_DIR = Path("experiments/results")
MAX_DEPTH = 8
SEED = 42
ROUNDS = 3
REPEATS_PER_ROUND = 3
DATASETS = [
    ("credit_approval", "data/credit_approval.csv", "A16", None),
    ("mushroom", "data/mushroom.csv", "class", None),
    ("adult_2000", "data/adult.csv", "income", 2000),
    ("adult_full", "data/adult.csv", "income", None),
]


def _worker(profile: bool) -> None:
    """Chạy trong tiến trình con: đo bản explaintree mà PYTHONPATH trỏ tới, in JSON."""
    import explaintree
    from explaintree.data import Dataset, apply_imputer, fit_imputer, load_csv
    from explaintree.tree import build_tree

    # Chắc chắn đang đo đúng bản, không phải bản đã cài sẵn trong môi trường.
    if not Path(str(explaintree.__file__)).is_relative_to(os.environ["PYTHONPATH"]):
        raise RuntimeError(f"Đang nạp nhầm bản explaintree: {explaintree.__file__}")

    report: dict[str, dict[str, object]] = {}
    for name, path, target, limit in DATASETS:
        raw = load_csv(path, target)
        dataset = apply_imputer(raw, fit_imputer(raw))
        if limit is not None:
            chosen = random.Random(SEED).sample(range(len(dataset)), limit)
            dataset = Dataset(
                features=dataset.features,
                target=dataset.target,
                feature_types=dataset.feature_types,
                rows=[dataset.rows[i] for i in chosen],
                labels=[dataset.labels[i] for i in chosen],
            )
        if profile:
            if name == "adult_full":
                profiler = cProfile.Profile()
                profiler.runcall(build_tree, dataset, criterion="id3", max_depth=MAX_DEPTH)
                text = io.StringIO()
                stats = pstats.Stats(profiler, stream=text).strip_dirs()
                stats.sort_stats("tottime").print_stats(10)
                print(text.getvalue())
            continue
        for criterion in ("id3", "c45"):
            times: list[float] = []
            for _ in range(REPEATS_PER_ROUND):
                start = time.perf_counter()
                tree = build_tree(dataset, criterion=criterion, max_depth=MAX_DEPTH)
                times.append(time.perf_counter() - start)
            digest = hashlib.sha256(json.dumps(tree.to_dict()).encode()).hexdigest()
            report[f"{name}|{criterion}"] = {
                "times": times, "tree": digest, "rows": len(dataset), "nodes": tree.count_nodes()
            }
    if not profile:
        print(json.dumps(report))


def _run_version(source_dir: Path, mode: str) -> str:
    """Gọi tiến trình con với bản mã nguồn chỉ định."""
    env = {**os.environ, "PYTHONPATH": str(source_dir.resolve()), "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run(
        [sys.executable, __file__, mode], env=env, capture_output=True, text=True,
        encoding="utf-8", check=True,
    )
    return done.stdout


def _cpu_name() -> str:
    """Tên CPU; Windows chỉ ghi tên thương mại trong registry."""
    if sys.platform == "win32":
        import winreg

        key_path = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
    return platform.processor() or platform.machine()


def _quartiles(times: list[float]) -> tuple[float, float, float]:
    """Trả về (Q1, trung vị, Q3)."""
    q1, median, q3 = statistics.quantiles(times, n=4, method="inclusive")
    return q1, median, q3


def _write_csv(before: dict[str, dict], after: dict[str, dict]) -> None:
    """Ghi bảng trước/sau; dừng ngay nếu hai bản dựng ra cây khác nhau."""
    with (RESULTS_DIR / "optimization.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "dataset", "n_rows", "criterion", "nodes", "repeats",
            "before_q1_s", "before_median_s", "before_q3_s",
            "after_q1_s", "after_median_s", "after_q3_s", "speedup", "same_tree",
        ])
        for key, old in before.items():
            new = after[key]
            if old["tree"] != new["tree"]:
                raise RuntimeError(f"Bản tối ưu dựng cây khác bản cũ ở {key}.")
            old_q, new_q = _quartiles(old["times"]), _quartiles(new["times"])
            name, criterion = key.split("|")
            writer.writerow([
                name, old["rows"], criterion, old["nodes"], len(old["times"]),
                *(f"{t:.4f}" for t in old_q + new_q), f"{old_q[1] / new_q[1]:.2f}", True,
            ])


def run_optimization_benchmark() -> None:
    """Đo xen kẽ hai bản rồi ghi optimization.csv, optimization_profile.txt, machine.txt."""
    archive = subprocess.run(
        ["git", "archive", BASE_COMMIT, "src/explaintree"], capture_output=True, check=False
    )
    if archive.returncode != 0:
        print(f"Bỏ qua đo trước/sau: cần kho git có commit {BASE_COMMIT}.")
        return
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
            tar.extractall(tmp, filter="data")
        sources = {"before": Path(tmp) / "src", "after": Path("src")}
        merged: dict[str, dict[str, dict]] = {"before": {}, "after": {}}
        for round_idx in range(ROUNDS):
            # Đổi thứ tự mỗi vòng để không bản nào luôn được chạy sau.
            order = ["before", "after"] if round_idx % 2 == 0 else ["after", "before"]
            for version in order:
                for key, item in json.loads(_run_version(sources[version], "--worker")).items():
                    if key in merged[version]:
                        merged[version][key]["times"] += item["times"]
                    else:
                        merged[version][key] = item
        profiles = [
            f"===== {title} (adult_full, id3) =====\n{_run_version(sources[version], '--profile')}"
            for version, title in (("before", "TRƯỚC TỐI ƯU"), ("after", "SAU TỐI ƯU"))
        ]
    _write_csv(merged["before"], merged["after"])
    lines = [line.rstrip() for line in "\n".join(profiles).splitlines()]
    (RESULTS_DIR / "optimization_profile.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (RESULTS_DIR / "machine.txt").write_text(
        f"CPU: {_cpu_name()}\nSố luồng CPU: {os.cpu_count()}\n"
        f"Hệ điều hành: {platform.system()} {platform.release()}\n"
        f"Python: {platform.python_version()}\n",
        encoding="utf-8",
    )
    print(f"Đã ghi kết quả vào {RESULTS_DIR / 'optimization.csv'}")


if __name__ == "__main__":
    if "--worker" in sys.argv or "--profile" in sys.argv:
        _worker("--profile" in sys.argv)
    else:
        run_optimization_benchmark()
