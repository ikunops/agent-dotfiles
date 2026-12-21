/* soft3d.js —— 零依赖的「软件 3D」小引擎（Canvas 2D）
 *
 * 适用：几百到几千个面、要能转能点、要能逐帧出图的立体场景 / 模型。
 * 不适用：上万个面、需要真实材质与光影——那种直接上 three.js。
 *
 * 坐标约定：世界 Y 轴朝上，单位就是你的业务单位（米、格……）。
 * 相机是转台式的：绕 target 点用 yaw（水平角）、pitch（俯仰角，0 = 平视，π/2 = 正俯视）、dist（距离）描述，
 * fov 是垂直视场角（度）。这套参数足以表达从「人视」到「鸟瞰」再到「顶视」的所有常用机位。
 *
 * 一条流水线，每帧都一样：
 *   相机 → 把顶点转到相机空间 → 背面剔除 → 按深度从远到近排（先分层，层内按锚点深度）→ 逐面填色描边 → 记下画过的面供命中测试。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.Soft3D = api;
})(typeof window !== "undefined" ? window : null, function () {
  "use strict";
  const TAU = Math.PI * 2;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm3 = (v) => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };

  /* ---------- 小工具 ---------- */
  // rng 带种子的伪随机（mulberry32）。场景布置要「每次打开长得一样」，Math.random 做不到；
  // 逐帧出图更不行——第 37 帧重新随机一遍，导出的视频会抖。
  function rng(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const hex = (s) => [parseInt(s.slice(1, 3), 16), parseInt(s.slice(3, 5), 16), parseInt(s.slice(5, 7), 16)];
  const scale = (c, k) => [clamp(Math.round(c[0] * k), 0, 255), clamp(Math.round(c[1] * k), 0, 255), clamp(Math.round(c[2] * k), 0, 255)];
  const mix = (a, b, t) => [Math.round(lerp(a[0], b[0], t)), Math.round(lerp(a[1], b[1], t)), Math.round(lerp(a[2], b[2], t))];
  const css = (c, a) => (a == null || a >= 1 ? "rgb(" + c[0] + "," + c[1] + "," + c[2] + ")" : "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a.toFixed(3) + ")");

  /* ---------- 相机 ---------- */
  const DEFAULT_CAM = { yaw: 0.6, pitch: 0.62, dist: 600, fov: 38, target: [0, 0, 0], ortho: false };
  function clampCam(c) {
    return {
      yaw: +c.yaw || 0,
      pitch: clamp(+c.pitch || 0, 0.04, 1.52),        // 不许钻到地面以下，也不许正好竖直（竖直时水平拖拽方向会突变的边界情形没必要处理）
      dist: clamp(+c.dist || 100, 3, 1e6),
      fov: clamp(+c.fov || 40, 8, 120),
      target: Array.isArray(c.target) ? c.target.slice() : [0, 0, 0],
      ortho: !!c.ortho
    };
  }
  // lerpCam 两个机位之间插值。yaw 走最短弧（350° → 10° 不该倒转一整圈）；
  // dist 按对数插值——推拉镜头时「远近的变化率」才是匀速的，线性插值在远端会显得一顿一顿。
  function lerpCam(a, b, t) {
    let dy = (b.yaw - a.yaw) % TAU;
    if (dy > Math.PI) dy -= TAU;
    if (dy < -Math.PI) dy += TAU;
    return {
      yaw: a.yaw + dy * t, pitch: lerp(a.pitch, b.pitch, t),
      dist: Math.exp(lerp(Math.log(a.dist), Math.log(b.dist), t)), fov: lerp(a.fov, b.fov, t),
      target: [lerp(a.target[0], b.target[0], t), lerp(a.target[1], b.target[1], t), lerp(a.target[2], b.target[2], t)],
      ortho: a.ortho
    };
  }
  // makeProjector 把「相机 + 视口」变成 project(p) → { x, y, depth, k }。
  // x、y 是 CSS 像素；depth 越小离镜头越近；k = 这个深度上 1 个世界单位占几个像素（线宽、字号、判断细节值不值得画都要用）。
  function makeProjector(cam, w, h) {
    const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw), cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    const t = cam.target, dist = cam.dist, f = (h / 2) / Math.tan((cam.fov * Math.PI / 180) / 2), s = f / dist;
    const toCam = (p) => {
      const x = p[0] - t[0], y = p[1] - t[1], z = p[2] - t[2];
      const x1 = x * cy - z * sy, z1 = x * sy + z * cy;
      return [x1, y * cp - z1 * sp, dist - (y * sp + z1 * cp)];
    };
    const rot = (v) => { const x1 = v[0] * cy - v[2] * sy, z1 = v[0] * sy + v[2] * cy; return [x1, v[1] * cp - z1 * sp, v[1] * sp + z1 * cp]; };
    const fromCam = (c) => {
      if (cam.ortho) return { x: w / 2 + c[0] * s, y: h / 2 - c[1] * s, depth: c[2], k: s };
      const k = f / c[2];
      return { x: w / 2 + c[0] * k, y: h / 2 - c[1] * k, depth: c[2], k };
    };
    const project = (p) => fromCam(toCam(p));
    project.toCam = toCam; project.rot = rot; project.fromCam = fromCam;
    return project;
  }
  // fitCam 调 dist，让包围盒在视口里放得下（四周留 pad 像素）。透视下 dist 和成像大小不是严格反比，所以迭代几次。
  function fitCam(cam, bounds, w, h, pad) {
    pad = pad == null ? 24 : pad;
    const out = clampCam(cam), cs = [];
    for (const x of [bounds[0][0], bounds[1][0]]) for (const y of [bounds[0][1], bounds[1][1]]) for (const z of [bounds[0][2], bounds[1][2]]) cs.push([x, y, z]);
    for (let i = 0; i < 8; i++) {
      const p = makeProjector(out, w, h);
      let r = 0;
      for (const c of cs) { const q = p(c); r = Math.max(r, Math.abs(q.x - w / 2) / Math.max(1, w / 2 - pad), Math.abs(q.y - h / 2) / Math.max(1, h / 2 - pad)); }
      if (Math.abs(r - 1) < 0.004) break;
      out.dist = clamp(out.dist * r, 3, 1e6);
    }
    return out;
  }
  // camAt 关键帧之间的任意时刻的机位（纯函数，不依赖时钟）。keys = [{ t: 0..1, cam, ease? }] 按 t 升序。
  // 交互播放和逐帧导出都走它：导出时只要把帧号换成 t，画面就和播放时逐帧一致。
  function camAt(keys, t) {
    if (t <= keys[0].t) return clampCam(keys[0].cam);
    for (let i = 1; i < keys.length; i++) {
      if (t <= keys[i].t) {
        const a = keys[i - 1], b = keys[i], u = (t - a.t) / (b.t - a.t);
        return lerpCam(clampCam(a.cam), clampCam(b.cam), (b.ease || easeInOut)(u));
      }
    }
    return clampCam(keys[keys.length - 1].cam);
  }

  /* ---------- 几何体 ----------
   * 每个几何体 = { faces:[{ pts:[[x,y,z]…], color:[r,g,b] | (o)=>[r,g,b], kind, deco?, alpha?, flat? }], anchor:[x,y,z], layer, data, shadow }
   * 顶点一律按「从外面看逆时针」给。相机空间里法线的 z 分量 > 0 就是朝着镜头——这就是背面剔除，也是光照要的法线。
   */
  const face = (pts, color, extra) => Object.assign({ pts, color }, extra || {});
  // obj 是所有几何体的底：faces + anchor（排序、影子用的锚点，一般是底面中心）+ layer（越大越晚画）。
  function obj(faces, anchor, extra) {
    const o = Object.assign({ faces, anchor, layer: 1 }, extra || {});
    // box / cylinder / cone 没给 layer 时传进来的是 undefined，不能让它把默认值冲掉——
    // 否则立体物会掉到第 0 层和地面同层，一片稍晚画的地面就能把它盖住。
    if (o.layer == null) o.layer = 1;
    return o;
  }
  // box 长方体：x、z 是中心，w 沿 x，d 沿 z，y 是底，h 是高。只给顶面和四个侧面（底面永远看不见，省 1/6 的面）。
  // 材质开关：alpha / topAlpha = 半透明（磨砂玻璃，柱状图、水晶体那种感觉）；noStroke = 不描深色边。默认不透明、描边。
  // color / side / top 都可以是函数 (o) => [r,g,b]，每帧按对象状态取色（悬停变亮、选中变色就是这么做的）。
  function box(o) {
    const x = o.x, z = o.z, w = o.w, d = o.d, y = o.y || 0, h = o.h, y1 = y + h;
    const x0 = x - w / 2, x1 = x + w / 2, z0 = z - d / 2, z1 = z + d / 2, c = o.color, side = o.side || c;
    const mat = {};
    if (o.deco) mat.deco = o.deco;
    if (o.alpha != null) mat.alpha = o.alpha;
    if (o.noStroke) mat.noStroke = true;
    const topMat = o.topAlpha != null ? { alpha: o.topAlpha } : {};
    if (o.noStroke) topMat.noStroke = true;
    const faces = [
      face([[x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0]], o.top || c, Object.assign({ kind: "top" }, topMat)),
      face([[x0, y, z1], [x1, y, z1], [x1, y1, z1], [x0, y1, z1]], side, Object.assign({ kind: "side", axis: "z+" }, mat)),
      face([[x1, y, z0], [x0, y, z0], [x0, y1, z0], [x1, y1, z0]], side, Object.assign({ kind: "side", axis: "z-" }, mat)),
      face([[x1, y, z1], [x1, y, z0], [x1, y1, z0], [x1, y1, z1]], side, Object.assign({ kind: "side", axis: "x+" }, mat)),
      face([[x0, y, z0], [x0, y, z1], [x0, y1, z1], [x0, y1, z0]], side, Object.assign({ kind: "side", axis: "x-" }, mat))
    ];
    return obj(faces, [x, y, z], { id: o.id, layer: o.layer, data: o.data, shadow: o.shadow });
  }
  // cylinder 圆柱 / 棱柱：seg = 6 就是六棱柱。树干、灯杆、水塔、花坛都用它。
  function cylinder(o) {
    const seg = o.seg || 8, faces = [];
    const ring = (yy) => { const a = []; for (let i = 0; i < seg; i++) { const t = (-i / seg) * TAU; a.push([o.x + Math.cos(t) * o.r, yy, o.z + Math.sin(t) * o.r]); } return a; };
    const lo = ring(o.y || 0), hi = ring((o.y || 0) + o.h);
    faces.push(face(hi, o.top || o.color, { kind: "top" }));
    for (let i = 0; i < seg; i++) faces.push(face([lo[i], lo[(i + 1) % seg], hi[(i + 1) % seg], hi[i]], o.color, { kind: "side" }));
    return obj(faces, [o.x, o.y || 0, o.z], { id: o.id, layer: o.layer, data: o.data, shadow: o.shadow });
  }
  // cone 圆锥：apex 朝上；apexDown: true 就是倒锥（树冠下半截）。不画底面。
  function cone(o) {
    const seg = o.seg || 7, faces = [];
    const top = !o.apexDown, r = o.r, y0 = o.y || 0, y1 = y0 + o.h, ring = [];
    for (let i = 0; i < seg; i++) { const t = (-i / seg) * TAU; ring.push([o.x + Math.cos(t) * r, top ? y0 : y1, o.z + Math.sin(t) * r]); }
    const apex = [o.x, top ? y1 : y0, o.z];
    for (let i = 0; i < seg; i++) faces.push(face(top ? [ring[i], ring[(i + 1) % seg], apex] : [ring[(i + 1) % seg], ring[i], apex], o.color, { kind: "side" }));
    return obj(faces, [o.x, y0, o.z], { id: o.id, layer: o.layer, data: o.data, shadow: o.shadow });
  }
  // flat 贴地多边形：道路、草坪、水面、铺装。pts 是 [[x,z],…]，绕向随便给（这里按法线自动校正成朝上），
  // 整块总在立起来的东西之前画。
  function flat(pts, y, color, extra) {
    return obj([face(upward(pts.map((p) => [p[0], y, p[1]])), color, Object.assign({ kind: "flat", flat: true }, extra || {}))], [pts[0][0], y, pts[0][1]],
      { layer: (extra && extra.layer) || 0, id: extra && extra.id, data: extra && extra.data, shadow: false });
  }
  // upward 把水平多边形的顶点排成「法线朝上」的绕向。从外面看逆时针这个约定对水平面最容易搞反，
  // 搞反的后果是整块面被当成背面直接不画——所以不靠人记，在这里按叉积校正。
  function upward(pts) {
    const n = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]));
    return n[1] >= 0 ? pts : pts.slice().reverse();
  }
  // group 把几个几何体并成一个（一栋楼 = 主体 + 阳台 + 出屋顶的楼梯间）。并成一个才能整体高亮、整体命中、内部各面按深度自排序。
  function group(list, extra) {
    const faces = [], a = list[0].anchor;
    for (const o of list) for (const f of o.faces) faces.push(f);
    return obj(faces, a, Object.assign({ layer: 1 }, extra || {}));
  }

  // grid 在一个四边形面上铺 cols × rows 个小格（窗户、层线、货架格）。四个角点按「左下、右下、右上、左上」给，
  // 小格用双线性插值定位，所以面是斜的、有透视时格子也跟着斜。
  // cell(u0, v0, u1, v1, i, j) 返回颜色数组或 null（null = 这格不画）。inset 是格子四周留白占格子的比例，
  // 可以给一个数（横竖同）或 [横向, 纵向]。格子小于 about 2.5px 时直接不画并返回 false——
  // 远处强行画窗格只会出摩尔纹，调用方据此改成铺一条淡淡的整体色带。
  function grid(ctx, ps, cols, rows, cell, inset) {
    const iv = Array.isArray(inset) ? inset : [inset, inset];
    const ix = iv[0] == null ? 0.22 : iv[0], iy = iv[1] == null ? 0.26 : iv[1];
    const P = (u, v) => { const a = [lerp(ps[0][0], ps[1][0], u), lerp(ps[0][1], ps[1][1], u)], b = [lerp(ps[3][0], ps[2][0], u), lerp(ps[3][1], ps[2][1], u)]; return [lerp(a[0], b[0], v), lerp(a[1], b[1], v)]; };
    const ew = Math.hypot(ps[1][0] - ps[0][0], ps[1][1] - ps[0][1]) / cols, eh = Math.hypot(ps[3][0] - ps[0][0], ps[3][1] - ps[0][1]) / rows;
    if (ew < 2.5 || eh < 2) return false;
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
      const c = cell(i, j);
      if (!c) continue;
      const v0 = (j + iy) / rows, v1 = (j + 1 - iy * 0.45) / rows, u0 = (i + ix) / cols, u1 = (i + 1 - ix) / cols;
      const q = [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)];
      ctx.beginPath(); ctx.moveTo(q[0][0], q[0][1]); ctx.lineTo(q[1][0], q[1][1]); ctx.lineTo(q[2][0], q[2][1]); ctx.lineTo(q[3][0], q[3][1]); ctx.closePath();
      ctx.fillStyle = typeof c === "string" ? c : css(c); ctx.fill();
    }
    return true;
  }

  /* ---------- 场景 ---------- */
  function pointIn(x, y, ps) {
    let inside = false;
    for (let i = 0, j = ps.length - 1; i < ps.length; j = i++) {
      const a = ps[i], b = ps[j];
      if ((a[1] > y) !== (b[1] > y) && x < ((b[0] - a[0]) * (y - a[1])) / (b[1] - a[1] || 1e-9) + a[0]) inside = !inside;
    }
    return inside;
  }
  function hull2(pts) {
    const p = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lo = [], up = [];
    for (const q of p) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
    for (let i = p.length - 1; i >= 0; i--) { const q = p[i]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
    lo.pop(); up.pop();
    return lo.concat(up);
  }
  // buildShadows 把每个几何体的影子投到它自己脚下的水平面上：所有顶点沿光线方向落到地面，取凸包。
  // 这是最便宜的影子——影子只落在地上、不会爬到别的楼上，但楼栋日照、树影这种「看个意思」的效果足够了。
  function buildShadows(objects, light) {
    if (light[1] < 0.12) return null;      // 太阳贴着地平线：影子拉到无穷远，不画
    const faces = [];
    for (const o of objects) {
      if (o.shadow === false || o.layer < 1) continue;
      const g = o.anchor[1], pts = [];
      for (const f of o.faces) for (const p of f.pts) { const t = (p[1] - g) / light[1]; pts.push([p[0] - light[0] * t, p[2] - light[2] * t]); }
      if (pts.length < 3) continue;
      const h = hull2(pts);
      if (h.length >= 3) faces.push(face(upward(h.map((q) => [q[0], g + 0.02, q[1]])), [20, 28, 44], { kind: "flat", flat: true, alpha: 0.2 }));
    }
    // batch：所有影子合成一条路径一次填充。逐个填的话，相邻两栋楼的影子凸包一重叠，重叠处会叠成更深的方块。
    return faces.length ? obj(faces, [0, 0, 0], { layer: 0.5, shadow: false, batch: true }) : null;
  }

  // clipNear 把相机空间的多边形裁到镜头前方（depth ≥ near）。镜头贴得很近或钻进一个面里时，这个面总有一两个
  // 顶点跑到了镜头后面，透视除法会把它们翻到画面对面去。「有一个角在身后就整面不画」是下策：
  // 人视机位脚下那块地面永远有角在身后，不画就露出一个洞。近平面在相机空间里是一个平面，所以裁剪是精确的。
  function clipNear(cs, near) {
    const out = [];
    for (let i = 0; i < cs.length; i++) {
      const a = cs[i], b = cs[(i + 1) % cs.length], da = a[2] - near, db = b[2] - near;
      if (da >= 0) out.push(a);
      if ((da >= 0) !== (db >= 0)) { const t = da / (da - db); out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, near]); }
    }
    return out;
  }

  function createScene(canvas, opts) {
    opts = opts || {};
    const ctx = canvas.getContext("2d");
    const S = {
      cam: clampCam(opts.cam || DEFAULT_CAM), light: norm3(opts.light || [-0.55, 1, 0.4]),
      ambient: opts.ambient == null ? 0.58 : opts.ambient, bg: opts.bg || null,
      objects: [], labels: [], hits: [], near: 0.6, shadows: opts.shadows !== false,
      hover: null, selected: null, proj: null, W: 1, H: 1
    };
    let shadowObj = null, shadowKey = "", warnedNaN = false;
    const warnNaN = () => { if (!warnedNaN) { warnedNaN = true; console.warn("soft3d: 有几何体的坐标是 NaN / undefined，已跳过。多半是数据里漏赋了位置或高度字段。"); } };
    function resize() {
      const dpr = Math.min(2.5, window.devicePixelRatio || 1);
      S.W = Math.max(1, Math.round(canvas.clientWidth || canvas.width));
      S.H = Math.max(1, Math.round(canvas.clientHeight || canvas.height));
      const pw = Math.round(S.W * dpr), ph = Math.round(S.H * dpr);
      if (canvas.width !== pw) canvas.width = pw;
      if (canvas.height !== ph) canvas.height = ph;
      return dpr;
    }
    function poly(ps) {
      ctx.beginPath(); ctx.moveTo(ps[0][0], ps[0][1]);
      for (let i = 1; i < ps.length; i++) ctx.lineTo(ps[i][0], ps[i][1]);
      ctx.closePath();
    }
    resize();                                   // 创建时就把视口量好：fitCam 要用 S.W / S.H，不能等到第一次 render
    function render() {
      const dpr = resize();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, S.W, S.H);
      if (S.bg) { ctx.fillStyle = S.bg; ctx.fillRect(0, 0, S.W, S.H); }
      const proj = makeProjector(S.cam, S.W, S.H);
      S.proj = proj;
      const L = norm3(proj.rot(S.light));
      if (S.shadows) {
        const key = S.light.join(",") + "#" + S.objects.length + "#" + (S.version || 0);
        if (key !== shadowKey) { shadowObj = buildShadows(S.objects, S.light); shadowKey = key; }
      } else { shadowObj = null; shadowKey = ""; }          // 关掉影子时把键也清掉，下次打开才会重算
      const all = shadowObj ? [shadowObj].concat(S.objects) : S.objects;
      // 先分层（地面 → 影子 → 立体物），层内一律按锚点深度从远到近——不透明和半透明都一样。
      // 半透明也从远到近：近处的柱子最后画，边界才不会被远处的面糊掉（实测：从近到远画，边缘锐度掉到一半）。
      // 代价是「密集处越叠越深」不会自然发生，需要靠每档自己的 alpha 和柱宽来表现密度。
      const order = all.map((o) => ({ o, d: proj.toCam(o.anchor)[2] })).sort((a, b) => (a.o.layer || 0) - (b.o.layer || 0) || b.d - a.d);
      S.hits.length = 0;
      for (const { o } of order) {
        const hl = o === S.hover || o === S.selected, fs = [];
        for (const f of o.faces) {
          const cs0 = f.pts.map(proj.toCam);
          // 坐标里有 NaN / undefined 的面跳过并提醒（只提醒一次，免得刷屏）。不拦的话它会一路算到投影，
          // 表现是「这个东西莫名其妙不显示」而且没有任何报错——数据里漏赋一个位置 / 高度字段就是这样。
          if (!Number.isFinite(cs0[0][0] + cs0[0][1] + cs0[0][2])) { warnNaN(); continue; }
          // 背面剔除看原多边形的法线（绕向不会被裁剪改变，所以先后无所谓）；
          // 裁剪放在投影之前：一旦做了透视除法，「在镜头前面」就不再是线性的了。
          const n = cross(sub(cs0[1], cs0[0]), sub(cs0[2], cs0[0]));
          if (n[2] <= 0) continue;                                   // 背面
          const cs = clipNear(cs0, S.near);
          if (cs.length < 3) continue;                               // 整面都在镜头后面
          const clipped = cs.length !== cs0.length;
          let d = 0;
          const ps = cs.map((c) => { d += c[2]; const p = proj.fromCam(c); return [p.x, p.y]; });
          fs.push({ f, ps, d: d / cs.length, n: norm3(n), deco: !clipped });
        }
        fs.sort((a, b) => b.d - a.d);
        if (o.batch) {                                   // 合并填充（影子）：一条路径、一次 fill，重叠处不叠色
          const f0 = fs[0] && fs[0].f;
          if (f0) {
            ctx.beginPath();
            for (const { ps } of fs) { ctx.moveTo(ps[0][0], ps[0][1]); for (let i = 1; i < ps.length; i++) ctx.lineTo(ps[i][0], ps[i][1]); ctx.closePath(); }
            ctx.fillStyle = css(f0.color, f0.alpha); ctx.fill();
          }
          continue;
        }
        for (const { f, ps, n, deco } of fs) {
          const base = typeof f.color === "function" ? f.color(o) : f.color;
          const lum = f.flat ? 1 : S.ambient + (1 - S.ambient) * Math.max(0, n[0] * L[0] + n[1] * L[1] + n[2] * L[2]);
          const col = hl && !f.flat ? mix(scale(base, lum), [255, 255, 255], 0.26) : scale(base, lum);
          // noFill：这个面不画底色，完全交给 deco 自己画（透明玻璃、渐变、贴图这类自定义材质）。
          // noFill 面会给 deco 一条现成的路径（deco 只设 fillStyle 再 fill / stroke）；普通面的 deco 画在底色之上。
          // 命中测试两种都照常记录，所以「看得见的地方就能点中」不受影响。
          if (!f.noFill) {
            poly(ps);
            ctx.fillStyle = css(col, f.alpha);
            ctx.fill();
            if (f.flat) { ctx.strokeStyle = ctx.fillStyle; ctx.lineWidth = 1; ctx.stroke(); }   // 同色描边盖住相邻地面块之间的抗锯齿缝
            else if (!f.noStroke) { ctx.strokeStyle = css(scale(base, 0.5), 0.5); ctx.lineWidth = 0.6; ctx.stroke(); }
            // 窗格这类装饰是按「四个角点」双线性插值铺的；面被近平面裁过之后角点就不是原来那四个了，铺出来会错位，所以不铺。
            if (f.deco && deco) f.deco(ctx, ps, { o, f, proj, S });
          } else if (f.deco && deco) {
            poly(ps);
            f.deco(ctx, ps, { o, f, proj, S });
          }
          if (o.data && !f.flat) S.hits.push({ ps, o });
        }
      }
      // 标签最后画：它不是贴在面上的，永远面向镜头。
      const ls = S.labels.map((l) => ({ l, p: proj(l.at) })).filter((x) => x.p.depth > S.near && Number.isFinite(x.p.x)).sort((a, b) => b.p.depth - a.p.depth);
      for (const { l, p } of ls) {
        const size = l.size || 12;
        if (l.dot !== false) { ctx.beginPath(); ctx.arc(p.x, p.y, 2.4, 0, TAU); ctx.fillStyle = l.color || "#1f2937"; ctx.fill(); }
        if (l.text) {
          ctx.font = (l.bold ? "600 " : "") + size + 'px "Segoe UI","Microsoft YaHei",sans-serif';
          ctx.textAlign = l.align || "left"; ctx.textBaseline = "middle";
          ctx.lineWidth = 3; ctx.strokeStyle = l.halo || "rgba(255,255,255,.82)"; ctx.lineJoin = "round";
          ctx.strokeText(l.text, p.x + (l.dx == null ? 7 : l.dx), p.y + (l.dy || 0));
          ctx.fillStyle = l.color || "#1f2937";
          ctx.fillText(l.text, p.x + (l.dx == null ? 7 : l.dx), p.y + (l.dy || 0));
        }
      }
    }
    return {
      S, render, resize,
      set objects(v) { S.objects = v; shadowKey = ""; },
      get objects() { return S.objects; },
      // touch 几何变了（楼在长高、车在动）之后调一下，影子会重算。
      touch() { shadowKey = ""; },
      setLight(l) { S.light = norm3(l); },
      hitTest(x, y) { for (let i = S.hits.length - 1; i >= 0; i--) if (pointIn(x, y, S.hits[i].ps)) return S.hits[i].o; return null; },
      pick(obj) { S.selected = obj; }
    };
  }

  /* ---------- 交互 ---------- */
  // attachControls 拖拽转（左键）、平移（右键 / Shift + 拖拽）、滚轮缩放、键盘方向键、双击回首页。
  // cb = { home(), onChange(), onHover(obj, x, y), onSelect(obj, x, y), reducedMotion() }
  function attachControls(canvas, scene, cb) {
    cb = cb || {};
    const S = scene.S;
    let target = clampCam(S.cam), raf = 0, down = null, anim = null, lastHover = null;
    const reduced = () => (cb.reducedMotion ? cb.reducedMotion() : false);
    function request() { if (!raf) raf = requestAnimationFrame(tick); }
    function tick() {
      raf = 0;
      if (anim) {
        const u = Math.min(1, (performance.now() - anim.t0) / anim.duration);
        S.cam = camAt(anim.keys, anim.ease ? anim.ease(u) : u);
        scene.render();
        if (u < 1) request(); else endAnim(true);
        if (cb.onChange) cb.onChange();
        return;
      }
      const done = Math.abs(target.yaw - S.cam.yaw) < 0.0008 && Math.abs(target.pitch - S.cam.pitch) < 0.0008 &&
        Math.abs(Math.log(target.dist / S.cam.dist)) < 0.0008 && target.target.every((v, i) => Math.abs(v - S.cam.target[i]) < 0.05);
      if (done) { S.cam = clampCam(target); scene.render(); return; }
      S.cam = lerpCam(S.cam, target, reduced() ? 1 : 0.22);
      scene.render();
      if (cb.onChange) cb.onChange();
      request();
    }
    const go = (cam) => { endAnim(false); target = clampCam(cam); request(); };     // 滚轮 / 键盘 / 拖拽改机位，同样算打断
    // 结束镜头动画：completed 为 true 是飞完了，false 是被打断。两种情况都要 resolve，调用方的 await 才不会永远挂着。
    function endAnim(completed) {
      if (!anim) return;
      const done = anim.done;
      anim = null; target = clampCam(S.cam);
      if (done) done(completed);
    }
    function pan(dx, dy) {
      const m = (2 * target.dist * Math.tan((target.fov * Math.PI / 180) / 2)) / Math.max(1, S.H);   // target 深度处 1 像素 = 多少世界单位
      const cy = Math.cos(target.yaw), sy = Math.sin(target.yaw);
      target.target = [target.target[0] - cy * dx * m - sy * dy * m, target.target[1], target.target[2] + sy * dx * m - cy * dy * m];
    }
    function local(ev) { const r = canvas.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; }
    canvas.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0 && ev.button !== 2) return;
      endAnim(false);
      down = { x: ev.clientX, y: ev.clientY, btn: ev.button, shift: ev.shiftKey, moved: false };
      try { canvas.setPointerCapture(ev.pointerId); } catch (e) { /* 老浏览器 */ }
      if (ev.button === 2) ev.preventDefault();
    });
    canvas.addEventListener("pointermove", (ev) => {
      if (!down) {
        const [x, y] = local(ev), hit = scene.hitTest(x, y);
        canvas.style.cursor = hit ? "pointer" : "grab";
        if (hit !== lastHover) { lastHover = hit; S.hover = hit; if (!raf) scene.render(); if (cb.onHover) cb.onHover(hit, x, y); }
        else if (hit && cb.onHover) cb.onHover(hit, x, y);
        return;
      }
      const dx = ev.clientX - down.x, dy = ev.clientY - down.y;
      if (!down.moved && Math.hypot(dx, dy) < 3) return;
      down.moved = true;
      if (down.btn === 2 || down.shift) pan(dx, dy);
      else { target.yaw -= dx * 0.0062; target.pitch = clamp(target.pitch + dy * 0.005, 0.04, 1.52); }
      down.x = ev.clientX; down.y = ev.clientY;
      if (S.hover) { S.hover = null; lastHover = null; if (cb.onHover) cb.onHover(null, 0, 0); }
      canvas.style.cursor = "grabbing";
      go(target);
    });
    const up = (ev) => {
      if (!down) return;
      const wasClick = !down.moved && down.btn === 0;
      down = null;
      canvas.style.cursor = "grab";
      if (wasClick) {
        const [x, y] = local(ev), hit = scene.hitTest(x, y);
        S.selected = hit;
        scene.render();
        if (cb.onSelect) cb.onSelect(hit, x, y);
      }
    };
    canvas.addEventListener("pointerup", up);
    canvas.addEventListener("pointercancel", () => { down = null; });
    canvas.addEventListener("pointerleave", () => { if (S.hover) { S.hover = null; lastHover = null; if (!raf) scene.render(); if (cb.onHover) cb.onHover(null, 0, 0); } });
    canvas.addEventListener("contextmenu", (ev) => ev.preventDefault());
    canvas.addEventListener("wheel", (ev) => {
      ev.preventDefault();
      const k = ev.ctrlKey || ev.metaKey ? 0.01 : 0.0013;
      go(Object.assign({}, target, { dist: clamp(target.dist * Math.exp(clamp(ev.deltaY, -120, 120) * k), 3, 1e6) }));
    }, { passive: false });
    canvas.addEventListener("dblclick", () => { if (cb.home) go(cb.home()); });
    canvas.addEventListener("keydown", (ev) => {
      const dx = ev.key === "ArrowLeft" ? -18 : ev.key === "ArrowRight" ? 18 : 0;
      const dy = ev.key === "ArrowUp" ? -18 : ev.key === "ArrowDown" ? 18 : 0;
      if (ev.key === "0" && cb.home) { ev.preventDefault(); go(cb.home()); return; }
      if ((ev.key === "+" || ev.key === "=") && !dx && !dy) { ev.preventDefault(); go(Object.assign({}, target, { dist: target.dist / 1.18 })); return; }
      if (ev.key === "-") { ev.preventDefault(); go(Object.assign({}, target, { dist: target.dist * 1.18 })); return; }
      if (!dx && !dy) return;
      ev.preventDefault();
      if (ev.shiftKey) pan(dx, dy);
      else { target.yaw -= dx * 0.0062; target.pitch = clamp(target.pitch + dy * 0.005, 0.04, 1.52); }
      go(target);
    });
    return {
      go,
      // fly 沿关键帧飞一遍（镜头漫游）。返回 Promise：飞完 resolve(true)，被用户拖拽或 stop() 打断 resolve(false)。
      fly(keys, duration) {
        return new Promise((res) => {
          anim = { keys: keys.map((k) => ({ t: k.t, cam: clampCam(k.cam), ease: k.ease })), t0: performance.now(), duration: duration || 6000, done: res };
          if (reduced()) { anim.duration = 1; }
          request();
        });
      },
      stop() { endAnim(false); },
      get flying() { return !!anim; }
    };
  }

  return { DEFAULT_CAM, clampCam, lerpCam, camAt, easeInOut, makeProjector, fitCam, clipNear, rng, hex, scale, mix, css, face, obj, box, cylinder, cone, flat, group, grid, hull2, pointIn, createScene, attachControls };
});
