---
name: 3d-render-effects
description: 为 Three.js/WebGL 实时场景与 Blender（Eevee/Cycles）场景选择场景无关的 3D 效果术语，并按“目标→术语→场景槽位→管线约束”生成视觉提示词、Three.js 代码需求或 Blender bpy 需求。当用户要选渲染效果词、把“真实感/电影感/动漫/卡通/风格化3D/自然风景/赛博朋克/黏土/低模”等目标转成技术术语、把术语适配到具体材质或场景、写 3D 场景提示词或渲染需求、或维护场景无关的 3D 术语库/Skill 时使用。覆盖 procedural noise、PBR、normal/roughness map、AO、HDRI、反射、SSS、粒子、体积光、景深、Bloom、调色、卡通着色等。也用于细节深度与递归建模规划：当用户提到“从大到小/从小到大”“递归深化/继续下钻/细节不够/更精细/更写实/规模感/拆子模块/标准件铺量”，或需要制定递归阶梯、细节预算与逐级验收时使用。
---

# 3D Render Effects

把视觉目标转成“**场景无关的技术术语 + 场景槽位 + 管线约束**”。核心合同：**效果词是机制，场景是变量**。禁止把示例场景（雪地、草地、城堡、湿沥青等）写成通用定义或默认值。

## 参考文件

- `references/effect-catalog.md`：30 个效果术语，含通用机制、参数槽位、适用表面/前提、Three.js/Eevee/Cycles 支持状态。**选术语时读。**
- `references/goal-packs.md`：目标/风格 → 默认效果词包（真实感、电影感、建筑/产品、日系动画、风格化3D、黏土、低模、赛博朋克主题、自然风景）。**判断目标和选词时读。**
- `references/scene-slots.md`：场景槽位、材质词汇、槽位填充示例、场景串词检查。**把术语落到具体场景时读。**
- `references/pipelines.md`：三类管线的正向词、禁写词、视觉提示词模板、Three.js 代码需求模板、Blender bpy 模板。**写输出前读。**
- `references/recursive-modeling.md`：多尺度递归建模与细节深度规则（从大到小/从小到大、递归阶梯 L0–L5、同规格子模块与标准件、深度预算、回归验收、Three.js/Blender 深度分工、反模式）。**当用户要求提升细节密度、递归深化、拆子模块或做规模感时读。**

## Workflow

1. **确定管线**：`three.js` / `blender-eevee` / `blender-cycles`。  
   从用户表述推断（网页/WebGL/Three.js → three.js；Blender + 动画/预览 → eevee；Blender + 离线/高质量静帧/光追 → cycles）。无法判断时只问一个问题，或明确写出假设后继续；不要让缺省值影响效果选词。

2. **确定目标并取词包**：把用户目标映射到 `references/goal-packs.md` 的 goal id（如“真实感”→ `realism`，“电影感”→ `cinematic`，“动漫”→ `anime_cel`，“动物在草地”→ `realism` 或 `nature_landscape`，并可叠加 `cinematic`）。  
   取该 goal 的主效果词条 + 可选增强，不要全表堆叠。

3. **抽取场景槽位**：从用户输入提取 `subject`、`action`、`surface/material`、`environment`、`lighting`、`dynamics`、`camera`、`style_goal`、`pipeline`。  
   最重要的是 `surface/material`。缺失时问一个最短问题（例如“效果落在什么材质表面：草地、雪地、沥青、岩石还是皮肤？”）；**禁止默认雪地或城堡**。

4. **选术语并过滤**：从 `references/effect-catalog.md` 取 goal 词包中的 term，按以下顺序过滤：
   - 适用表面/前提是否满足；
   - 管线支持是否为 ✅ 或可接受的 ⚠️（⚠️ 要写明近似方式/上限）；
   - 是否与目标冲突（例如写实目标避免 `cel_shading` / `outline`）；
   - 主效果一般 3–6 个；其余列为可选增强，不要一次堆 20 个词。

