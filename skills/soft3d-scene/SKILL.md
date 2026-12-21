---
name: soft3d-scene
description: >
  用零依赖的 Canvas 2D「软件 3D」引擎做可旋转、可点选、可逐帧出图的三维场景与模型，并把相机 / 镜头 / 运镜当成一套可复用的语法。
  用于：3D 效果图、三维模型、鸟瞰 / 轴测 / 人视沙盘、小区楼盘效果模型、3D 柱状图、热力天际线、立体示意图、环绕与镜头漫游动画、逐帧导出视频，
  以及「不用 WebGL / three.js 也要有立体感」的页面。触发词：软件 3D、soft3d、三维场景、3D 模型、沙盘、鸟瞰、轴测、镜头、机位、运镜、逐帧、天际线、3D 图表、turntable、isometric、fly-through。
  不用于：上万个面、真实材质光影（直接 three.js）；有分镜字幕的叙事视频（用 code-motion-film）。
---

# 软件 3D 场景：方法论 + 引擎 + 逐帧导出

立体感不需要 WebGL。把顶点投影到屏幕、背面剔除、按深度从远到近填色，几百到几千个面就是一张能转、能点、能出视频的 3D 画面。
这套东西的方法论只有三句话：

1. **相机是一组五个参数**（`yaw, pitch, dist, fov, target`），常用机位和运镜都能查表。
2. **场景是一份数据**，每帧从数据重建几何体数组——不维护增量，所以不会乱。
3. **画面是时间 u 的纯函数**（`renderAt(u)`），所以交互播放和逐帧导出逐帧一致。

## 先判断该不该用

| 需求 | 用什么 |
|---|---|
| 几百到两三千个物体、面数几千、要能转能点、要截图 / 出视频、不想引 WebGL | **本 skill**（实测两个示例每帧 2–8 ms） |
| 每帧上万次填充、真实材质、环境光遮蔽、雾、后处理 | three.js |
| 有分镜、字幕、转场的讲解片 | `code-motion-film`（3D 画面可以用本引擎出） |
| 只要一张轴测插图 | 本 skill 渲染一帧后截图 |

## 文件

| 路径 | 是什么 |
|---|---|
| `scripts/soft3d.js` | 引擎，不到 500 行，UMD：`<script src>` 引入后是 `window.Soft3D`，也能 `require`。**复制到项目里就能用** |
| `scripts/capture-frames.mjs` | 逐帧导出：PNG 序列 / WebM 视频。自带无头 Chrome + CDP，不需要 playwright、ffmpeg |
| `scripts/bench.mjs` | 基准：量自己的场景每帧多少次绘制、多少毫秒，判断离 60 fps 有多远 |
| `scripts/compare.mjs` | 复刻验收：把复刻图和参考图逐像素比（主体覆盖 / IoU / 亮度分布） |
| `examples/minimal.html` | 44 行起步骨架：地面 + 两栋楼 + 一棵树，带交互和导出接口 |
| `examples/estate.html` | 小区楼盘效果模型：8 栋楼、道路、湖、树、车、日照影子、夜景、三种动画 |
| `examples/skyline.html` | 热力天际线：371 根磨砂玻璃柱、悬停十字、标签贴边、生长 / 环绕动画 |
| `examples/reference-repro.html` | **照着参考图复刻**的示范：从截图反解出机位（8 点残差 0.41 px），复刻一张现成的效果图 |
| `examples/reference-repro-glass.html` | 同一张参考图的**透明水晶柱**版本：照搬原版每档三组 alpha，透明叠色生效 |
| `examples/glass-ab.html` | 材质 A/B：不透明 / 半透明远→近 / 半透明近→远，三种画法并排对比 |
| `references/camera-and-projection.md` | 相机语法：坐标系、镜头 = fov、机位配方、关键帧、运镜词汇表 |
| `references/pipeline.md` | 流水线内幕：排序、剔除、近平面裁剪、光照、影子、命中、性能边界、排查表 |
| `references/animation-and-capture.md` | `renderAt(u)`、`capture=1` 约定、导出脚本用法、视频格式限制 |
| `references/recipes.md` | 配方：数据→几何体、窗格、组合体、会动的车、悬停、玻璃、标签、日夜、日照、生长、信息卡 |
| `references/reproduce-from-reference.md` | **照着参考图复刻**：量点 → 投影器最小二乘拟合机位 → 量材质 → 逐像素验收的判据 |
| `references/transparency.md` | **透明材质与叠色**：原版 CRYSTAL_LEVELS 参数、画法方向开关、三条经验、排查表 |

