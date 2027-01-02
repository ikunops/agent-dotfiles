---
name: find-skills
description: "任务路由器：把任务的自然语言翻译成一条「当前任务的 skill 链」—— L0 项目记忆直达 → L1 路由表组链 → L2 执行 → L3 条件沉淀。当用户问「有没有 skill 能做 X」「这个怎么做」「帮我找个 skill」「能不能扩展个能力」，或任务需要跨测绘/开发/测试/审查多阶段协同、需要判断该挂哪些 skill 时使用。Triggers: find a skill, how do I do X, is there a skill that can, route this task."
---

# Find Skills

本文件是**任务路由器**：把任务自然语言翻译成一条「当前任务的 skill 链」。四层模型——L0 项目记忆直达 → L1 路由表组链（含本地检索与外部生态兜底）→ L2 执行 → L3 条件沉淀。

## 任务生命周期（skill 链的组法）

```
任务进来
  │
  ▼
L0 查项目记忆（AGENTS.md —— 常驻已读，零成本，热缓存）
  ├─ 命中已生效的直达链（如高频三件套）→ 直接按链开工
  ├─ AGENTS.md 缺失/为空但工作区有项目文件 → L0.5 接手模式（见下节）
  ▼ 未命中
L1 find-skills 路由表组链（本文件）
  ├─ 精确匹配 → 1 主 skill + N 辅助（表中 + 号）
  ├─ 模糊匹配 → 取相近条，开工首句声明「按 X 匹配，理由 Y」
  ├─ 跨阶段大任务 → delivery-pipeline 当调度器按阶段组链（P1–P4）
  └─ 两轮落空 → 「无匹配，建议手写」；项目级大任务顺手记入记忆（见下节）
  ▼
L2 执行：链上 skill 按阶段加载，不整本挂载
  ├─ ponytail 写码全程常驻（人格，不算链上一环）
  └─ 声称"完成/做好了"之前 → ui-acceptance 汇报三件套收口
  ▼
L3 收尾沉淀（有条件 —— 雕刻师纪律：节制）
  ├─ 出现用户采纳/纠正信号或新坑 → project-memory-sculptor [待确认] 提案
  └─ 同一条链复用 ≥2 次且用户认可 → 提案升格为 AGENTS.md 直达链（热缓存扩容）
```

**常驻的是记忆，不是雕刻师**：AGENTS.md 每会话自动读取（这是 L0）；project-memory-sculptor 只在收尾有沉淀信号时出场，全量常驻加载它反而浪费上下文。

### L0.5 接手模式（无记忆项目的第一次记忆生成）

AGENTS.md 缺失/为空但工作区有代码 → **不直接开工**，先建最小记忆（冷启动断点修复：没有记忆不该是死胡同，而是记忆的第一次生成机会）：

> `[已生效]` 里有项目地图/事实段落、但 `sculpt.py status` 显示 `0 条`，**不算“无记忆”**。status 统计的是 `- [类别]：规则` 机器条目，不是全部知识。先读可见正文，只有整个文件真的缺失/空壳才走 bootstrap。


1. `project-cartographer` 体检模式只读考古：结构地图 + 缺口清单落 `docs/project-map/`（结构探测不重复造轮子）
2. `project-memory-sculptor` **bootstrap 模式**生成最小 AGENTS.md 草稿，全部 [待确认]
3. 跑安装/构建/测试 → 实际跑通的条目升格 [已生效]（验证驱动，不信 README 口头声称）
4. 写入 bootstrap done 标记，回 L0 正常执行任务

用户拒绝建 AGENTS.md → 不阻塞任务，输出「无项目记忆，每次任务将重新考古，效率较低」。全新空项目（无代码）→ 不触发，随做随记。

### L1 落空的沉淀钩子

两轮落空且任务是**项目级/跨会话**大任务 → 除「建议手写」外，把任务骨架（任务名 + 为什么路由没覆盖 + 手写方案摘要）以 [待确认] 记入项目记忆；手写完成出现采纳信号 → 走正常升格流程，下次同类任务 L0 直达。一次性小任务/纯问答**不记**（防止 AGENTS.md 膨胀——这条过滤是纪律，不是建议）。

示例——「给控制台加个新页签」：L0 命中项目 AGENTS.md 前端规范（六页签同构规则）→ 未命中部分走 L1：`frontend-design`（主）+ `ponytail`（常驻）→ 改完 L2 `ui-acceptance` 四层验收收口 → 若用户纠正了做法，L3 雕刻师把坑写成 [待确认]。

