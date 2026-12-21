// bench.mjs —— 量一量一个 soft3d 页面每帧的绘制调用量和渲染耗时（自有无头 Chrome + CDP，不依赖 playwright）
//
// 什么时候用：场景搭完想知道「离 60 fps 还有多远」「要不要降细节 / 换 three.js」。
// 页面需要挂出 window.__film = { count, render(i) }（和 capture-frames.mjs 同一个约定）。
//
// 用法：
//   node bench.mjs <页面.html|url>[?参数][,页面2…] [--w=1280] [--h=760]
// 例：
//   node bench.mjs examples/estate.html
//   node bench.mjs "examples/estate.html?cam=eye,examples/skyline.html?cam=top" --w=960 --h=600
//
// 数字怎么读（无头 Chrome 是软件光栅，真实浏览器有 GPU 加速只会更快）：
//   每帧绘制 = fill + stroke 次数。几千次小面填充在舒适区（约 2–8 ms）；到一两万次、或单个面很大时，软件光栅下撑不住 60 fps。
import { spawn } from "node:child_process";
import { rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { isAbsolute, resolve } from "node:path";

const CHROME = process.env.CHROME_PATH || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const args = process.argv.slice(2);
const flag = (name, dflt) => { const hit = args.find((a) => a.startsWith("--" + name + "=")); return hit ? +hit.slice(name.length + 3) : dflt; };
const pages = args.filter((a) => !a.startsWith("--")).flatMap((a) => a.split(","));
const W = flag("w", 1280), H = flag("h", 760);
if (!pages.length) { console.log("用法: node bench.mjs <页面.html|url>[?参数][,页面2…] [--w=1280] [--h=760]"); process.exit(1); }

const port = 9800 + Math.floor(Math.random() * 90);
const profile = resolve(tmpdir(), "soft3d-bench-" + process.pid);
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", "--allow-file-access-from-files",
  `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, `--window-size=${W},${H}`, "about:blank"], { stdio: "ignore" });
let ws, seq = 0;
const pending = new Map();
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
const js = async (expression) => {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result?.value;
};
try {
  let target = null;
  for (let i = 0; i < 60 && !target; i++) { await sleep(250); try { const l = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); target = l.find((t) => t.type === "page"); } catch { /* chrome 还没起来 */ } }
  if (!target) throw new Error("连不上无头 Chrome");
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error("CDP 连接失败")); });
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { const p = pending.get(d.id); pending.delete(d.id); d.error ? p.rej(new Error(d.error.message)) : p.res(d.result); } };
  await send("Page.enable"); await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  // 页面脚本跑之前先装上计数器：fill / stroke / fillText 各调用了多少次
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `
    window.__calls = { fill: 0, stroke: 0, text: 0 };
    for (const k of ["fill", "stroke", "fillText"]) { const orig = CanvasRenderingContext2D.prototype[k]; CanvasRenderingContext2D.prototype[k] = function () { window.__calls[k === "fillText" ? "text" : k]++; return orig.apply(this, arguments); }; }` });
  for (const page of pages) {
    const i = page.indexOf("?"), name = i < 0 ? page : page.slice(0, i), q = i < 0 ? "" : page.slice(i + 1);
    const url = /^[a-z]+:\/\//i.test(name) ? name : "file:///" + resolve(name).replace(/\\/g, "/");
    await send("Page.navigate", { url: url + (q ? "?" + q + "&capture=1" : "?capture=1") });    // 和导出一样：不让页面自己播放
    let ok = false;
    for (let k = 0; k < 80 && !ok; k++) { await sleep(150); ok = await js("!!window.__film").catch(() => false); }
    if (!ok) { console.log(page + ": 页面没有挂出 window.__film（或页面报错了）"); process.exitCode = 1; continue; }
    const r = await js(`(function () {
      const f = window.__film, n = Math.max(1, f.count);
      f.render(0);
      const c0 = Object.assign({}, window.__calls), t0 = performance.now(), N = 40;     // 复制一份：计数器对象本身一直在变
      for (let i = 0; i < N; i++) f.render(Math.floor(i / N * n));          // 把整段动画均匀采 40 帧，取平均
      const c1 = Object.assign({}, window.__calls);
      return { ms: (performance.now() - t0) / N, fill: (c1.fill - c0.fill) / N, stroke: (c1.stroke - c0.stroke) / N, text: (c1.text - c0.text) / N };
    })()`);
    console.log(page + " @ " + W + "x" + H + ": " + r.ms.toFixed(1) + " ms/帧 · 每帧绘制 " + Math.round(r.fill) + " 次填充 + " + Math.round(r.stroke) + " 次描边 + " + Math.round(r.text) + " 次文字" +
      (r.ms > 16.7 ? "  ← 超出 60 fps 预算（16.7 ms），降细节或换 three.js" : ""));
  }
} catch (e) { console.error("失败:", e.message); process.exitCode = 1; }
finally { try { ws?.close(); } catch { /* 已断开 */ } chrome.kill(); await sleep(300); try { rmSync(profile, { recursive: true, force: true }); } catch { /* 临时目录被占用，留给系统清理 */ } }