## 工作流（按顺序走，每步有产出）

| 步 | 做什么 | 产出 | 进入下一步的条件 |
|---|---|---|---|
| 1 | **定数据与单位**：一行记录 = 一个物体。定单位（米 / 格）、朝向（正面朝 +z）、全场包围盒 | 数据数组 + `BOUNDS` | 每个物体都有位置和尺寸字段，没有 `undefined` |
| 2 | **选起点**：复制 `soft3d.js`（+ `capture-frames.mjs`）和一个最接近的示例到项目 | 能打开的页面 | 控制台零报错 |
| 3 | **搭场景**：地面 `flat` + `layer`，立体物 `box / cylinder / cone / group`，`data` 挂原始记录，每帧从数据重建 | 默认机位截图 | 东西都在、前后关系对、没有 NaN 警告 |
| 4 | **定机位与镜头**：查机位配方表；总览用 `fitCam`；人视把 `target.y` 压到地下 | 每个机位一张截图 | 主体占画面 60–80%，没被 UI 面板盖住 |
| 5 | **交互**：`attachControls` + 带 `data` 的物体；悬停 / 点击 / 标签 / 提示 | 可点的页面 | 悬停命中的是看到的最上面那个 |
| 6 | **动画**：`renderAt(u)` 纯函数；挂 `window.__film`；识别 `capture=1` | 可播放 + 可导出 | 定格 `?u=0.5` 和播放到一半的画面一致 |
| 7 | **验证与导出**：按下面清单截图核对，再 `capture-frames.mjs` 出图 / 出视频 | PNG / WebM | 抽帧和交互画面一致 |

同一张截图连改 3 次还不对，回到 `references/pipeline.md` 的排查表，不要继续调参。

## 最小骨架

```html
<script src="soft3d.js"></script>
<script>
const S3 = window.Soft3D, canvas = document.getElementById("view");
const scene = S3.createScene(canvas, { bg: "#eef2f6" });
scene.objects = [
  S3.flat([[-14, -10], [-14, 10], [14, 10], [14, -10]], 0, [178, 206, 160]),               // 地面：[[x,z]…], 高度, 颜色
  S3.box({ x: -5, z: 0, w: 4, d: 4, h: 9, color: [214, 196, 170], data: { name: "A 座" } }) // 中心 x/z，宽，深，高
];
scene.S.cam = S3.fitCam({ yaw: 0.6, pitch: 0.6, fov: 36, target: [0, 2, 0] }, [[-14, 0, -10], [14, 9, 10]], scene.S.W, scene.S.H, 40);
scene.render();
S3.attachControls(canvas, scene, { home: () => scene.S.cam });                             // 拖拽 / 缩放 / 双击复位
window.__film = { count: 1, fps: 30, mode: "still", render() { scene.render(); return 0; } }; // 给导出脚本用
</script>
```

## API 速查

| 分类 | 接口 |
|---|---|
| 场景 | `createScene(canvas, { cam, light, ambient = 0.58, bg, shadows = true })` → `{ S, render, resize, objects, touch(), setLight(v), hitTest(x, y), pick(obj) }` |
| 几何体 | `box({ x, z, w, d, y, h, color, top, side, deco, alpha, topAlpha, noStroke, data, layer, shadow })` · `cylinder({ x, z, r, h, y, seg })` · `cone({ …, apexDown })` · `flat([[x,z]…], y, color, { alpha, deco, layer, data })` · `group(list, { data })` · `face(pts, color, extra)` |
| 材质 | 面上加 `noFill: true` + `deco(ctx, ps, info)`：不画底色、deco 完全接管（透明渐变、贴图）；deco 自己设 `fillStyle` 再 `fill()` |
| 相机 | `{ yaw, pitch, dist, fov, target, ortho }` · `fitCam(cam, bounds, W, H, pad)` · `camAt(keys, t)` · `lerpCam(a, b, t)` · `easeInOut` |
| 投影 | `makeProjector(cam, W, H)` → `project(p)` = `{ x, y, depth, k }` |
| 交互 | `attachControls(canvas, scene, { home, onHover, onSelect, onChange, reducedMotion })` → `{ go, fly, stop, flying }` |
| 工具 | `rng(seed)` · `hex("#rrggbb")` · `mix(a, b, t)` · `scale(c, k)` · `css(c, alpha)` · `grid(ctx, ps, cols, rows, cell, inset)` |

