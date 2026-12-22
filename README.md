# K-Means Lab：基于 K-means 的连锁门店配送分区

面向《人工智能导论》机器学习实验的从零实现项目。项目采用课程 Playground 中的“门店坐标与离群点”场景和固定初始化 K-means 代码，通过 36 家仿真门店、3 支配送队和 3 个离群点，观察“最近中心分配 → 簇内均值更新 → 簇内平方和下降”的完整过程。

> 数据和门店坐标均为教学仿真，仅用于理解算法，不代表真实选址或配送业务数据。

## 在线体验与仓库

- GitHub 仓库：<https://github.com/Mygains/kmeans-store-delivery>
- 在线页面：<https://mygains.github.io/kmeans-store-delivery/>
- 实验报告：[report/实验报告.docx](report/实验报告.docx) · [report/实验报告.md](report/实验报告.md)

![K-means 交互实验](screenshots/01-workbench.png)

## 实验内容

- **复现课程算法**：`centers[i] = points[i × n // k]` 等距选取初始中心；每个点按平方欧氏距离归入最近簇；使用簇内均值更新中心；空簇保留上一轮中心。
- **固定轮数执行**：默认 `K=3`、`steps=6`，与课程示例命令一致，最终得到 3 个非空簇。
- **保留完整轨迹**：页面可查看第 0～20 轮的中心轨迹、上轮位置、样本分配、最大中心位移和簇内平方和。
- **交互分析变量**：可修改 K 和 steps，点击离群点与任意门店，观察 K 增大时 `J` 持续下降但分组未必更合理。
- **Python 与网页同构**：Python 标准库实现与浏览器实现逐操作一致，不依赖 NumPy、pandas、scikit-learn 或任何机器学习库。
- **可复现测试**：11 项自动化测试检查初始化、空簇处理、迭代轨迹、离群点分配和命令行结果。

## 运行方法

### 1. 命令行运行

项目只使用 Python 标准库：

```bash
python python/run.py kmeans --cluster-scene stores --k 3 --steps 6
```

命令会打印每个簇的中心、门店编号、非空簇数量、簇内平方和与离群点距离，并生成 `output/stores-k3-steps6.json`。

### 2. 交互页面

直接打开 `index.html`，或启动零依赖静态服务器：

```bash
node scripts/serve.cjs
```

浏览器访问 `http://127.0.0.1:4182/`。

### 3. 自动化测试

```bash
python -m unittest discover -s tests -v
```

测试共 11 项，并已在 Python 3.14.4 上全部通过。

## 核心算法

课程给出的参考实现保存在 [`python/kmeans_core.py`](python/kmeans_core.py)：

```python
def kmeans(points, k, steps):
    # 等距取若干条记录作为初始中心，两端使用相同规则便于复现。
    centers = [list(points[i * len(points) // k]) for i in range(k)]

    def assign():
        return [min(range(k), key=lambda j: sum((a - b) ** 2 for a, b in zip(point, centers[j])))
                for point in points]

    for _ in range(steps):
        labels = assign()
        for j in range(k):
            group = [point for point, label in zip(points, labels) if label == j]
            # 空簇没有均值，保留上一轮中心。
            if group:
                centers[j] = [sum(values) / len(group) for values in zip(*group)]
    labels = assign()
    inertia = sum(sum((a - b) ** 2 for a, b in zip(point, centers[label]))
                  for point, label in zip(points, labels))
    return centers, labels, inertia
```

目标函数为：

```text
J = Σ ‖xᵢ − μ[cᵢ]‖²
```

其中 `cᵢ` 是门店 `i` 被分到的簇，`μ[cᵢ]` 是该簇中心的平均坐标。

## 实验结果

固定 `K=3`、`steps=6`：

| 簇 | 门店数 | 最终中心 | 主要成员 |
| --- | ---: | ---: | --- |
| 簇 1 | 11 | (-0.608, +0.667) | 教学区稠密门店 |
| 簇 2 | 12 | (+0.680, +0.632) | 东门门店与门店 #35 |
| 簇 3 | 13 | (-0.090, -0.769) | 生活区门店、#33、#36 |