## 路由总则

1. **L0 优先**：项目 AGENTS.md 已生效的直达链优先于本表——验证过的走热缓存，不重复路由。
2. **先精确匹配**：任务自然语言里的关键词命中下表【触发关键词】→ 直达该 skill，读它的 SKILL.md 后动手。
3. **再模糊匹配**：关键词没命中但任务领域/意图与某条相近 → 取该条，开工前说明"按 X 匹配，理由 Y"，允许用户否决。
4. **匹配不到不硬凑**：两轮都落空 → 明确输出「**无匹配，建议手写**」，然后直接自己干（可顺手 `npx skills find` 找生态补位，但不得把不相干的 skill 塞给用户）。
5. **本地优先**：路由表能解决的，不做外部安装；`ponytail`/`debug-and-refactor` 这类常驻人格优先级高于一切单点 skill。
6. 一条任务命中多条时，按用户意图的主要矛盾选一条主 skill，其余作为辅助并列（表中用 `+` 标注）。

## 精确路由表（任务自然语言 → skill）

### A. 代码与交付（高频场景置顶）

| 触发关键词（中 / 英） | skill | 适用边界（一句话） |
|---|---|---|
| 修 bug / 没反应 / 删不掉 / 不生效 / 改了没生效 / 数据重复 / 作用错对象 / 样式改动（尺寸·间距·行高·颜色·图标）/ 重构 · debug / fix / not working / refactor | `debug-and-refactor` | 先核查前提再归因代码；**样式改动必做同类项完整性核查**——横向枚举同布局全部同类项一起改，收尾交清单 |
| 黑盒客户端协议 / 反代 / 私有 API / 官方客户端正常但普通请求被拦截 / 405 unusual activity / request illegal / 设备指纹 / 会话 ID / 签名参数 / Start Plan · black-box protocol / reverse proxy / client compatibility | `black-box-protocol-compatibility` | 先抓官方客户端真实请求，建立协议矩阵、身份模型、错误码表和契约测试；连续两次同类猜测失败必须换证据源 |
| 严格系统化排查 / 先定位再修 / 不能猜着改 / 复现不稳定 bug / 修了又坏 · root cause / systematic debugging / isolate / bisect | `systematic-debugging`（下沉：function-specific/misc/superpowers/） | 四阶段硬纪律：先稳定复现 → 分层隔离（CI/build/signing、API/service/DB）→ 证据定位 → 最小修复；**不得先猜原因**。常规小 bug 走 `debug-and-refactor`，这个用于复杂/反复/多组件场景 |
| TDD / 测试驱动 / 先写测试 / 红绿重构 · TDD / red-green-refactor / write test first | `test-driven-development`（下沉：function-specific/misc/superpowers/） | RED-GREEN-REFACTOR 硬纪律：先写**失败**测试 → 最小实现通过 → 再重构；对“就这次跳过 TDD”有专门阻拦清单 |
| 写代码 / 加功能 / 新需求 / 嫌臃肿 / 太绕 / 过度设计 / boilerplate · write code / add feature / over-engineering / bloat / be lazy / simplest | `ponytail` | 常驻人格，lite/full/ultra 三档（小改/默认/大砍）；功能存在性归用户拍板，实现经济学归它走七级阶梯 |
| diff 里找可删的 · review diff | `ponytail-review` | 只审 diff、一行一条发现；全库级审计用 `ponytail-audit`，捷径补录 `ponytail-debt`，成效展示 `ponytail-gain`，速查 `ponytail-help` |
| 做新功能前先挖意图 / 需求不清 / 先头脑风暴 / 方案比较 · brainstorming / explore requirements / design options | `brainstorming`（下沉：function-specific/misc/superpowers/） | 创造性工作**动手前**先澄清意图/需求/设计；与 `huashu-design`/`opendesign` 的 intake 不冲突——后者管设计产物，这个管开发需求 |
| 多步任务先出计划 / 写实现计划 / 计划文档 · writing plans / implementation plan / break down task | `writing-plans`（下沉：function-specific/misc/superpowers/） | 动手前先写可审阅计划，固定产出 `docs/superpowers/plans/YYYY-MM-DD-<feature>.md`；执行阶段接 `executing-plans` |
| 收到 code review 意见 / 评审反馈怎么接 / review 说得不对 · receiving code review / review feedback | `receiving-code-review`（下沉：function-specific/misc/superpowers/） | 要求**逐条技术性验证**，不得表演式接受；对不清楚或技术上可疑的建议必须反查而非照单全收 |
| 端到端做成一件事 / 倒模 / 仿照某项目做个 X / 完整交付 / 走流水线 / 多 skill 协同 · end-to-end / full delivery / pipeline | `delivery-pipeline` | 跨测绘→开发→测试→审查三个以上阶段才进（P1 倒模/P2 全新/P3 修复/P4 增量）；单点小修直接 debug-and-refactor；**CI/CD 基础设施问题不归它**（见 D 组） |
| 项目收尾 / 交付前全面体检 / 检查项目完整性 / 给项目做体检 · final checkup / project review | `project-cartographer`（体检模式）+ `frontend-review-squad` + `ui-acceptance` | 三层各管一段按需取：cartographer 出前后端缺口清单（🕳️ 后端有前端没接 / 🪝 前端调了后端没有，按修补成本排序）、review-squad 查前端工艺十维、ui-acceptance 页面验收收口；不是每次全挂，按改动面选层 |
| 会话交接 / 交给别人接手 / 交给 Claude Code / handoff | `handoff-to-claude-code` | 产出自足交接包（spec README + zip）；跨工具/跨人交接用，普通会话总结不用 |

