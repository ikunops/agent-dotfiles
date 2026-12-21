# 动画与逐帧导出

目标只有一句话：**画面是时间 u（0..1）的纯函数**。做到这一点，交互播放和逐帧导出就天然逐帧一致，
可以只重导某一段、可以把任意一帧定格成图、可以放心地合成视频。

## 铁律：`renderAt(u)`

```js
let mode = "", u = 1;
function renderAt(t) {                       // t ∈ 0..1；函数里不读时钟、不用 Math.random
  if (mode === "orbit") S.cam = Object.assign(home(), { yaw: PRESETS.cam.yaw + t * Math.PI * 2 });   // 镜头动画
  u = mode === "grow" ? t : 1;                                                                        // 数据动画
  draw();                                                                                             // 重建几何体 + render
}
```

`renderAt(u)` 里**禁止**出现：`Date.now()`、`performance.now()`、`new Date()`（取当前时间）、`Math.random()`、递增计数器。
需要「随机」用种子随机 `S3.rng(seed)`（场景布置）或 `hash(n)`（同一扇窗每帧亮不亮一致）：

```js
const rnd = S3.rng(20261205);                 // mulberry32：同一种子，同一个序列
const hash = (n) => { const s = Math.sin(n * 12.9898) * 43758.5453; return s - Math.floor(s); };
```

交互播放只是一个把时钟换算成 u 的循环：

```js
const begin = performance.now();
(function step() {
  const t = Math.min(1, (performance.now() - begin) / DUR[mode]);     // 时钟只在这里出现
  renderAt(t);
  if (t < 1) raf = requestAnimationFrame(step);
})();
```

## 四类动画，都是改 u 的用法

| 类型 | u 驱动什么 | 示例 |
|---|---|---|
| 镜头动画 | `S.cam = S3.camAt(keys, u)` | 楼盘 `fly`：16 秒五个关键帧 |
| 数据动画（生长 / 生长波） | 高度、是否出现、透明度；多个物体按 `col / WEEKS * 0.6` **错峰** | 楼盘 `grow`、天际线 `grow` |
| 环境动画 | 太阳时刻 `hour = 6 + 12 * u` → `scene.setLight(sunAt(hour))` | 楼盘 `sun` |
| 循环动画（车、水波） | 位置 = f(clock)，`clock = u × 片长`，循环取模保证循环点不跳 | 楼盘主路上的车 |

- **只动时间的动画里，楼要是完整的**：楼盘 `build(g, clock)` 把「生长进度 g」和「时钟 clock」分开传，`sun` / `fly` 里 g 恒为 1。
- 带 `deco` 的面在生长过程中也要跟着变（窗格行数 = 当前高度 / 层高），所以每帧重建几何体最省心。

## `capture=1` 约定与 `window.__film` 契约

页面识别 URL 里的 `capture=1`：**只挂出 `window.__film`，不启动自己的播放循环**。

```js
window.__film = { count, fps, mode, render(i) { renderAt(i / (count - 1)); return i; } };
```

- `count`：总帧数（`Math.round(DUR / 1000 * fps)`）；`fps`；`mode`：仅用于日志。
- `render(i)`：画出第 i 帧，**只依赖 i**。可以返回 Promise（导出脚本会等）。
- 没有 `capture=1` 时页面照常自动播放。少了这个约定，页面会一边循环播放，导出脚本画好的帧马上被覆盖，导出的全是开头几帧。

## capture-frames.mjs

零依赖（自带无头 Chrome + CDP，不需要 playwright / ffmpeg）。Chrome 默认路径是 Windows 的标准安装位置，其它机器用环境变量 `CHROME_PATH` 指定。

```bash
# PNG 序列（默认）
node capture-frames.mjs <页面.html|url> <输出目录> [--from=0 --to=N --step=1 --w=1280 --h=800 --prefix=frame]

# 只要视频（VP9 / WebM）
node capture-frames.mjs <页面> <输出目录> --video=out.webm [--fps=30]

# 两者都要
node capture-frames.mjs <页面> <输出目录> --png --video=out.webm
```

