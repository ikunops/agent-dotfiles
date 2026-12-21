---
name: photon-flow-viz
description: 用加性光渲染星系——悬臂与星场两套场景（加性光累积、bloom、色调映射）。当任务要求画星系、旋臂、星场、长曝光星空，或"光流/粒子流"风格的可视化时使用。
---

# 光流可视化

> **件型：工具封装（自带渲染内核），不是 SOP。**
> 当前只保留两套场景：**悬臂**（`spiral_arms.py`）和**星场**（`starry_arms.py`）。
> 渲染内核 `fibre.py` 已稳定，**不要重写**；新画面在这两套场景上改参数或换构图。

## 文件

| 文件 | 是什么 |
|---|---|
| `scripts/fibre.py` | 内核：加性光累积、bloom、色调映射、车道几何、包络、渐变、粒子语法 |
| `scripts/spiral_arms.py` | 场景 A：悬臂——画面就是旋臂本身，没有节点 |
| `scripts/preview_arms.py` | 渲染悬臂：静帧 / `--anim` 动画 + 拼图 |
| `scripts/starry_arms.py` | 场景 B：星场——把星系画成星场长曝光 |
| `scripts/preview_starry.py` | 渲染星场：静帧 / `--anim` 动画 + 拼图 |

## 怎么跑

调用约定：先进入 skill 目录，再执行脚本。**不需要安装包**（依赖 numpy + Pillow）。

```bash
cd skills/photon-flow-viz
python scripts/preview_arms.py            # 静帧 -> scripts/_out/arms_still.png
python scripts/preview_arms.py --anim     # + arms.gif、arms_sheet.png
python scripts/preview_starry.py          # 静帧 -> scripts/_out/star_still.png
python scripts/preview_starry.py --anim   # + star.gif、star_sheet.png
```

输出目录 `scripts/_out/` 已被 git 忽略。

## 两套场景

**悬臂（`spiral_arms.py`）** — 画面就是旋臂：没有节点，也没有独立于臂的车道；每条"连接"本身就是一条连续的螺旋臂，向内收紧汇入核心亮斑，向外伸出画面。臂的亮度、宽度、颜色沿长度变化。适合表达"流量在旋臂中流动"。

**星场（`starry_arms.py`）** — 把星系画成星场长曝光：逐颗星采样色温（蓝白 → 白 → 琥珀 → 深红），大小按重尾分布（多数小而暗、少数显著大），沿尘带不均匀聚集；下方垫一层很淡的连续光场，保证小尺寸下仍可读。适合"星系/星空的摄影感"。

## 内核怎么工作

- **加性累积**：光累加到 float32 缓冲，允许超过 1.0。
- **bloom**：在 float 层做多尺度模糊，画面发光感来自这里。
- **色调映射**：最后一步才 `tonemap` 到 8bit。
- **原语**：`line_add`（线段）、`blob_add`（光点/高斯团）；两套场景都直接用这两个原语。
- `fibre.py` 还保留 `pulse` / `missile` / `clump` / `bead` 四种粒子语法与包络（`envelope`、`style_kwargs`、`route_styled`），需要时可直接复用，当前两套场景没有用到。

## 🔴 硬规则（都是踩出来的，不是理论）

### 1. 粒子宽度必须等于线宽

亮段和光纤走同一个绘制调用（`line_add`，同宽度），所以宽度由构造保证。如果粒子的 blob 半径是线的 2–3 倍，观众看到的是一坨光球在跑，不是线在发光。这是最常见的观感失败。

### 2. 别在累积阶段裁剪

光是加性累积到 float32 缓冲区、允许超过 1.0 的；bloom 在这层做，最后才色调映射。中途裁到 0–1 会让画面变扁、变浑。

### 3. 文字在色调映射之后画

标签、标注等结构层不要画进光缓冲，否则会被 bloom 吃掉、发糊。

### 4. 不做最小满足

参考图里有的氛围层、次要连线、材质细节不能因为"不影响主线"就省。少一层观众就判"简陋"，哪怕主体完全正确。

## 常见失败模式

| 症状 | 原因 | 处理 |
|---|---|---|
| 一坨光球在跑 | 粒子比线粗 | 确认走的是 `line_add` 同宽度 |
| 整体发灰发浑 | 累积阶段裁剪了 | 检查是否在 float 缓冲里裁 0–1 |
| 静态帧好看、动画糊 | 帧分辨率 < 画布尺寸 | 提高 `out_width`，或别在 DPR 上放大 |
| 标签被光盖住 | 文字画进了光缓冲 | 在色调映射之后画 |
| 帧序列表情不动 | 相位没变化 | `phase` 要扫过 0→1 |