### B. 前端与设计

按交付目标只选一个主流程。用户点名的方法优先，明确要三稿才默认走花叔流程。已有系统内续做页面复用原有规范，单纯审查或验收不启动新设计访谈。

| 触发关键词（中 / 英） | skill | 适用边界（一句话） |
|---|---|---|
| 明确要求三个视觉方向 / 花叔设计 · three design directions | `huashu-design` | 三份初稿供选择，选定后再制作成品 |
| 从既有品牌提取设计系统 / UI kit · extract design system | `create-design-system` | 提取可复用的规范和资产 |
| 延续现有设计系统 / 通用设计编排 · extend an existing design system | `opendesign` | **通用设计入口**：三档约束模型（画布硬规则 → 视觉令牌 → 产品结构法则）+ 产品界面数字预设 + anti-slop；先扫项目内 `opendesign/design-systems/` 与全局 `design-systems/` 再动手 |
| 后台 / 管理台 / 监控面板 / 运维平台 / Dashboard · admin console / dashboard | `admin-console-design` | 后台类的正向令牌标准（字阶 5 档 / 间距 24-20-16-12 / 固定骨架+弹性主区 / 描边反转）+ 4 套主题令牌 + 语义色对比度规则；通用表述见 `opendesign` |
| 前端布局 / 新页面 / 视觉方向 / 审美太平庸 · frontend design / aesthetics | `frontend-design` | 无既有品牌系统时确定新页面的视觉方向 |
| 线框 / 多方案粗稿 / 先画几个方向 · wireframe / low-fi | `wireframe` | 探索阶段出 3–5 个结构不同方案；定了方向要能点 → `interactive-prototype`（可交互原型 / clickable prototype） |
| 设计产物要开关/换色/改文案不重画 · toggle / variant / tweaks | `make-tweakable` | 给已成稿的设计产物加 Tweaks 面板；不是用来生成初稿 |
| shadcn 组件 / 组件注册表 · shadcn / component registry | `shadcn` | shadcn/ui 项目的加件/修件/排版；非 shadcn 项目不用 |
| 找图标 / 侧边栏/按钮/状态图标 · icon | `icon-finder` | 路由到合适图标库；生产 UI 禁用 Unicode 符号凑数 |
| 界面出现 emoji / Unicode 符号字当图标 / 侧栏或状态栏左侧月牙 / 图标跨平台渲染不一致 · emoji as icon / missing glyph | `frontend-hygiene` | 禁用规则（含 `▸ ▾ ▶ ◀` 等缺字形渲染成月牙的真实事故）+ 替代方案（内联 SVG/currentColor/文字/CSS 几何）+ 交付前 grep 清单；注释纪律与调试残留清理也在该 skill；找图标库归 `icon-finder`，两者配合 |
| 验收 / 验一下 / 检查页面 / 交付前检查 / 声称"做完了"之前 · acceptance / verify UI | `ui-acceptance` | 四层验收（源码/交互/渲染/视觉）+ 硬阈值 + 众数一致性 + 汇报三件套；性能指标实测归 `web-perf`，两者互补可并列 |
| 输入框点击出现两个框 / 聚焦双框 / focus ring 叠加 / 默认边框被 reset 吃掉 · double focus ring | `frontend-ui-consistency` + `frontend-review-squad` | 单一聚焦框规则（`:focus` + `:focus-visible` 叠框、Tailwind reset 未入 `@layer base`）；审查必做真点击 + Tab 与 computedStyle 断言 |
| 前端整体审查 / 多维度组合检查 / 上线前把关 · frontend review squad | `frontend-review-squad` | 十 skill 编队组合审查（测绘+前提核查+布局/刻度/手感/UX/反AI味+一致性基线），九步流程产出带证据的分级清单；单点问题走对应专项 skill |
| 生产级设计审美 / 配色承诺 / 字号阶梯 / 间距节奏 · design taste | `design-taste-frontend` | 把平庸默认值推向生产级审美的具体标准；视觉方向选择归 `frontend-design` |
| 交互设计模式 / 微交互 / 状态反馈 · interaction design | `interaction-design` | 交互模式库；复杂动画编排归 H 组 gsap 家族 |
| 架构图 / 时序图 / 数据流图 / 生命周期图 · architecture diagram | `archify` | 交互式 HTML 图（含验收与导出）；幻灯片走 `make-a-deck`（deck / slides / PPT） |
| z-index / 层叠上下文 / 溢出裁剪 / portal 被裁 · stacking / bleed / clipped | `layout-guardrails`（下沉：function-specific/frontend/） | CSS 层叠与溢出专项；广义像素打磨 → `make-interfaces-feel-better`（同下沉路径） |
| 3D 世界资产 / 3D 资产层级 / 参数化建筑构件库 / 3D 场景组装 / 地形水体植被联动 / GLB 发布清单 · world assets / scene assembly | `3d-world-assets` | 定资产职责、构件接口、组装流程与两端发布范围；纯效果、提示词、渲染管线和画质验收归 `3d-render-effects`。 |
| Three.js / WebGL / Blender Eevee / Cycles 渲染需求 / 3D 去塑料感 / 3D 递归分件 / 3D 动画采样、降噪与渲染预算 | `3d-render-effects` | 选择 3D 效果，生成提示词、参数、分件和验收方案。纯 UI、软件拆模块、MCP 服务管理分别走原路由。 |

