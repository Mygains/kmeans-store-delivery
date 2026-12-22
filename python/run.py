"""Command-line entry point for the K-means store delivery experiment.

Example:
    python python/run.py kmeans --cluster-scene stores --k 3 --steps 6
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

try:
    from .kmeans_core import (
        count_nonempty_clusters,
        kmeans,
        point_distance,
    )
    from .scenes import COLORS, get_scene
except ImportError:
    from kmeans_core import count_nonempty_clusters, kmeans, point_distance
    from scenes import COLORS, get_scene


ROOT = Path(__file__).resolve().parents[1]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="从零实现 K-means 的门店配送分区实验"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("kmeans", help="运行 K-means 聚类")
    command.add_argument(
        "--cluster-scene",
        choices=["stores"],
        default="stores",
        help="教学场景名称",
    )
    command.add_argument("--k", type=int, default=3, help="簇数 K")
    command.add_argument("--steps", type=int, default=6, help="更新轮数")
    command.add_argument(
        "--json",
        action="store_true",
        help="同时把完整结果打印为 JSON",
    )
    return parser


def format_vector(vector: list[float]) -> str:
    return "(" + ", ".join(f"{value:+.3f}" for value in vector) + ")"


def run(args: argparse.Namespace) -> int:
    scene = get_scene(args.cluster_scene)
    records = scene["points"]
    points = [[record["x"], record["y"]] for record in records]
    centers, labels, inertia = kmeans(points, args.k, args.steps)
    nonempty = count_nonempty_clusters(labels, args.k)

    print(f"K-Means · {scene['name']}")
    print(f"样本数：{len(points)}    K：{args.k}    更新轮数：{args.steps}")
    print(
        "初始中心（等距索引 i × n // k）："
        + "，".join(
            f"C{j}={format_vector(list(points[j * len(points) // args.k]))}"
            for j in range(args.k)
        )
    )
    print()

    for cluster in range(args.k):
        member_ids = [
            records[index]["id"]
            for index, label in enumerate(labels)
            if label == cluster
        ]
        print(
            f"簇 {cluster + 1}    数量：{len(member_ids):2d}    "
            f"中心：{format_vector(centers[cluster])}"
        )
        print("    " + "，".join(f"门店 #{member_id:02d}" for member_id in member_ids))

    print()
    print(f"非空簇：{nonempty}/{args.k}")
    print(f"簇内平方和 J：{inertia:.3f}")

    outliers = [
        (index, record)
        for index, record in enumerate(records)
        if record["outlier"]
    ]
    print("\n离群点检查：")
    for index, record in outliers:
        label = labels[index]
        distance = point_distance(points[index], centers[label])
        print(
            f"门店 #{record['id']:02d} ({record['x']:+.2f}, {record['y']:+.2f}) "
            f"→ 簇 {label + 1}，距中心 {distance:.3f}"
        )

    result = {
        "scene": scene["key"],
        "sceneName": scene["name"],
        "k": args.k,
        "steps": args.steps,
        "nonemptyClusters": nonempty,
        "inertia": inertia,
        "centers": [
            {"cluster": index + 1, "x": center[0], "y": center[1]}
            for index, center in enumerate(centers)
        ],
        "assignments": [
            {
                "pointId": records[index]["id"],
                "cluster": label + 1,
                "outlier": records[index]["outlier"],
            }
            for index, label in enumerate(labels)
        ],
    }
    output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / f"{scene['key']}-k{args.k}-steps{args.steps}.json"
    output_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"\n结果已保存：{output_path.relative_to(ROOT)}")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "kmeans":
        return run(args)
    parser.error("未知子命令")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
