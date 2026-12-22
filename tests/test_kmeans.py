from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from kmeans_core import (  # noqa: E402
    calculate_inertia,
    count_nonempty_clusters,
    kmeans,
    kmeans_history,
    point_distance,
)
from scenes import get_scene  # noqa: E402


class KMeansCoreTest(unittest.TestCase):
    def test_equidistant_initial_centers_are_reproducible(self) -> None:
        points = [[float(index), float(index * index)] for index in range(6)]
        history = kmeans_history(points, 3, 2)
        initial = history["history"][0]["centers"]
        self.assertEqual(initial, [[0.0, 0.0], [2.0, 4.0], [4.0, 16.0]])

    def test_simple_two_clusters_converge_to_expected_centers(self) -> None:
        points = [[0.0, 0.0], [0.0, 2.0], [2.0, 0.0], [10.0, 10.0], [10.0, 12.0], [12.0, 10.0]]
        centers, labels, inertia = kmeans(points, 2, 4)
        self.assertEqual(labels, [0, 0, 0, 1, 1, 1])
        for actual, expected in zip(centers[0], [2 / 3, 2 / 3]):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(centers[1][0], 32 / 3)
        self.assertAlmostEqual(centers[1][1], 32 / 3)
        self.assertAlmostEqual(inertia, 32 / 3)

    def test_zero_steps_keeps_initial_centers_but_still_assigns_and_scores(self) -> None:
        points = [[0.0], [1.0], [10.0], [11.0], [20.0], [21.0]]
        centers, labels, inertia = kmeans(points, 3, 0)
        self.assertEqual(centers, [[0.0], [10.0], [20.0]])
        self.assertEqual(labels, [0, 0, 1, 1, 2, 2])
        self.assertEqual(inertia, 3.0)

    def test_history_and_reference_function_return_same_result(self) -> None:
        scene = get_scene("stores")
        points = [[row["x"], row["y"]] for row in scene["points"]]
        for k in (2, 3, 4):
            for steps in (0, 1, 6):
                reference = kmeans(points, k, steps)
                history = kmeans_history(points, k, steps)
                self.assertEqual(reference[0], history["centers"])
                self.assertEqual(reference[1], history["labels"])
                self.assertAlmostEqual(reference[2], history["inertia"], places=12)

    def test_inertia_is_non_increasing_over_trace(self) -> None:
        points = [[row["x"], row["y"]] for row in get_scene("stores")["points"]]
        history = kmeans_history(points, 3, 6)["history"]
        for previous, current in zip(history, history[1:]):
            self.assertLessEqual(current["inertia"], previous["inertia"] + 1e-12)
        self.assertLess(history[-1]["inertia"], history[0]["inertia"])

    def test_every_recorded_inertia_matches_its_state(self) -> None:
        points = [[row["x"], row["y"]] for row in get_scene("stores")["points"]]
        for state in kmeans_history(points, 3, 6)["history"]:
            expected = calculate_inertia(points, state["labels"], state["centers"])
            self.assertAlmostEqual(state["inertia"], expected, places=12)

    def test_empty_cluster_keeps_previous_center(self) -> None:
        points = [[0.0, 0.0], [0.0, 0.0], [10.0, 10.0], [20.0, 20.0]]
        centers, labels, _ = kmeans(points, 3, 2)
        self.assertEqual(count_nonempty_clusters(labels, 3), 2)
        self.assertEqual(centers[1], [0.0, 0.0])

    def test_store_scene_has_expected_clusters_and_outlier_assignments(self) -> None:
        scene = get_scene("stores")
        points = [[row["x"], row["y"]] for row in scene["points"]]
        centers, labels, inertia = kmeans(points, 3, 6)
        self.assertEqual([labels.count(cluster) for cluster in range(3)], [11, 12, 13])
        self.assertEqual(labels[32], 2)  # 门店 #33：教学区离群点被拉入生活区簇
        self.assertEqual(labels[34], 1)  # 门店 #35：东门离群点
        self.assertEqual(labels[35], 2)  # 门店 #36：生活区离群点
        self.assertAlmostEqual(inertia, 2.151, places=3)
        self.assertAlmostEqual(centers[0][0], -0.608, places=3)
        self.assertAlmostEqual(centers[0][1], 0.667, places=3)

    def test_more_clusters_reduce_inertia_on_same_scene(self) -> None:
        points = [[row["x"], row["y"]] for row in get_scene("stores")["points"]]
        inertias = [kmeans(points, k, 6)[2] for k in (2, 3, 4, 5)]
        self.assertEqual(inertias, sorted(inertias, reverse=True))
        self.assertGreater(inertias[0], inertias[1])
        self.assertGreater(inertias[1], inertias[2])

    def test_outlier_distance_is_larger_than_dense_member_distance(self) -> None:
        scene = get_scene("stores")
        points = [[row["x"], row["y"]] for row in scene["points"]]
        centers, labels, _ = kmeans(points, 3, 6)
        outlier_distance = point_distance(points[32], centers[labels[32]])
        dense_distance = point_distance(points[0], centers[labels[0]])
        self.assertGreater(outlier_distance, dense_distance * 3)

    def test_input_validation(self) -> None:
        with self.assertRaisesRegex(ValueError, "不能为空"):
            kmeans_history([], 2, 1)
        with self.assertRaisesRegex(ValueError, "正整数"):
            kmeans_history([[1.0]], 0, 1)
        with self.assertRaisesRegex(ValueError, "不能大于"):
            kmeans_history([[1.0]], 2, 1)
        with self.assertRaisesRegex(ValueError, "维度不一致"):
            kmeans_history([[1.0, 2.0], [3.0]], 1, 1)
        with self.assertRaisesRegex(ValueError, "非负整数"):
            kmeans_history([[1.0], [2.0]], 1, -1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