### C. React 与 Web 性能

| 触发关键词（中 / 英） | skill | 适用边界（一句话） |
|---|---|---|
| React / Next.js 写法规范 / 无谓 re-render / bundle 优化 / 数据获取模式 · best practices / re-render | `vercel-react-best-practices` | 写、审、重构 React/Next.js 代码时挂载的静态性能规范；要实测数据时配 `web-perf` |
| 页面慢 / 白屏 / LCP / INP / CLS / FCP / 性能剖析 · slow page / Core Web Vitals / profile | `web-perf` | Chrome DevTools **实测**剖析与优化建议；静态写法规范用上行，深性能问题两个都上 |

### D. 运维与基础设施

| 触发关键词（中 / 英） | skill | 适用边界（一句话） |
|---|---|---|
| K8s / kubectl / 集群 / Pod / Deployment / Docker / Istio / 服务网络 / 集群搭建 · kubernetes / cluster | `k8s-knowledge`（仅在 function-specific/devops/k8s-knowledge/） | 36 专题运维知识库检索（含 CI/CD、网络、存储、监控、安全）；问 K8s 先查它，不现场凭记忆答 |
| CI/CD 基础设施 / 流水线搭建 / 发布策略 · CI pipeline / release strategy | 按 CI 所在平台取：K8s 语境 → `k8s-knowledge` CI/CD 专题；Cloudflare 部署 → 下沉层 cloudflare 系列（见本组下一行） | "流水线"两义：基础设施搭建归这里；指多 skill 端到端交付流程才归 `delivery-pipeline`（A 组） |
| Cloudflare Workers/Pages/KV/R2/D1 · wrangler / workers | `cloudflare` `wrangler` `workers-best-practices` `durable-objects`（下沉：function-specific/cloud/） | Cloudflare 边缘开发部署全家桶；Zero Trust → `cloudflare-one`；邮件 → `cloudflare-email-service`；Agents SDK → `agents-sdk` |

### E. 浏览器 / 视觉 / 数据

**所有浏览器路径均遵守全局 AGENTS.md**，只允许只读和无写入副作用的点击。填表、提交、登录和写入操作交给用户手动完成。禁止关闭、重启或换工具绕过限制，插件和抓取工具同样适用。

