"""Course-faithful K-means implementation and step recorder.

The public ``kmeans`` function keeps the implementation from the course
playground: equidistant-index initialization, a fixed number of update rounds,
and empty clusters retaining their previous center.
"""

from __future__ import annotations

from copy import deepcopy
from math import sqrt
from typing import Iterable, Sequence


Point = list[float]


def kmeans(points, k, steps):
    # 等距取若干条记录作为初始中心，两端使用相同规则便于复现。
    centers = [list(points[i * len(points) // k]) for i in range(k)]

    def assign():
        return [
            min(
                range(k),
                key=lambda j: sum(
                    (a - b) ** 2 for a, b in zip(point, centers[j])
                ),
            )
            for point in points
        ]

    for _ in range(steps):
        labels = assign()
        for j in range(k):
            group = [point for point, label in zip(points, labels) if label == j]
            # 空簇没有均值，保留上一轮中心。
            if group:
                centers[j] = [
                    sum(values) / len(group) for values in zip(*group)
                ]
    labels = assign()
    inertia = sum(
        sum(
            (a - b) ** 2
            for a, b in zip(point, centers[label])
        )
        for point, label in zip(points, labels)
    )
    return centers, labels, inertia


def validate_inputs(points: Sequence[Sequence[float]], k: int, steps: int) -> None:
    """Validate inputs without changing the meaning of the reference algorithm."""
    if not points:
        raise ValueError("points 不能为空")
    if not isinstance(k, int) or k <= 0:
        raise ValueError("k 必须是正整数")
    if k > len(points):
        raise ValueError("k 不能大于样本数")
    if not isinstance(steps, int) or steps < 0:
        raise ValueError("steps 必须是非负整数")
    dimensions = len(points[0])
    if dimensions == 0:
        raise ValueError("每个点至少需要一个坐标")
    for index, point in enumerate(points):
        if len(point) != dimensions:
            raise ValueError(f"第 {index + 1} 个点的维度不一致")
        if any(not isinstance(value, (int, float)) for value in point):
            raise ValueError(f"第 {index + 1} 个点包含非数值")


def assign_points(points: Sequence[Point], centers: Sequence[Point]) -> list[int]:
    """Assign each point to the closest center using squared Euclidean distance."""
    return [
        min(
            range(len(centers)),
            key=lambda cluster: sum(
                (a - b) ** 2
                for a, b in zip(point, centers[cluster])
            ),
        )
        for point in points
    ]


def calculate_inertia(
    points: Sequence[Point],
    labels: Sequence[int],
    centers: Sequence[Point],
) -> float:
    """Return the within-cluster sum of squared distances."""
    return sum(
        sum((a - b) ** 2 for a, b in zip(point, centers[label]))
        for point, label in zip(points, labels)
    )


def kmeans_history(
    points: Sequence[Sequence[float]],
    k: int,
    steps: int,
) -> dict:
    """Record initial state and one state after every assign/update round.

    This helper follows the same operations and initial centers as ``kmeans``.
    It is used by the web playground and report figures, while ``kmeans``
    remains the compact reference function.
    """
    validate_inputs(points, k, steps)
    normalized_points = [list(point) for point in points]
    centers = [
        list(normalized_points[i * len(normalized_points) // k])
        for i in range(k)
    ]
    labels = assign_points(normalized_points, centers)
    history = [
        {
            "iteration": 0,
            "centers": deepcopy(centers),
            "previous_centers": None,
            "labels": labels[:],
            "inertia": calculate_inertia(normalized_points, labels, centers),
        }
    ]

    for iteration in range(1, steps + 1):
        previous_centers = deepcopy(centers)
        labels = assign_points(normalized_points, centers)
        for cluster in range(k):
            group = [
                point
                for point, label in zip(normalized_points, labels)
                if label == cluster
            ]
            if group:
                centers[cluster] = [
                    sum(values) / len(group) for values in zip(*group)
                ]
        labels = assign_points(normalized_points, centers)
        history.append(
            {
                "iteration": iteration,
                "centers": deepcopy(centers),
                "previous_centers": previous_centers,
                "labels": labels[:],
                "inertia": calculate_inertia(
                    normalized_points, labels, centers
                ),
            }
        )

    return {
        "centers": centers,
        "labels": labels,
        "inertia": history[-1]["inertia"],
        "history": history,
    }


def point_distance(left: Sequence[float], right: Sequence[float]) -> float:
    """Euclidean distance used only for display and outlier diagnostics."""
    return sqrt(sum((a - b) ** 2 for a, b in zip(left, right)))


def count_nonempty_clusters(labels: Iterable[int], k: int) -> int:
    """Count how many of the k clusters contain at least one sample."""
    return len({label for label in labels if 0 <= label < k})
