# 配方：常用的场景构件与交互写法

每条都取自 `examples/` 里跑通了的代码，按需复制。引擎 API 的完整签名见 `scripts/soft3d.js` 顶部注释。

## 1. 数据 → 几何体：一条记录一个物体

```js
// 楼栋表：x、z 是中心（米），fl 层数，w 面宽，d 进深。data 是点开之后给用户看的信息。
const TOWERS = [{ id: "1#", x: -150, z: 62, fl: 24, w: 34, d: 18, units: "两梯四户", area: "89–118㎡", price: 23600 }, /* … */];

function tower(b) {
  const h = b.fl * 3;
  return S3.group([
    S3.box({ x: b.x, z: b.z, w: b.w, d: b.d, y: 0, h, color: wall, deco: windows }),   // 主体
    S3.box({ x: b.x, z: b.z, w: b.w + 0.9, d: b.d + 0.9, y: h, h: 1.1, color: accent }) // 女儿墙
  ], { data: Object.assign({ kind: "tower", name: b.id + " 栋" }, b) });               // data 里带上原始记录
}
scene.objects = TOWERS.map(tower);
```

- `data` 里放原始记录：命中之后要显示什么都从 `o.data` 取，不用再查表。
- **每帧从数据重建整个数组**（`scene.objects = …`）是推荐做法：几百到两三千个物体，构造耗时可忽略，比维护增量简单得多。

## 2. 窗格：`grid` + 远处自动降级

```js
const deco = (ctx, ps, info) => {
  const f = info.f, across = f.axis === "z+" || f.axis === "z-" ? b.w : b.d;     // 这个面是宽面还是深面
  // ps 是这个面投影后的四个角（左下、右下、右上、左上）；cell(i, j) 返回颜色或 null
  if (!S3.grid(ctx, ps, Math.round(across / 4.2), Math.round(h / 3), (i, j) => isLit(i, j) ? lit : glass, null)) {
    ctx.fillStyle = S3.css(S3.mix(wall, glass, 0.5), 0.55); ctx.fill();           // 格子 < 2.5px：改铺一条淡玻璃色
  }
};
S3.box({ x, z, w, d, h, color: wall, deco });
```

- `ps` 用的是上一步 `fill()` 留下的路径，所以降级时直接 `ctx.fill()` 就是整个面。
- `info` = `{ o, f, proj, S }`；`info.proj([x, y, z])` 可以在装饰里把任意世界坐标投到屏幕。
- 栏板横带：`S3.grid(ctx, ps, 1, rows, () => rail, [0, 0.56])`——`inset` 给 `[横向, 纵向]`。

## 3. 组合体：树、路灯、车

```js
function tree(x, z, s) {
  return S3.group([
    S3.cylinder({ x, z, r: 0.45 * s, y: 0, h: 2.2 * s, seg: 5, color: trunk }),
    S3.cone({ x, z, r: 2.7 * s, y: 1.5 * s, h: 2.7 * s, seg: 6, color: leafDark, apexDown: true }),   // 倒锥 = 树冠下半截
    S3.cone({ x, z, r: 2.7 * s, y: 4.2 * s, h: 3.4 * s, seg: 6, color: leaf })
  ], {});
}
function lamp(x, z) {
  return S3.group([S3.cylinder({ x, z, r: 0.16, h: 6, seg: 5, color: gray }), S3.box({ x, z, w: 1.1, d: 0.5, y: 5.9, h: 0.45, color: white })], {});
}
function car(x, z, alongX, color) {
  const w = alongX ? 4.4 : 1.8, d = alongX ? 1.8 : 4.4, cw = alongX ? 2.3 : 1.55, cd = alongX ? 1.55 : 2.3;
  return S3.group([
    S3.box({ x, z, w, d, y: 0.3, h: 0.95, color }),                                             // 车身
    S3.box({ x, z, w: cw, d: cd, y: 1.25, h: 0.65, color: S3.mix(color, [255, 255, 255], 0.35) }) // 车顶
  ], {});
}
```

`seg` 小（5–8）面就少；远处的东西不必用 16 段圆。双坡屋顶用 `S3.face()` 手拼四个三角 / 梯形面（见 estate.html 的 `gable`），注意绕向。