| 触发关键词（中 / 英） | skill | 适用边界（一句话） |
|---|---|---|
| 浏览器读页 / 展开详情 / 截图 / 只读验收 · browser inspection | `agent-browser` | 常规首选本地 CLI，缺失或启动失败再用 `browser-use` 本机 CDP。两者均不可用且 ZCode 插件运行时可用时，由主代理用 `control-browser`。明确指定 CDP 或插件时直达，指定项不可用则报告未验证 |
| 无头诊断 / 本机渲染验证 | `browser-automation` / `web-browser-verify` | 前者查控制台与网络，后者用已有 Chromium 验证渲染。运行时缺失时报告未验证 |
| 网页抓取 / 爬数据 / scraping / crawl | `firecrawl` | 批量抓取与结构化提取（全局 `firecrawl` CLI，认证见其 `rules/install.md`）；单页交互操作走 E 组浏览器 skill |
| 看图 / 读截图 / 这张图里是什么 · look at image / describe screenshot | `vision-eyes` | 先核对外发范围。离线像素处理用 `vision-tools` 的本地命令。在线识别需允许上传，首选 glm-4v-flash，跨服务和可能计费的回退分别授权 |

### F. 思维与元工具

| 触发关键词（中 / 英） | skill | 适用边界（一句话） |
|---|---|---|
| 项目测绘 / 摸清这个项目结构 / 竞品倒模 / 给项目做体检 · map the codebase / reverse-engineer | `project-cartographer` | 产出闭环结构地图（后端层级+前端层级+双向映射矩阵）；倒模场景配 `delivery-pipeline` P1 使用 |
| 沉淀经验 / 记住这个坑 / 写进项目规则 · remember this / project memory | `project-memory-sculptor` | [待确认]→[已生效] 工作流维护 AGENTS.md；节制使用，不是每个任务都值得沉淀 |
| 真正理解 X / 第一性原理 / 费曼技巧 · understand deeply / first principles | `understanding-anything` | 思维框架教练，非代码专属 |
| 造新 skill / 写 SKILL.md / 把重复流程固化成 skill · create a skill | `skill-creator`（官方版，本次入库） | 起草→试跑→迭代循环；OpenCode 生态的 skill 评测/基准/打包 → `opencode-skill-creator` |
| 有没有 skill 能做 X / find a skill for X | `find-skills`（本文件） | 路由表落空后走下方外部生态查找 |

### G. ZCode 官方插件镜像（14 个）

见[活跃索引](../indexes/active.md)第⑦组和第⑥组的造技能入口。与插件同名时，在已选定的路径内优先用可用插件，浏览器始终遵守 E 组顺序和限制。

