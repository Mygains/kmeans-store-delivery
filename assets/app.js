(function startApp() {
  'use strict';

  const core = globalThis.StoreKMeans;
  const scene = globalThis.KMEANS_SCENES.stores;
  const points = scene.points.map((point) => [point.x, point.y]);
  const state = {
    k: scene.defaultK,
    steps: scene.defaultSteps,
    selectedId: 1,
    copyTimer: null
  };

  const $ = (selector) => document.querySelector(selector);
  const $$ = (selector) => Array.from(document.querySelectorAll(selector));
  let result = null;

  function currentState() {
    return result.history[state.steps];
  }

  function format(value, digits = 3) {
    const sign = value >= 0 ? '+' : '';
    return `${sign}${value.toFixed(digits)}`;
  }

  function shortPointLabel(id) {
    return `门店 #${String(id).padStart(2, '0')}`;
  }

  function clusterColor(cluster) {
    return scene.colors[cluster % scene.colors.length];
  }

  function run() {
    result = core.kmeansHistory(points, state.k, state.steps);
    render();
  }

  function render() {
    const frame = currentState();
    const labels = frame.labels;
    const nonempty = new Set(labels).size;
    const shift = core.centroidShift(frame);
    const selectedIndex = points.findIndex((_, index) => scene.points[index].id === state.selectedId);
    const selectedCluster = labels[selectedIndex];
    const selectedDistance = core.distance(points[selectedIndex], frame.centers[selectedCluster]);

    $('#kValue').textContent = state.k;
    $('#stepsValue').textContent = state.steps;
    $('#kSlider').value = state.k;
    $('#stepsSlider').value = state.steps;
    $('#iterationMetric').textContent = frame.iteration;
    $('#nonemptyMetric').textContent = `${nonempty} / ${state.k}`;
    $('#inertiaMetric').textContent = frame.inertia.toFixed(3);
    $('#progressText').textContent = `完成第 ${state.steps} / 20 轮`;
    $('#stateNote').textContent =
      frame.iteration === 0
        ? '第 0 轮：三个初始中心来自等距索引，尚未执行均值更新。'
        : shift < 1e-9
          ? '中心位置已稳定；继续执行固定轮数不会改变结果。'
          : `本轮最大中心位移 ${shift.toFixed(3)}，点与中心已重新划分。`;

    $('#fewerSteps').disabled = state.steps === 0;
    $('#moreSteps').disabled = state.steps === 20;
    $('#stepOnce').disabled = state.steps === 20;

    renderChart(frame);
    renderClusters(frame);
    renderSelected(selectedIndex, selectedCluster, selectedDistance, frame);
    renderComparison();
    renderOutliers();
  }

  function chartPoint([x, y]) {
    return {
      x: 92 + ((x + 1.1) / 2.2) * 700,
      y: 42 + ((1.1 - y) / 2.2) * 446
    };
  }

  function renderChart(frame) {
    const ticks = [-1, -0.5, 0, 0.5, 1];
    const grid = ticks
      .map((tick) => {
        const horizontal = chartPoint([-1.1, tick]).y;
        const vertical = chartPoint([tick, -1.1]).x;
        return `
          <line x1="92" y1="${horizontal}" x2="792" y2="${horizontal}" class="grid-line"/>
          <line x1="${vertical}" y1="42" x2="${vertical}" y2="488" class="grid-line"/>
          <text x="76" y="${horizontal + 4}" text-anchor="end" class="tick-label">${tick}</text>
          <text x="${vertical}" y="510" text-anchor="middle" class="tick-label">${tick}</text>`;
      })
      .join('');

    const selected = scene.points.find((point) => point.id === state.selectedId);
    const selectedIndex = scene.points.indexOf(selected);
    const selectedCluster = frame.labels[selectedIndex];
    const selectedPosition = chartPoint(points[selectedIndex]);
    const selectedCenter = chartPoint(frame.centers[selectedCluster]);

    const centerHistory = frame.centers
      .map((center, cluster) => {
        const current = chartPoint(center);
        let trail = '';
        if (frame.previousCenters) {
          const previous = chartPoint(frame.previousCenters[cluster]);
          trail = `
            <line x1="${previous.x}" y1="${previous.y}" x2="${current.x}" y2="${current.y}"
                  class="center-trail" stroke="${clusterColor(cluster)}"/>
            <circle cx="${previous.x}" cy="${previous.y}" r="4.5"
                    class="previous-center" stroke="${clusterColor(cluster)}"/>`;
        }
        return `
          ${trail}
          <circle cx="${current.x}" cy="${current.y}" r="15"
                  fill="#fff" stroke="${clusterColor(cluster)}" stroke-width="3.5"/>
          <text x="${current.x}" y="${current.y + 6}" text-anchor="middle"
                class="center-plus" fill="${clusterColor(cluster)}">+</text>`;
      })
      .join('');

    const pointMarkup = scene.points
      .map((point, index) => {
        const position = chartPoint(points[index]);
        const cluster = frame.labels[index];
        const selectedClass = point.id === state.selectedId ? ' selected-point' : '';
        const outlierClass = point.outlier ? ' outlier-point' : '';
        return `
          <circle cx="${position.x}" cy="${position.y}" r="${point.id === state.selectedId ? 7 : 6}"
                  fill="${clusterColor(cluster)}" stroke="#fff" stroke-width="2"
                  class="sample-point${selectedClass}${outlierClass}"
                  data-point-id="${point.id}" tabindex="0" role="button"
                  aria-label="${shortPointLabel(point.id)}，簇 ${cluster + 1}">
            <title>${shortPointLabel(point.id)} · ${point.x}, ${point.y} · 簇 ${cluster + 1}</title>
          </circle>`;
      })
      .join('');

    const selectionLine = selected
      ? `
        <line x1="${selectedPosition.x}" y1="${selectedPosition.y}"
              x2="${selectedCenter.x}" y2="${selectedCenter.y}"
              class="selected-link" stroke="${clusterColor(selectedCluster)}"/>
        ${frame.previousCenters ? '' : `<circle cx="${selectedPosition.x}" cy="${selectedPosition.y}" r="13" class="selection-ring"/>`}`
      : '';

    $('#scatterChart').innerHTML = `
      <rect x="92" y="42" width="700" height="446" rx="2" class="plot-frame"/>
      ${grid}
      <line x1="92" y1="488" x2="792" y2="488" class="axis-line"/>
      <line x1="92" y1="42" x2="92" y2="488" class="axis-line"/>
      <text x="442" y="542" text-anchor="middle" class="axis-label">位置 x₁</text>
      <text x="28" y="265" text-anchor="middle" class="axis-label"
            transform="rotate(-90 28 265)">位置 x₂</text>
      ${selectionLine}
      ${centerHistory}
      ${pointMarkup}`;

    $$('.sample-point').forEach((node) => {
      const choose = () => {
        state.selectedId = Number(node.dataset.pointId);
        render();
      };
      node.addEventListener('click', choose);
      node.addEventListener('keydown', (event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          choose();
        }
      });
    });

    $('#chartLegend').innerHTML = Array.from({ length: state.k }, (_, cluster) => {
      const count = frame.labels.filter((label) => label === cluster).length;
      return `<span><i class="legend-dot" style="background:${clusterColor(cluster)}"></i>簇 ${cluster + 1}（${count}）</span>`;
    }).join('');
  }

  function renderClusters(frame) {
    $('#clusterProfiles').innerHTML = frame.centers
      .map((center, cluster) => {
        const members = frame.labels
          .map((label, index) => (label === cluster ? scene.points[index] : null))
          .filter(Boolean);
        const meanGroup = members.length
          ? Object.entries(
              members.reduce((counts, point) => {
                counts[point.group] = (counts[point.group] || 0) + 1;
                return counts;
              }, {})
            ).sort((left, right) => right[1] - left[1])[0][0]
          : '空簇';
        return `
          <article class="cluster-row">
            <span class="cluster-swatch" style="background:${clusterColor(cluster)}"></span>
            <div>
              <div class="cluster-title"><strong>簇 ${cluster + 1}</strong><span>${members.length} 个门店</span></div>
              <div class="cluster-center">中心 ${format(center[0])}, ${format(center[1])}</div>
              <div class="cluster-members">${meanGroup}${members.some((point) => point.outlier) ? ' · 含离群点' : ''}</div>
            </div>
          </article>`;
      })
      .join('');
  }

  function renderSelected(index, cluster, distanceToCenter, frame) {
    const point = scene.points[index];
    const peers = frame.labels.filter((label) => label === cluster).length;
    $('#selectedTitle').textContent = `${shortPointLabel(point.id)} · 簇 ${cluster + 1}`;
    $('#selectedDetail').textContent =
      `它离中心 ${cluster + 1} 最近。同簇共 ${peers} 个点，欧氏距离为 ${distanceToCenter.toFixed(3)}。`;
    $('#selectedCoordinates').textContent =
      `坐标 (${format(point.x, 2)}, ${format(point.y, 2)}) · 仿真商圈：${point.group}`;
  }

  function compareK(k) {
    const comparisonSteps = 6;
    const fit = core.kmeansHistory(points, k, comparisonSteps);
    const final = fit.history[fit.history.length - 1];
    const nonempty = new Set(final.labels).size;
    const counts = Array.from({ length: k }, (_, cluster) =>
      final.labels.filter((label) => label === cluster).length
    );
    const maxDistance = Math.max(
      ...points.map((point, index) => core.distance(point, final.centers[final.labels[index]]))
    );
    return {
      k,
      inertia: final.inertia,
      nonempty,
      counts,
      maxDistance
    };
  }

  function renderComparison() {
    const rows = [2, 3, 4, 5, 6].map(compareK);
    const base = rows[0].inertia;
    $('#comparisonRows').innerHTML = rows
      .map(
        (row) => `
          <button type="button" class="comparison-row${row.k === state.k ? ' active' : ''}" data-k="${row.k}">
            <span class="compare-k">K=${row.k}</span>
            <span>${row.inertia.toFixed(3)}</span>
            <span>${((row.inertia / base) * 100).toFixed(1)}%</span>
            <span>${row.counts.join(' / ')}</span>
            <span>${row.maxDistance.toFixed(3)}</span>
          </button>`
      )
      .join('');
    $$('.comparison-row').forEach((row) => {
      row.addEventListener('click', () => {
        state.k = Number(row.dataset.k);
        run();
      });
    });
    const current = rows.find((row) => row.k === state.k) || rows[1];
    $('#comparisonNote').textContent =
      `当前 K=${current.k} 时 J=${current.inertia.toFixed(3)}。K 增大时 J 往往下降，因此不能只凭 J 最小来选择 K；还要结合配送队数量、各簇规模和离群点影响。`;
  }

  function renderOutliers() {
    const frame = currentState();
    const outlierRows = scene.points
      .map((point, index) => ({ point, index }))
      .filter(({ point }) => point.outlier)
      .map(({ point, index }) => {
        const cluster = frame.labels[index];
        const distance = core.distance(points[index], frame.centers[cluster]);
        const peers = frame.labels
          .map((label, peerIndex) => ({ label, peerIndex }))
          .filter(({ label }) => label === cluster)
          .map(({ peerIndex }) => core.distance(points[peerIndex], frame.centers[cluster]));
        const ordinary = peers.slice().sort((a, b) => a - b)[Math.floor(peers.length / 2)];
        return `
          <div class="outlier-row">
            <div class="outlier-id">门店 #${String(point.id).padStart(2, '0')}</div>
            <div><span class="outlier-cluster" style="--cluster:${clusterColor(cluster)}">簇 ${cluster + 1}</span></div>
            <div><strong>${distance.toFixed(3)}</strong><small>到中心距离</small></div>
            <div><strong>${(distance / ordinary).toFixed(1)}×</strong><small>相对同簇中位数</small></div>
          </div>`;
      })
      .join('');
    $('#outlierRows').innerHTML = outlierRows;
  }

  function setK(nextK) {
    state.k = Math.max(2, Math.min(6, nextK));
    run();
  }

  function setSteps(nextSteps) {
    state.steps = Math.max(0, Math.min(20, nextSteps));
    run();
  }

  function bindControls() {
    $('#kSlider').addEventListener('input', (event) => setK(Number(event.target.value)));
    $('#stepsSlider').addEventListener('input', (event) => setSteps(Number(event.target.value)));
    $('#fewerSteps').addEventListener('click', () => setSteps(state.steps - 1));
    $('#stepOnce').addEventListener('click', () => setSteps(state.steps + 1));
    $('#moreSteps').addEventListener('click', () => setSteps(state.steps + 1));
    $('#resetSteps').addEventListener('click', () => setSteps(0));
    $('#resetExperiment').addEventListener('click', () => {
      state.k = scene.defaultK;
      state.steps = scene.defaultSteps;
      state.selectedId = 1;
      run();
    });

    $$('.k-quick').forEach((button) => {
      button.addEventListener('click', () => setK(Number(button.dataset.k)));
    });

    $$('.copy-button').forEach((button) => {
      button.addEventListener('click', () => copyText(button.dataset.copyTarget, button));
    });

    $('#copyCode').addEventListener('click', () => {
      copyText('pythonCode', $('#copyCode'));
    });
  }

  async function copyText(elementId, button) {
    const text = document.getElementById(elementId).textContent;
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const area = document.createElement('textarea');
      area.value = text;
      document.body.appendChild(area);
      area.select();
      document.execCommand('copy');
      area.remove();
    }
    const original = button.textContent;
    button.textContent = '已复制';
    window.clearTimeout(state.copyTimer);
    state.copyTimer = window.setTimeout(() => {
      button.textContent = original;
    }, 1400);
  }

  bindControls();
  run();

  // Optional focused view used when producing reproducible project screenshots:
  //   /?view=analysis  or  /?view=implementation
  const focusedView = new URLSearchParams(window.location.search).get('view');
  if (focusedView) {
    const target = document.getElementById(focusedView);
    if (target) {
      document.body.classList.add('focus-view');
      target.classList.add('focus-target');
    }
  }
})();
