"""Built-in teaching scenes for the store delivery-zone example."""

from __future__ import annotations

from copy import deepcopy


COLORS = [
    "#2563eb",
    "#c45d17",
    "#2f7d59",
    "#7654a8",
    "#c24167",
    "#a16207",
]


# The points are normalized teaching coordinates in [-1, 1]. The order is
# intentional: indices 0, 12 and 24 are one point from each dense group, so the
# course rule i * n // k selects three useful, reproducible initial centers.
STORE_POINTS = [
    {"id": 1, "x": -0.66, "y": 0.65, "group": "教学区商圈", "outlier": False},
    {"id": 2, "x": -0.80, "y": 0.84, "group": "教学区商圈", "outlier": False},
    {"id": 3, "x": 0.63, "y": 0.58, "group": "东门商圈", "outlier": False},
    {"id": 4, "x": 0.82, "y": 0.70, "group": "东门商圈", "outlier": False},
    {"id": 5, "x": -0.10, "y": -0.67, "group": "生活区商圈", "outlier": False},
    {"id": 6, "x": -0.28, "y": -0.79, "group": "生活区商圈", "outlier": False},
    {"id": 7, "x": -0.58, "y": 0.76, "group": "教学区商圈", "outlier": False},
    {"id": 8, "x": 0.50, "y": 0.54, "group": "东门商圈", "outlier": False},
    {"id": 9, "x": 0.08, "y": -0.60, "group": "生活区商圈", "outlier": False},
    {"id": 10, "x": -0.46, "y": 0.67, "group": "教学区商圈", "outlier": False},
    {"id": 11, "x": 0.70, "y": 0.45, "group": "东门商圈", "outlier": False},
    {"id": 12, "x": -0.61, "y": 0.54, "group": "教学区商圈", "outlier": False},
    {"id": 13, "x": 0.56, "y": 0.67, "group": "东门商圈", "outlier": False},
    {"id": 14, "x": -0.48, "y": 0.80, "group": "教学区商圈", "outlier": False},
    {"id": 15, "x": 0.76, "y": 0.58, "group": "东门商圈", "outlier": False},
    {"id": 16, "x": -0.20, "y": -0.88, "group": "生活区商圈", "outlier": False},
    {"id": 17, "x": -0.74, "y": 0.70, "group": "教学区商圈", "outlier": False},
    {"id": 18, "x": 0.60, "y": 0.72, "group": "东门商圈", "outlier": False},
    {"id": 19, "x": -0.55, "y": 0.60, "group": "教学区商圈", "outlier": False},
    {"id": 20, "x": 0.03, "y": -0.77, "group": "生活区商圈", "outlier": False},
    {"id": 21, "x": -0.68, "y": 0.43, "group": "教学区商圈", "outlier": False},
    {"id": 22, "x": 0.83, "y": 0.50, "group": "东门商圈", "outlier": False},
    {"id": 23, "x": -0.52, "y": 0.70, "group": "教学区商圈", "outlier": False},
    {"id": 24, "x": 0.67, "y": 0.70, "group": "东门商圈", "outlier": False},
    {"id": 25, "x": -0.17, "y": -0.62, "group": "生活区商圈", "outlier": False},
    {"id": 26, "x": -0.61, "y": 0.65, "group": "教学区商圈", "outlier": False},
    {"id": 27, "x": 0.50, "y": 0.64, "group": "东门商圈", "outlier": False},
    {"id": 28, "x": -0.31, "y": -0.66, "group": "生活区商圈", "outlier": False},
    {"id": 29, "x": 0.69, "y": 0.53, "group": "东门商圈", "outlier": False},
    {"id": 30, "x": 0.18, "y": -0.75, "group": "生活区商圈", "outlier": False},
    {"id": 31, "x": -0.05, "y": -0.93, "group": "生活区商圈", "outlier": False},
    {"id": 32, "x": 0.06, "y": -0.70, "group": "生活区商圈", "outlier": False},
    {"id": 33, "x": -0.82, "y": -0.89, "group": "教学区商圈", "outlier": True},
    {"id": 34, "x": -0.24, "y": -0.82, "group": "生活区商圈", "outlier": False},
    {"id": 35, "x": 0.90, "y": 0.98, "group": "东门商圈", "outlier": True},
    {"id": 36, "x": 0.65, "y": -0.92, "group": "生活区商圈", "outlier": True},
]


SCENES = {
    "stores": {
        "key": "stores",
        "name": "门店坐标与离群点",
        "subtitle": "用分组和中心作为配送分区的起点。图中坐标是教学用的归一化位置。",
        "points": STORE_POINTS,
        "default_k": 3,
        "default_steps": 6,
    }
}


def get_scene(name: str) -> dict:
    """Return a deep copy so callers cannot mutate the teaching dataset."""
    if name not in SCENES:
        available = "、".join(SCENES)
        raise ValueError(f"未知场景 {name!r}，可用场景：{available}")
    return deepcopy(SCENES[name])