## 4. 会动的东西：位置是 clock 的函数

```js
// 主路两条车道对开。位置由 clock（秒）决定，循环取模——循环点上不会跳变。
for (let i = 0; i < 9; i++) {
  const sp = 9 + (i % 3) * 2.5;
  objs.push(car(((i * 58 + clock * sp) % 500) - 250, 121.6, true, colors[i % 5]));        // 东 → 西
  objs.push(car(250 - ((i * 64 + 31 + clock * (sp - 1.5)) % 500), 126.4, true, colors[(i + 2) % 5]));   // 西 → 东
}
```

交互时 `clock` 来自 `performance.now()`；逐帧导出时 `clock = u × 片长`。几何体变了记得 `scene.touch()`（影子要重算）。

## 5. 悬停：高亮 + 其余变淡 + 十字底色 + 提示

```js
function colorOf(c) {                                   // color 写成函数，每帧按悬停状态取色
  if (!S.hover) return c.color;
  return c.obj === S.hover ? c.color : S3.mix(c.color, S3.hex(PAL.bg), 0.8);   // 其余柱子退到背景里
}
function crosshair(c) {                                 // 悬停十字：整行 + 整列淡淡的底色（贴地面，层号在地面之上、物体之下）
  return [
    S3.flat([[-X, c.wz - 0.5], [X, c.wz - 0.5], [X, c.wz + 0.5], [-X, c.wz + 0.5]], 0.004, PAL.hl, { alpha: 0.16, layer: 0.02 }),
    S3.flat([[c.wx - 0.5, -Z], [c.wx + 0.5, -Z], [c.wx + 0.5, Z], [c.wx - 0.5, Z]], 0.006, PAL.hl, { alpha: 0.11, layer: 0.02 })
  ];
}
function draw() {
  const hv = S.hover, sel = S.selected;
  scene.objects = deck().concat(hv && hv.data ? crosshair(hv.data) : [], CELLS.map(tower));
  if (hv) S.hover = hv.data.obj;                        // 几何体每帧重建，悬停 / 选中的引用要改指到新的那一份
  if (sel) S.selected = sel.data.obj;
  scene.render();
}
let lastHover = null;
S3.attachControls(canvas, scene, {
  onHover(o, x, y) {
    showTip(o && o.data, x, y);                         // HTML 浮层跟着鼠标走
    if (o !== lastHover) { lastHover = o; if (!raf) draw(); }   // 对象变了才重建；引擎已经把 S.hover 设好了
  }
});
```

引擎自带的高亮是「混入 26% 白色」，只对非贴地面生效。「其余变淡」一定要把颜色混向**当前底色**，浅色 / 深色主题才都对。

截图 / 回归时用 `?hover=2026-06-17` 这种 URL 参数复现悬停画面，不必模拟鼠标。

## 6. 磨砂玻璃（半透明）

```js
const o = S3.box({ x, z, w, d, h, color, top, noStroke: true, alpha: 0.5, topAlpha: 0.9 });
for (const f of o.faces) if (f.axis) f.alpha = f.axis[0] === "z" ? 0.74 : 0.46;   // 正对镜头的一对侧面更实
```

档位越高越实（高柱子看着才「重」）。描边要去掉（`noStroke`），否则半透明面上会浮出深色边。

## 7. 标签：贴着靠近镜头的边、太挤就抽稀

```js
function syncLabels() {
  const p = S3.makeProjector(S.cam, S.W, S.H);
  const zEdge = p([0, 0, Z + 1.4]).y >= p([0, 0, -Z - 1.4]).y ? Z + 1.4 : -Z - 1.4;   // 哪条边离镜头近
  const ms = MONTHS.map((m) => ({ m, x: p([m.col + 1.5 - WEEKS / 2, 0, zEdge]).x })).sort((a, b) => a.x - b.x);   // 按屏幕 x 排序
  S.labels = [];
  let last = -1e9;                                                                                                   // 离上一个保留的标签不到 34px 就不画
  for (const e of ms) if (e.x - last >= 34) { last = e.x; S.labels.push({ at: [e.m.col + 1.5 - WEEKS / 2, 0, zEdge], text: e.m.label, size: 10, align: "center", dx: 0, dot: false }); }
}
const rawRender = scene.render;
scene.render = () => { syncLabels(); rawRender(); };      // 引擎内部每次重绘（拖拽、悬停、镜头过渡）都先同步标签
```