- 初始中心：`(-0.660, +0.650)`、`(+0.560, +0.670)`、`(-0.170, -0.620)`。
- 第 0 轮 `J=2.746`；第 1 轮更新后 `J=2.151`，最大中心位移为 `0.169`。
- 第 2 轮起中心不再移动，后续固定轮数只用于演示与复核。
- 最终非空簇为 `3/3`，簇内平方和为 `2.151`。

不同 K 的对比（固定 `steps=6`）：

| K | 簇内平方和 J | 各簇样本数 | 最大点到中心距离 |
| ---: | ---: | --- | ---: |
| 2 | 18.111 | 11 / 25 | 1.356 |
| 3 | 2.151 | 11 / 12 / 13 | 0.755 |
| 4 | 2.072 | 7 / 12 / 4 / 13 | 0.755 |
| 5 | 1.384 | 11 / 12 / 4 / 1 / 8 | 0.682 |
| 6 | 1.354 | 3 / 4 / 12 / 4 / 7 / 6 | 0.533 |

`J` 随 K 增大持续下降，但 K=5 开始产生单点簇，K=4 的簇规模也不如 K=3 均衡。因此本实验结合“3 支配送队”的业务约束和样本规模，将 `K=3` 作为主要方案。

离群点检查：

| 门店 | 坐标 | 被分入 | 到中心距离 | 相对同簇中位数 |
| --- | ---: | ---: | ---: | ---: |
| #33 | (-0.82, -0.89) | 簇 3 | 0.740 | 4.4× |
| #35 | (+0.90, +0.98) | 簇 2 | 0.411 | 2.6× |
| #36 | (+0.65, -0.92) | 簇 3 | 0.755 | 4.5× |

门店 #33 在仿真商圈标签中属于教学区，但坐标距离生活区中心更近，因此被 K-means 分到簇 3。这说明 K-means 只读取坐标，不读取预设标签，而且离群点会明显拉动中心。

## 页面截图

| 门店位置与簇中心 | K 与离群点分析 |
| --- | --- |
| ![门店位置](screenshots/04-playground.png) | ![分析](screenshots/02-analysis.png) |

| Python 核心实现与命令行结果 | 完整工作台首页 |
| --- | --- |
| ![代码](screenshots/03-code.png) | ![工作台](screenshots/01-workbench.png) |

## 项目结构

```text
.
├── index.html                    # 单页交互实验
├── assets/
│   ├── app.js                    # 图表、控件与结果渲染
│   ├── kmeans.js                 # 与 Python 一致的浏览器实现
│   └── styles.css                # 响应式页面样式
├── data/
│   └── stores.js                 # 36 家仿真门店
├── python/
│   ├── kmeans_core.py            # 课程固定初始化参考函数与轨迹记录
│   ├── scenes.py                 # stores 教学场景
│   └── run.py                    # 命令行入口
├── tests/
│   └── test_kmeans.py            # 11 项标准库 unittest
├── scripts/
│   └── serve.cjs                 # 零依赖本地静态服务器
├── output/                       # CLI 生成的结果 JSON
├── screenshots/                  # 项目实际运行截图
└── report/                       # Markdown 与 Word 实验报告
```

## 方法边界

1. 数据是归一化教学仿真数据，不能据此制定真实配送方案。
2. 初始中心采用课程规定的固定等距索引，便于复现，但更换记录顺序后可能得到不同局部最优解。
3. 算法固定重复 `steps` 轮，不会主动以“中心不再移动”为循环终止条件；本实验通过逐轮记录观察实际稳定时刻。
4. K-means 对异常值、初始化和特征尺度敏感。本场景已做归一化；若改用真实数据，应先检查量纲、缺失值与异常点，并比较多次初始化。
5. 本实验只有二维归一化坐标，且使用平方欧氏距离，适合观察团状簇，不适合直接处理环形或密度差异极大的簇。

## AI 辅助说明

核心 K-means 代码和 stores 实验方向来自课程页面。AI 工具用于辅助梳理实验结构、实现等价的交互页面、编写自动化测试和整理实验文档；最终数值由项目代码在本地实际运行产生，测试与截图均可复现。

## 参考材料

- 课程机器学习 Playground：<https://relumeow.top/AIIntroduceCourse/ch5-ml/index.html>
- MacQueen, J. (1967). *Some Methods for Classification and Analysis of Multivariate Observations*.
- Lloyd, S. P. (1982). *Least Squares Quantization in PCM*.

## License

代码采用 [MIT License](LICENSE)。