- 文档工艺 `docx`、`pdf`、`pptx`、`xlsx`。
- 设备自动化 `computer-use`、`control-browser`、`web-gui-tester`。
- ZCode 自诊断先查 `zcode-configuration-guide` 的[症状分流表](../zcode-configuration-guide/SKILL.md#when-something-is-wrong--route-to-a-diagnostic-skill)，再按症状只选 `diagnosing-skills`、`diagnosing-commands`、`diagnosing-hooks`、`diagnosing-mcp`、`diagnosing-plugins` 中的一项。
- 造技能 `skill-creator`（见 F 组）。

### H. 前端工艺库层（function-specific/frontend/，精选入口）

| 触发关键词（中 / 英） | skill | 适用边界（一句话） |
|---|---|---|
| GSAP 动画 / ScrollTrigger / 时间线编排 / 滚动驱动 · gsap | `gsap-core` `gsap-frameworks` `gsap-performance` `gsap-timeline` `gsap-scrolltrigger` `gsap-plugins` `gsap-utils` | 按需取 1–2 个（先 core 再按场景），不整族加载；微交互 <300ms 归 `interaction-design` 不上 GSAP |
| UI/UX 设计规范 / 设计系统参考 · ui ux patterns | `ui-ux-pro-max` | 设计知识库，设计语言主权威 |
| 设计标杆 / 惯例库 / 看大厂案例 · hallmark | `hallmark` | 设计惯例库，找参照先这里 |
| 指定 Claude Design / Core Asset Protocol / Design Direction Advisor | `claude-design` | 按指定方法制作 HTML 设计稿 |
| 指定 Impeccable 工作流、子命令或 Operate 评审 | `impeccable` | 直达指定步骤，组合审查时只做相应裁决 |
| 铅笔原型 / 手绘风 · pencil sketch | `pencilplaybook` | 手绘风格设计手册 |
| 电影感 UI / 氛围素材 · cinematic | `cinematic-ui` | 电影感素材库，主规范仍查 ui-ux-pro-max |

### I. WorkBuddy 收编工具箱（2026-09-18，源 = ~/.workbuddy/skills 独有）

| 触发关键词（中 / 英） | skill | 适用边界（一句话） |
|---|---|---|
| GitHub 操作 / 提 issue / 开 PR / 查 CI · gh cli | `github` | gh CLI 全操作；看热门趋势用下行 |
| GitHub 趋势 / 热门项目 · trending repos | `github-trending-cn` | 按日/周/月抓 trending，自带零依赖脚本 |
| 文档转 Markdown / Word/PPT/Excel 提取 · convert to md | `markitdown-skill` | 微软 MarkItDown，含 OCR 与音频转写 |
| MCP 服务器管理 / 列出/配置/调用 MCP · mcp servers | `mcporter` | mcporter CLI 管理 MCP；配置排障归官方镜像 |
| 生成图片 / 改图 / AI 画图 · image generation | `nano-banana-pro` | Gemini 3 Pro 文生图/改图；看图描述归 vision-eyes |
| 画草图 / Excalidraw 图 · diagram sketch | `excalidraw-diagram` | Excalidraw 源文件与渲染（.venv 已剔除，uv 同步重建）；交互 HTML 图归 archify |
| 浏览器登录态 / 哪个 profile 登着 · browser profile session | `browser-profile-diag` | 只读定位 Chrome/Edge 活会话，不启动浏览器 |
| HTML dashboard 回归 / 单文件页面测试 · dashboard regression | `html-dashboard-regression` | 单文件 SPA/管理面板专项；多页验收归 ui-acceptance |
| 生成 PDF / 好看的 PDF / 填 PDF 表单 · pdf design | `minimax-pdf` | 设计感 PDF（生成/填表/重排版）；纯读写归官方 pdf |
| 优化 skill / 给 SKILL.md 评分 · skill optimizer | `darwin-skill` | 9 维自动评审；造 skill 归 skill-creator |
| K8s 避坑 / probe 配置 / RBAC · k8s pitfalls | `k8s-pitfalls` | 常见坑速查；36 专题知识库归 k8s-knowledge，互补 |

未收编（skillhub 同源重复，WorkBuddy 侧备份保留）：agent-browser-core、agent-team-orchestration__skillhub。存疑未动：frontend-dev、university-applications（名实不符，待用户处置）。

> 已归档、不再路由（位于 `skills-archive/`，需要时按恢复流程移回并重新登记）：`turnstile-spin`、`grill-me`、`notebooklm-studio`、`android-native-dev`。

## 本地检索（路由表没覆盖时的兜底）

**库层 209 个**，其中 181 个关闭隐式调用、28 个允许。以各自 `agents/openai.yaml` 为准，实际可见性取决于客户端。先读[根索引](../INDEX.md)，再进入[分类清单](../indexes/library.md)，命中后读叶子的 SKILL.md。

```bash
# dotfiles 仓库根：按本机实际情况取，别硬编码用户名
DOTFILES="${DOTFILES:-$HOME/opencode-dotfiles}"     # 或 Windows: C:\Users\<你>\opencode-dotfiles

ls "$DOTFILES/skills/"                              # 顶层 = 活跃层（进索引）
ls "$DOTFILES/skills/function-specific/"            # 库层的功能分类（另有框架和平台分类）

# 关键词扫描（含库层）
rg -il "关键词" "$DOTFILES/skills/" --glob "SKILL.md"
```

单次使用直接读正文或按声明名称显式调用。长期调整层级时按根索引同步登记、核对策略并跑严格审计。

## 外部生态查找（本地无匹配才走）

> **与 AGENTS.md 行为铁律·默认准则「造轮子检查」的分工**：该准则是**行为门禁**——写通用能力前必须先查本地 + GitHub，任何会话生效；本节是**查到之后的执行手册**——怎么搜、怎么装、质量线怎么卡。被该准则指过来的，直接用本节命令。

**Key commands:**

- `npx skills find [query] [--owner <owner>]` - Search for skills interactively or by keyword
- `npx skills add <package>` - Install a skill from GitHub or other sources
- `npx skills update` - Update all installed skills

**Browse skills at:** https://skills.sh/

Quality bar before recommending: 1K+ installs、可信来源（`vercel-labs` / `anthropics` / `microsoft`）、仓库 star 数正常。推荐时给：名称 + 一句话用途 + 安装量 + 安装命令，装前征得同意。

落空收尾：本地路由表无匹配、生态也没有 → 输出「无匹配，建议手写」并直接动手做任务本身，可建议 `npx skills init` 造一个。