楼栋名牌这类少量标签直接给 `{ at, text, bold, align: "center", dx: 0, dy: -9 }`；只在物体长出来之后再加（`k > 0.98`）。

## 8. 日夜切换

```js
const PAL = { day: { bg: "#e3ecf4", grass: "#93bf7d", /* … */ }, night: { bg: "#141b26", grass: "#243a2c", /* … */ } };
function setNight(on) {
  P = on ? PAL.night : PAL.day;          // 所有颜色都从 P 取，几何体每帧重建，换调色板 = 换画面
  document.body.classList.toggle("night", on);
  S.bg = P.bg;
  S.shadows = !on;                       // 夜里没有太阳投影
  if (!raf) draw();
}
```

夜景的窗：`hash(i * 131 + j * 17 + seed) < 0.56 ? glassLit : glass`——同一种子，每次打开亮灯的窗都一样。

## 9. 日照推移

```js
// 6 点从东边（+x）升起，12 点在南边（+z）最高，18 点在西边落下。返回「指向太阳」的单位向量。
function sunAt(hour) {
  const a = ((hour - 6) / 12) * Math.PI, e = Math.sin(a) * 1.05;
  return [Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a) * 0.8 + 0.05];
}
scene.setLight(sunAt(hour));
```

配一个 `<input type="range">` 滑块；程序设置时刻时（动画在跑）记得同步滑块的值。

## 10. 生长动画

```js
const k = S3.easeInOut(clamp01((g - i * 0.055) / 0.42));   // 第 i 栋晚一点开始，各自 0.42 的时长
const h = Math.max(1.2, b.fl * 3 * k);
if (k >= 0.999) parts.push(parapet, stairBox);             // 附属设施等长成了再出现
```

「从左到右一波」：`g0 = col / WEEKS * 0.6`，`k = easeInOut(clamp01((u - g0) / 0.4))`。

## 11. 点击 → 信息卡

```js
S3.attachControls(canvas, scene, {
  onSelect(o) { if (!o) { card.hidden = true; return; } card.innerHTML = renderCard(o.data); card.hidden = false; }
});
document.addEventListener("click", (e) => { if (e.target.closest(".card .x")) { card.hidden = true; scene.pick(null); scene.render(); } });
```

`scene.pick(obj)` 设选中（持续高亮），`scene.pick(null)` 取消。

## 12. 响应式与无障碍

- `fitCam` 在 `resize` 之后重算（`home()` 每次都调 `fitCam`，`pad` 要把 UI 面板占的地方留出来）。
- **窄屏别让面板盖住主体**（960 宽时一块 236px 的侧栏会压住场景的西半边）。两种做法：
  - 收成按钮（estate.html）：`matchMedia("(max-width: 1099px)")` → `body.compact`，面板 `display:none`，留一个「控制面板」按钮，点开时浮在画面上。
  - 面板常驻时让场景让位：先 fit 到「扣掉面板的区域」，再把注视点沿屏幕右方向平移半个面板宽（已用 node 验证：平移量精确，整体近似居中）：

    ```js
    const PANEL = 262;                                                        // 面板宽 + 边距
    const cam = S3.fitCam(preset, BOUNDS, S.W - PANEL, S.H, 34);              // 装进面板右边的区域
    const k = (S.H / 2) / Math.tan(cam.fov * Math.PI / 360) / cam.dist;       // 注视点深度处 1 世界单位 = k 像素
    const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw), half = PANEL / 2;
    cam.target = [cam.target[0] - cy * half / k, cam.target[1], cam.target[2] + sy * half / k];   // 屏幕右方向 = (cos yaw, 0, −sin yaw)
    ```
- canvas 加 `tabindex="0"` 和 `aria-label`。`attachControls` 自带键盘：方向键旋转（Shift + 方向键平移）、`+` / `-` 缩放、`0` 或双击复位。
- `reducedMotion()` 回调返回 `matchMedia("(prefers-reduced-motion: reduce)").matches` 时，镜头过渡瞬时完成、`fly()` 直接跳到终点。