## 镜头语法速查（详表见 references/camera-and-projection.md）

| 想要 | 参数 |
|---|---|
| 鸟瞰 | `pitch 0.9, fov 38` + `fitCam` |
| 人视 | `pitch 0.04, fov 60`，`target.y` 压到地下使镜头高度 ≈ 1.7 m |
| 轴测 | `pitch 0.55, fov 13, dist 2000+`（长焦 ≈ 正交） |
| 顶视 | `pitch 1.5, fov 38` |
| 推 / 拉 | 改 `dist`（自动对数插值）；变焦才改 `fov` |
| 环绕 | `yaw` 随 u 线性增长；长条形场景在正侧面时把 `dist` 放大 |
| 漫游 | 关键帧数组 + `S.cam = S3.camAt(keys, u)` |

## 验证清单（交付前逐条过）

- [ ] 每个机位一张截图（`capture-frames.mjs … --w=1280 --h=760`），另加一张窄屏 `--w=960 --h=600`：主体没出画、没被面板盖住
- [ ] 控制台零报错、没有 `soft3d: 有几何体的坐标是 NaN` 警告（导出脚本退出码非 0 即有页面报错）
- [ ] 转到背面 / 侧面看一眼：没有整块消失（绕向反）、没有前后穿帮
- [ ] 悬停 / 点击命中的是看到的最上面那个；提示不超出画面
- [ ] 动画抽几帧（`--from=0 --to=479 --step=120`）：画面各不相同；`?u=0.5` 的定格与导出的同一帧一致
- [ ] 页面带 `capture=1` 时不自动播放（否则导出的全是开头几帧）

```bash
node capture-frames.mjs examples/minimal.html shots --w=1280 --h=760                      # 一张静帧
node capture-frames.mjs "examples/estate.html?mode=fly" shots --from=0 --to=479 --step=60  # 动画抽帧
node capture-frames.mjs "examples/estate.html?mode=fly" out --video=fly.webm               # 视频（VP9 / WebM）
```

WebM 没有时长元数据，Chrome 能播；正式交付用 ffmpeg 转 MP4（命令在 `references/animation-and-capture.md`）。

## 实测（本机无头 Chrome、软件光栅、1280×760，`node scripts/bench.mjs examples/estate.html,examples/skyline.html` 可复现）

- skyline.html：1,118 次填充/帧 → 2.5 ms；estate.html：≈ 5,200 次填充 + 1,400 次描边/帧 → 7 ms。
- 压测：400 个盒子 2.6 ms，2,000 个 15.9 ms，8,000 个 74 ms。**每帧几千次小面填充是舒适区，一两万次就该换 three.js。**
- 导出：480 帧 @30fps 的 WebM 录制 16 秒；PNG 序列约 80–110 ms/帧（含截图与等待合成）。

## 复刻一张现成的效果图

`examples/reference-repro.html` 是照着上游 `activitySkyline3d.js` 的一张截图复刻出来的（同一个引擎，323 行 vs 原版 1350 行）。
方法与判据见 `references/reproduce-from-reference.md`，实测结果：

| 层 | 结果 |
|---|---|
| 机位（几何） | 用 soft3d 自己的投影器拟合 8 个实测点，残差 **0.41 px** —— 机位等价，不是「调到像」 |
| 材质（颜色） | 从截图按亮度分档取代表色；主体覆盖 7.96% → 7.33%，平均亮度差 6.95 |
| 主体形状 | IoU 66.7%：柱子位置和高低一致，个别柱的高度分布与真实数据不同 |
| 数据 | **不可能一致**——复刻用的是按轮廓生成的演示数据；换成真实数据即可对齐 |

复刻时最容易卡的两处：创建场景时没传 `cam`（画面上下颠倒 / 底板铺满屏）、柱高按「屏幕像素」猜（要按世界单位反算）。

**透明叠色**：如果参考图是半透明材质（看得见后面的柱子透出来），**不要用统计出的合成色当不透明色**——
平地上像，一叠就错。要照搬原材质每档的 alpha；绘制顺序保持**从远到近**（远处先画、近处最后画），边界才不会被糊掉。
`examples/reference-repro-glass.html` 是正确做法，`examples/glass-ab.html` 并排对比三种画法，参数与排查见 `references/transparency.md`。