- 脚本自动补上 `capture=1`；页面没有 `window.__film` 时直接报错，并带上页面的报错信息。
- `--video` 给相对路径时落在 `<输出目录>` 里（和 PNG 一样）；同名参数写两次只会取第一个。
- PNG：`frame_00000.png` 起，按帧号命名。每帧画完等两次 rAF 再截图（画完不等于「呈现了」，不等会截到上一帧）。
- 视频：`canvas.captureStream(0)` + `MediaRecorder`，按真实帧率**实时**喂帧，所以耗时约等于片长（480 帧 @30fps ≈ 16 秒）。
- 结尾会打印合成 MP4 的 ffmpeg 命令（本机没装 ffmpeg 也能用，只是要自己转）。

### 视频格式的限制（实测）

- MediaRecorder 产出的 WebM **没有写时长**：`video.duration` 是 `Infinity`。Chrome 能播、能拖进度条；部分播放器 / 剪辑软件的进度条和时长显示会不正常。
- 正式交付（给客户、发群）请用 ffmpeg 转成 MP4：

```bash
ffmpeg -framerate 30 -i frame_%05d.png -c:v libx264 -pix_fmt yuv420p -crf 18 out.mp4    # 从 PNG 序列转（画质最好）
ffmpeg -i out.webm -c:v libx264 -pix_fmt yuv420p -crf 18 out.mp4                          # 或从 WebM 转
```

- 没有音轨。要配音 / 配乐，后期在剪辑软件里加。

### 验证导出是对的

导出后抽几帧看一眼（0、1/2、末帧各一张）：画面各不相同、和交互播放到同一时刻的定格一致，才算通过。
需要定格对比时用 `?mode=xxx&u=0.46` 让页面自己渲染那一帧（示例页按 `round(u × (count − 1))` 取帧号，480 帧时是第 220 帧），再用 `--from=220 --to=220` 导出同一帧号对比。

## 坑（全是踩过的）

| 现象 | 原因 → 处理 |
|---|---|
| 导出的帧全是开头那几帧 | 页面自己还在播放 → 识别 `capture=1` 不启动循环（脚本会自动补这个参数） |
| 视频抖动、同一帧每次不一样 | `renderAt` 不纯：读了时钟或用了 `Math.random` → 换成种子随机 / hash |
| 视频快进或掉帧 | 喂帧节奏不对。MediaRecorder 按到达时刻打时间戳，必须按真实帧率喂；脚本用「截止时刻排队」而不是每帧固定 sleep（后者会把 30fps 拖成 24fps） |
| 截图是上一帧 | canvas 是同步画的，合成器下一帧才提交 → 等两次 rAF（脚本已处理） |
| 截图是一条线 / 画布塌成 0 高 | 页面把首次 `fitStage` / `resize` 放在 rAF 里，而脚本一看到 `window.__film` 就截图 → 脚本现在会先等两帧、再等画布有尺寸（`clientWidth/Height > 8`）才开始；自己的页面也要在布局完成后再 `resize()` |
| 大视频拉不回来 | 几 MB 的 base64 塞在一次 CDP 返回值里会挂死 → 分块取回（脚本已处理，每块 512 KB） |
| 悬停 / 选中在动画里丢失 | 每帧重建几何体后，`S.hover` / `S.selected` 还指向旧对象 → 改指到 `obj.data` 对应的新对象 |
| `?u=` 不生效 | 导出脚本默认从第 0 帧开始画，会覆盖页面定格的那一帧 → 用 `--from/--to` 指定帧号 |
| 页面不显示、也没有报错 | 坐标里有 NaN（漏赋字段）。引擎会 `console.warn` 一次；导出脚本会把页面报错带在错误信息里 |
