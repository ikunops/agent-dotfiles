// capture-frames.mjs —— 逐帧导出页面里的 window.__film（自有无头 Chrome + CDP，不依赖 playwright / ffmpeg）
//
// 页面需要挂出：window.__film = { count, fps, render(i) }  —— render(i) 必须只依赖 i（不读时钟、不用随机），
// 这样导出的每一帧和交互播放时逐帧一致，也就可以放心地只重导某一段。
//
// 用法：
//   node capture-frames.mjs <页面.html 或 url> <输出目录> [--from=0 --to=N --step=1 --w=1280 --h=800 --prefix=frame]
//   node capture-frames.mjs <页面> <输出目录> --video=out.webm [--fps=30]      只要视频、不落 PNG（相对路径落在 <输出目录> 里）
//   node capture-frames.mjs <页面> <输出目录> --png --video=out.webm             两者都要
//
// 默认只出 PNG 序列（frame_00000.png …）。--video 走浏览器自带的 MediaRecorder（VP9 / WebM）：
// 按真实节奏一帧一帧喂给编码器，所以耗时约等于片长；它不依赖 ffmpeg。有 ffmpeg 的话，PNG 序列的合成命令在结尾会打印出来。
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { isAbsolute, resolve } from "node:path";
import { tmpdir } from "node:os";

const CHROME = process.env.CHROME_PATH || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const args = process.argv.slice(2);
const positional = args.filter((a) => !a.startsWith("--"));
const flag = args.filter((a) => a.startsWith("--"));
const opt = (name, dflt) => { const hit = flag.find((a) => a.startsWith("--" + name + "=")); return hit ? hit.slice(name.length + 3) : dflt; };
const has = (name) => flag.includes("--" + name);
if (positional.length < 2 || !existsSync(CHROME)) {
  console.log("用法: node capture-frames.mjs <页面.html|url> <输出目录> [--from=0 --to=N --step=1 --w=1280 --h=800 --prefix=frame] [--video=out.webm] [--png]");
  console.log(existsSync(CHROME) ? "" : "找不到 Chrome，可用环境变量 CHROME_PATH 指定 chrome.exe 的路径");
  process.exit(1);
}
let [page, outDir] = positional;
if (!/^[a-z]+:\/\//i.test(page)) page = "file:///" + resolve(page).replace(/\\/g, "/");
// 自动补上 capture=1：按约定，页面看到它就只挂出 window.__film、不启动自己的播放循环。
// 少了这个参数，页面会一边循环播放，导出脚本画好的帧马上被播放循环覆盖，导出的全是最开头那几帧。
if (!/[?&]capture=1(&|$)/.test(page)) page += (page.includes("?") ? "&" : "?") + "capture=1";
outDir = resolve(outDir);
mkdirSync(outDir, { recursive: true });
const W = +opt("w", 1280), H = +opt("h", 800), prefix = opt("prefix", "frame");
const video = opt("video", ""), wantPng = !video || has("png") || has("png=");
// --video 给相对路径时落在 <输出目录> 里（和 PNG 一样），不会悄悄写进当前目录
const videoPath = video ? resolve(outDir, video) : "";

const port = 9900 + Math.floor(Math.random() * 90);
const profile = resolve(tmpdir(), "soft3d-capture-" + process.pid);
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
  "--hide-scrollbars", "--force-color-profile=srgb", "--allow-file-access-from-files", `--remote-debugging-port=${port}`,
  `--user-data-dir=${profile}`, `--window-size=${W},${H}`, "--autoplay-policy=no-user-gesture-required", "about:blank"], { stdio: "ignore" });