5. **填槽位**：用 `references/scene-slots.md` 的材质词汇和参数模板，把每个效果写成：  
   `{surface} + {terms} + {参数：scale/strength/roughness/motion/...} + {预期视觉结果}`。  
   每次替换示例中的场景词；不匹配的示例词直接删除，禁止沿用其他场景的颜色、粒子或材质。

6. **按管线组合输出**：读 `references/pipelines.md`，按用户当前要的产物输出：
   - **要代码/实现**：输出 Three.js 代码需求，或 Blender Eevee/Cycles 的 bpy 需求，包含性能/采样约束。
   - **要视觉提示词/参考图描述**：输出填好槽位的视觉提示词模板。
   - **只要术语或解释**：输出“目标 → 选用术语 → 参数槽位 → 适用前提”，不强行写完整场景。

7. **细节密度 / 递归深化（按需）**：目标含“细节不够/更精细/继续下钻/从大到小/从小到大/规模感”或需要拆子模块时，读 `references/recursive-modeling.md`，按“递归阶梯 → 子模块或标准件 → 深度预算 → 回归验收”给出层级方案。
8. **自检**：按下方 Hard rules 和 `references/scene-slots.md` 的检查清单逐项检查后再回答。

## 默认输出格式

除非用户指定其他格式，按以下结构输出：

1. **目标 / 管线**：goal id + 管线。
2. **场景槽位**：subject / surface / environment / dynamics / camera（只列已确认的）。
3. **选用效果**：每条一行：`term_id（术语）— 用途 — 关键参数`。
4. **Prompt / Requirement**：填好槽位的视觉提示词，或代码/bpy 需求。
5. **注意 / 禁用**：不适用效果、性能上限、场景串词检查结果。
6. **递归阶梯（仅细节/递归深化任务）**：level → 对象/子模块 → 做法（top-down 或 bottom-up）→ 本轮改动 → 验收视角（特写/侧背面/鸟瞰/动镜关键帧）。

## Hard rules

- **通用定义禁止场景名词**：`procedural_noise` 的机制是“程序化多尺度变化”，不是“雪地纹理”；`planar_reflection` 不是“冰面”，`sss` 不是“雪堆”。场景只出现在带 `scene` 标签的示例里。
- **示例词只在场景匹配时使用**：草地场景不能出现 snow / snow spray / ice lake / cold blue snow；雪地场景不能出现 grass / clover / pollen；雨夜主题不能默认把雨和霓虹加到非城市场景。
- **前置条件不满足就拦截**：
  - `planar_reflection` 仅用于平整反射面（水面、冰面、湿路面、抛光地面、镜面）；草地/粗糙表面不允许。
  - `sss` 仅用于半透明材质（皮肤、蜡、玉、叶片、耳朵等）；金属和不透明塑料不允许。
  - `caustics` 需要透明/折射材质 + 光源 + 接收面。
  - `volumetric` 需要雾/尘/水汽等参与介质。
  - `displacement` 在 Three.js 实时场景不推荐，改用法线/高度近似或仅静态烘焙。
- **管线禁写**：
  - Three.js：不要写 `Nanite`、`path tracing`、`cycles render`、`heavy displacement`、`millions of polygons`；粒子和反射要设上限，SSS/体积光标为近似或可开关。
  - Eevee：不要写 `cycles path tracing`（除非明确切 Cycles）、`Three.js/WebGL`。
  - Cycles：不要写 `WebGL / Three.js / performance optimization` 等实时约束词。
- **画质词不是工程保证**：`8k / masterpiece / best quality` 只适合参考图；代码/bpy 需求要换成明确参数（分辨率、贴图尺寸、采样/降噪、几何细节）。
- **不要堆词**：优先 3–6 个真正服务目标的效果；每个效果都要绑定到它的表面和参数。
- **输出必须可执行**：代码需求写清输出形式与运行约束；bpy 需求写清渲染器、功能开关、采样/降噪与输出脚本。
- **细节必须落到层级**：提升细节/真实感时按递归阶梯分配——每级参数化子模块与标准件、同级同规格、按镜头停留×屏幕占比×管线上限定预算，并对整体做回归（比例/穿模/悬空/网格感）；禁止只在同一尺度堆面数或无限递归。
