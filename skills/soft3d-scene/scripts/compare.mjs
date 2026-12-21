// compare.mjs —— 把复刻图和参考图做逐像素对比（纯 node，自带最小 PNG 解码，不装包）
//
// 用法：node compare.mjs <参考图.png> <复刻图.png> [--blue-r=25] [--blue-lum=40]
//   两张图必须同尺寸（把复刻按参考图尺寸渲染，例如 capture-frames.mjs --w=705 --h=287）
// 输出：蓝色主体像素占比、主体区域 IoU、平均亮度差、亮度直方图、分左右两半的 IoU
//
// 判据（跑过一次实测的参考值）：
//   几何残差 < 1.5 px（用投影器拟合算，不在这里）；主体覆盖面积差 < 10%；
//   主体区域 IoU 65–75%；平均亮度差 < 8。达不到就先查数据分布和材质，别调机位。
import { readFileSync } from "node:fs";
import { inflateSync } from "node:zlib";

function readPNG(path) {
  const buf = readFileSync(path);
  let p = 8, w, h, bitDepth, colorType, interlace;
  const idat = [];
  while (p < buf.length) {
    const len = buf.readUInt32BE(p), type = buf.toString("latin1", p + 4, p + 8), data = buf.subarray(p + 8, p + 8 + len);
    if (type === "IHDR") { w = data.readUInt32BE(0); h = data.readUInt32BE(4); bitDepth = data[8]; colorType = data[9]; interlace = data[12]; }
    else if (type === "IDAT") idat.push(data);
    else if (type === "IEND") break;
    p += 12 + len;
  }
  if (bitDepth !== 8 || interlace !== 0) throw new Error("只支持 8 位非隔行 PNG：" + path);
  const ch = { 0: 1, 2: 3, 4: 2, 6: 4 }[colorType], raw = inflateSync(Buffer.concat(idat)), stride = w * ch, out = Buffer.alloc(w * h * 4);
  let prev = Buffer.alloc(stride);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], cur = Buffer.from(raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1)));
    for (let i = 0; i < stride; i++) {
      const a = i >= ch ? cur[i - ch] : 0, b = prev[i], c = i >= ch ? prev[i - ch] : 0;
      let v = cur[i];
      if (f === 1) v += a; else if (f === 2) v += b; else if (f === 3) v += (a + b) >> 1;
      else if (f === 4) { const pa = Math.abs(b - c), pb = Math.abs(a - c), pc = Math.abs(a + b - 2 * c); v += pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
      cur[i] = v & 255;
    }
    for (let x = 0; x < w; x++) { const o = (y * w + x) * 4, s = x * ch; out[o] = cur[s]; out[o + 1] = ch >= 3 ? cur[s + 1] : cur[s]; out[o + 2] = ch >= 3 ? cur[s + 2] : cur[s]; out[o + 3] = ch === 4 ? cur[s + 3] : 255; }
    prev = cur;
  }
  return { w, h, data: out };
}

const args = process.argv.slice(2);
const flag = (name, dflt) => { const hit = args.find((a) => a.startsWith("--" + name + "=")); return hit ? +hit.slice(name.length + 3) : dflt; };
const files = args.filter((a) => !a.startsWith("--"));
if (files.length < 2) { console.log("用法: node compare.mjs <参考图.png> <复刻图.png> [--blue-r=25] [--blue-lum=40]"); process.exit(1); }
const BLUE_R = flag("blue-r", 25), BLUE_L = flag("blue-lum", 40);
const A = readPNG(files[0]), B = readPNG(files[1]);
if (A.w !== B.w || A.h !== B.h) { console.log("尺寸不同（" + A.w + "x" + A.h + " vs " + B.w + "x" + B.h + "），先把复刻按参考图尺寸渲染"); process.exit(1); }
const { w, h } = A, lum = (d, i) => 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
const isBlue = (d, i) => lum(d, i) >= BLUE_L && d[i + 2] - d[i] >= BLUE_R;
const BUCKETS = [[0, 20], [20, 45], [45, 90], [90, 150], [150, 210], [210, 256]];
let blueA = 0, blueB = 0, both = 0, union = 0, sumAbs = 0, sumA = 0, sumB = 0;
const hist = BUCKETS.map(() => [0, 0]);
const region = (x0, x1) => { let a = 0, b = 0, bo = 0, un = 0; for (let y = 0; y < h; y++) for (let x = x0; x < x1; x++) { const i = (y * w + x) * 4, a1 = isBlue(A.data, i), b1 = isBlue(B.data, i); if (a1) a++; if (b1) b++; if (a1 && b1) bo++; if (a1 || b1) un++; } return { a, b, bo, un }; };
for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
  const i = (y * w + x) * 4, la = lum(A.data, i), lb = lum(B.data, i), a = isBlue(A.data, i), b = isBlue(B.data, i);
  if (a) blueA++; if (b) blueB++; if (a && b) both++; if (a || b) union++;
  sumAbs += Math.abs(la - lb); sumA += la; sumB += lb;
  for (let k = 0; k < BUCKETS.length; k++) { if (la >= BUCKETS[k][0] && la < BUCKETS[k][1]) hist[k][0]++; if (lb >= BUCKETS[k][0] && lb < BUCKETS[k][1]) hist[k][1]++; }
}
const n = w * h, pct = (v) => (100 * v / n).toFixed(2) + "%";
console.log("尺寸 " + w + "x" + h);
console.log("主体像素占比      参考 " + pct(blueA) + "  复刻 " + pct(blueB) + "  差 " + (100 * Math.abs(blueA - blueB) / n).toFixed(2) + " 个百分点");
console.log("主体区域重合度    IoU " + (100 * both / Math.max(1, union)).toFixed(1) + "%（参考有 " + (100 * both / Math.max(1, blueA)).toFixed(1) + "% 被覆盖）");
console.log("平均亮度          参考 " + (sumA / n).toFixed(2) + "  复刻 " + (sumB / n).toFixed(2) + "  平均绝对差 " + (sumAbs / n).toFixed(2));
console.log("亮度直方图（参考 | 复刻）：");
const names = ["<20（背景）", "20–45", "45–90", "90–150", "150–210", ">=210（高亮）"];
for (let k = 0; k < BUCKETS.length; k++) console.log("  " + names[k].padEnd(14) + pct(hist[k][0]).padStart(7) + " | " + pct(hist[k][1]).padStart(7));
const L = region(0, Math.round(w * 0.5)), R = region(Math.round(w * 0.5), w);
console.log("左半：主体 " + pct(L.a) + " vs " + pct(L.b) + "，IoU " + (100 * L.bo / Math.max(1, L.un)).toFixed(0) + "%");
console.log("右半：主体 " + pct(R.a) + " vs " + pct(R.b) + "，IoU " + (100 * R.bo / Math.max(1, R.un)).toFixed(0) + "%");
