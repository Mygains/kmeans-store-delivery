/* Exact browser counterpart of python/kmeans_core.py. No third-party code. */
(function attachStoreKMeans(root) {
  'use strict';

  function squaredDistance(left, right) {
    let total = 0;
    for (let index = 0; index < left.length; index += 1) {
      const difference = left[index] - right[index];
      total += difference * difference;
    }
    return total;
  }

  function distance(left, right) {
    return Math.sqrt(squaredDistance(left, right));
  }

  function assign(points, centers) {
    return points.map((point) => {
      let bestCluster = 0;
      let bestDistance = squaredDistance(point, centers[0]);
      for (let cluster = 1; cluster < centers.length; cluster += 1) {
        const candidate = squaredDistance(point, centers[cluster]);
        if (candidate < bestDistance) {
          bestDistance = candidate;
          bestCluster = cluster;
        }
      }
      return bestCluster;
    });
  }

  function inertia(points, labels, centers) {
    return points.reduce(
      (total, point, index) => total + squaredDistance(point, centers[labels[index]]),
      0
    );
  }

  function cloneCenters(centers) {
    return centers.map((center) => center.slice());
  }

  function kmeans(points, k, steps) {
    const centers = Array.from({ length: k }, (_, index) =>
      points[Math.floor((index * points.length) / k)].slice()
    );
    let labels = assign(points, centers);
    for (let step = 0; step < steps; step += 1) {
      labels = assign(points, centers);
      for (let cluster = 0; cluster < k; cluster += 1) {
        const group = points.filter((_, index) => labels[index] === cluster);
        if (group.length) {
          centers[cluster] = points[0].map(
            (_, dimension) =>
              group.reduce((sum, point) => sum + point[dimension], 0) / group.length
          );
        }
      }
    }
    labels = assign(points, centers);
    return { centers, labels, inertia: inertia(points, labels, centers) };
  }

  function kmeansHistory(points, k, steps) {
    const centers = Array.from({ length: k }, (_, index) =>
      points[Math.floor((index * points.length) / k)].slice()
    );
    const initialLabels = assign(points, centers);
    const history = [
      {
        iteration: 0,
        centers: cloneCenters(centers),
        previousCenters: null,
        labels: initialLabels.slice(),
        inertia: inertia(points, initialLabels, centers)
      }
    ];

    for (let iteration = 1; iteration <= steps; iteration += 1) {
      const previousCenters = cloneCenters(centers);
      let labels = assign(points, centers);
      for (let cluster = 0; cluster < k; cluster += 1) {
        const group = points.filter((_, index) => labels[index] === cluster);
        if (group.length) {
          centers[cluster] = points[0].map(
            (_, dimension) =>
              group.reduce((sum, point) => sum + point[dimension], 0) / group.length
          );
        }
      }
      labels = assign(points, centers);
      history.push({
        iteration,
        centers: cloneCenters(centers),
        previousCenters,
        labels,
        inertia: inertia(points, labels, centers)
      });
    }

    return { centers, labels: history[history.length - 1].labels, inertia: history[history.length - 1].inertia, history };
  }

  function centroidShift(state) {
    if (!state.previousCenters) return null;
    return Math.max(
      ...state.centers.map((center, cluster) =>
        distance(center, state.previousCenters[cluster])
      )
    );
  }

  root.StoreKMeans = {
    kmeans,
    kmeansHistory,
    assign,
    inertia,
    distance,
    squaredDistance,
    centroidShift
  };
})(globalThis);