let ws, seq = 0;
const pending = new Map();
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
const errors = [];
const js = async (expression, timeoutMs = 120000) => {
  // 带超时：页面里的 Promise 要是永远不结束（比如录制卡住），脚本不能跟着挂死。
  let timer;
  const guard = new Promise((_, rej) => { timer = setTimeout(() => rej(new Error("页面调用超时（" + Math.round(timeoutMs / 1000) + "s）")), timeoutMs); });
  let r;
  try { r = await Promise.race([send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }), guard]); }
  finally { clearTimeout(timer); }
  if (r.exceptionDetails) throw new Error("页面脚本出错: " + (r.exceptionDetails.exception?.description || r.exceptionDetails.text));
  return r.result?.value;
};
try {
  let target = null;
  for (let i = 0; i < 60 && !target; i++) { await sleep(250); try { const l = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); target = l.find((t) => t.type === "page"); } catch { /* chrome 还没起来 */ } }
  if (!target) throw new Error("连不上无头 Chrome");
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error("CDP 连接失败")); });
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && pending.has(d.id)) { const p = pending.get(d.id); pending.delete(d.id); d.error ? p.rej(new Error(d.error.message)) : p.res(d.result); }
    else if (d.method === "Runtime.exceptionThrown") errors.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text);
  };
  await send("Page.enable"); await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: page });
  let meta = null;
  for (let i = 0; i < 80 && !meta; i++) { await sleep(150); meta = await js("window.__film ? { count: window.__film.count, fps: window.__film.fps, mode: window.__film.mode } : null").catch(() => null); }
  if (!meta) throw new Error("页面没有挂出 window.__film（需要 { count, fps, render(i) }）" + (errors.length ? "；页面报错：" + errors[0].slice(0, 400) : ""));
  if (errors.length) throw new Error(errors[0]);
  // 等页面自己把布局 / 首帧安排好再开始：有的页面把首次 fitStage / resize 放在 requestAnimationFrame 里，
  // window.__film 已经挂出来了，但画布还是 0 高度，这时候截图会得到一条线。
  await js("new Promise(function(r){ requestAnimationFrame(function(){ requestAnimationFrame(r); }); })");
  for (let i = 0; i < 20; i++) {
    const sized = await js("(function(){ var c = document.querySelector('canvas'); return !c || (c.clientWidth > 8 && c.clientHeight > 8); })()");
    if (sized) break;
    await sleep(100);
  }

  const from = +opt("from", 0), to = Math.min(meta.count - 1, +opt("to", meta.count - 1)), step = Math.max(1, +opt("step", 1));
  const t0 = Date.now();
  let written = 0;

  if (videoPath) {
    // MediaRecorder 给帧打的是「到达时刻」的时间戳，所以要按真实帧率喂帧；喂太快播放就会快进。
    // 按截止时刻排队（而不是每帧固定 sleep）：渲染本身要花几毫秒，固定 sleep 会把 30fps 拖成 24fps。
    const fps = +opt("fps", meta.fps || 30), frameMs = 1000 / fps, nFrames = Math.floor((to - from) / step) + 1;
    const info = await js(`(async function(){
      const canvas = document.querySelector("canvas"), stream = canvas.captureStream(0), track = stream.getVideoTracks()[0];
      const mime = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"].find(function(m){ return MediaRecorder.isTypeSupported(m); });
      const rec = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: ${W * H * 4} });
      const chunks = []; rec.ondataavailable = function(e){ if (e.data.size) chunks.push(e.data); };
      const done = new Promise(function(res){ rec.onstop = res; });
      const wait = function(ms){ return ms > 0 ? new Promise(function(r){ setTimeout(r, ms); }) : Promise.resolve(); };
      rec.start(1000);                                   // 每秒吐一块：中途出问题也知道录到哪了
      const t0 = performance.now();
      for (let n = 0; n < ${nFrames}; n++) {
        window.__film.render(${from} + n * ${step}); track.requestFrame();
        await wait(t0 + (n + 1) * ${frameMs} - performance.now());
      }
      await wait(250); rec.stop(); await done;
      const blob = new Blob(chunks, { type: "video/webm" });
      window.__recB64 = await new Promise(function(res){ const fr = new FileReader(); fr.onload = function(){ res(fr.result.split(",")[1]); }; fr.readAsDataURL(blob); });
      return { mime: mime, bytes: window.__recB64.length, real: blob.size, seconds: Math.round((performance.now() - t0) / 100) / 10 };
    })()`, nFrames * frameMs + 60000);
    // 分块取回：整段 base64 有好几 MB，塞在一次 CDP 返回值里大消息会回不来。每次只取 512KB。
    const CH = 512 * 1024;
    const parts = [];
    for (let off = 0; off < info.bytes; off += CH) parts.push(await js("window.__recB64.slice(" + off + "," + (off + CH) + ")"));
    await js("window.__recB64 = null");
    writeFileSync(videoPath, Buffer.from(parts.join(""), "base64"));
    console.log(`视频: ${videoPath}（${(statSync(videoPath).size / 1048576).toFixed(1)} MB，${nFrames} 帧 @ ${fps} fps，编码 ${info.mime}，录制用时 ${info.seconds}s）`);
  }

  if (wantPng) {
    // 画完不等于「呈现了」：canvas 是同步画的，但合成器要到下一帧才把它提交上去。不等的话截到的是上一帧
    // （静帧正好是第 0 帧时看不出来，换个帧号就露馅）。等两次 rAF 可以保证当前画面已经提交。
    const settle = () => js("new Promise(function(r){ requestAnimationFrame(function(){ requestAnimationFrame(r); }); })");
    for (let i = from; i <= to; i += step) {
      await js("window.__film.render(" + i + ")");
      await settle();
      const shot = await send("Page.captureScreenshot", { format: "png" });
      writeFileSync(resolve(outDir, prefix + "_" + String(i).padStart(5, "0") + ".png"), Buffer.from(shot.data, "base64"));
      written++;
    }
    console.log(`PNG 序列: ${written} 帧 → ${outDir}（${prefix}_00000.png 起，第 ${from} 到第 ${to} 帧，步长 ${step}）`);
    if (step === 1) console.log(`有 ffmpeg 的话合成：ffmpeg -framerate ${meta.fps || 30} -i ${prefix}_%05d.png -c:v libx264 -pix_fmt yuv420p -crf 18 out.mp4`);
  }
  console.log(`模式 ${meta.mode}，共 ${meta.count} 帧 @ ${meta.fps} fps，耗时 ${((Date.now() - t0) / 1000).toFixed(1)} s${errors.length ? "，页面报错 " + errors.length + " 条" : ""}`);
  for (const e of errors.slice(0, 3)) console.log("  " + e.slice(0, 300));
  if (errors.length) process.exitCode = 1;
} catch (e) {
  console.error("导出失败:", e.message);
  process.exitCode = 1;
} finally {
  try { ws?.close(); } catch { /* 已断开 */ }
  chrome.kill(); await sleep(300);
  try { rmSync(profile, { recursive: true, force: true }); } catch { /* 临时目录已被 Chrome 占用，留给系统清理 */ }
}
