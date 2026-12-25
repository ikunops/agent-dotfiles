---
name: anchor-scroll-ceiling
description: >
  诊断和预防「锚点跳转后最后一段内容顶不到头」——sticky/fixed 顶栏 + scroll-padding-top + 页尾滚动余量不足三者叠加的几何陷阱。
  当出现「点导航跳到最后一个 section 后，它停在页面中部 / 顶栏下方留白 / 滚不到 sticky header 正下方」「滚动到底部时最后一段锚点顶不到头」时使用。
  属于布局与验收几何问题，不是 tab 跳转逻辑错误，也不是某个 skill 引入的。
metadata:
  tags: [frontend, css, scroll, sticky, anchor, scroll-padding, layout, acceptance]
  type: pitfall
---

# 锚点滚动天花板（Anchor Scroll Ceiling）

## 症状（怎么认出来）

- 点导航/锚点跳到**最后一个** section（常见 `#how` / `#contact` / 页脚前一段），它停在视口中部，上方留一条背景空带，**顶不到 sticky header 下沿**。
- 中间的锚点都正常，唯独最后一个顶不到头；滚到页面最底再点，还是差一截。
- 常被误判成「tab 跳转逻辑错了」「JS scrollIntoView 算错了」「浏览器兼容问题」。

## 根因（几何必然，不是逻辑 bug）

三个条件同时成立时，这个陷阱必然出现：

1. **sticky / fixed 顶栏** — `position: sticky; top: 0`，占据视口顶部一条高度 `headerH`。
2. **锚点留白** — `html { scroll-padding-top: var(--header-h) }`，让锚点停在 header 下方而不是被盖住。
3. **页尾滚动余量不够** — 最后一个锚点之后的内容（section 自身下半 + footer 高度/内边距）不足以让浏览器把它滚到"顶栏正下方"的位置。

记：`docTop` = 锚点在文档中的位置（`getBoundingClientRect().top + scrollY`；不要用 `offsetTop`，有定位祖先时它是 0），`tail = documentHeight - docTop`（锚点之后的页尾余量），`P = scrollPaddingTop`，`H = headerH`，`vh = viewportHeight`。

浏览器算锚点目标位置：`targetScroll = docTop - P`；页面能滚到的最大值：`maxScroll = documentHeight - vh`。
可达条件 `targetScroll <= maxScroll` 等价于 `tail >= vh - P`（未用 scroll-margin 时）。

当 `tail < vh - P` 时，浏览器**无法**把 section 顶到 header 下沿，只能停在 `maxScroll`，于是：
- 视觉缺口（锚点 top − header 下沿）= `vh - tail - H`；
- 公式缺口（还需增加的滚动余量）= `targetScroll - maxScroll = vh - P - tail`。

**关键（方向别写反）**：页尾余量 `tail` 越短，缺口越大；`scroll-padding-top` 越大，目标滚动位置越靠前、公式缺口越小（实测 P 40→160 时 340→220），并不需要更多页尾余量；header 越高，下沿越低，实测视觉缺口反而越小（P 同步时 header 94→130 使缺口 286→250）。真正让缺口变大的是页尾余量不足（以及 P 过小）。这就是为什么它会在多个网页制作中反复遇到——它是结构陷阱，不是某次代码写错。

## 判定（量数字，不靠目测）

一段浏览器 JS 就能定案（可用 Playwright / 侧栏浏览器控制台）：

```js
const el = document.querySelector('#最后一个锚点');
const header = document.querySelector('.site-header');
const root = document.documentElement;
const padding = parseFloat(getComputedStyle(root).scrollPaddingTop) || 0;
const maxScroll = root.scrollHeight - innerHeight;
const docTop = el.getBoundingClientRect().top + scrollY;   // 不要用 offsetTop（有定位祖先时为 0）
const targetScroll = docTop - padding;
el.scrollIntoView({ behavior: 'instant', block: 'start' });
const headerBottom = header.getBoundingClientRect().bottom;
const gap = Math.round(el.getBoundingClientRect().top - headerBottom);
console.log({
  headerBottom, padding, docTop, targetScroll, maxScroll,
  reachable: targetScroll <= maxScroll,
  need: Math.max(0, Math.ceil(targetScroll - maxScroll)), // 还需增加的滚动余量(px)
  gap,                       // > 0 就是顶不到头；0/-1 是到位（取整差）
  tailAfterAnchor: root.scrollHeight - docTop
});
```

- `reachable: false` 或 `gap > 0` → 命中本陷阱。
- `tailAfterAnchor < viewportHeight - padding` → 页尾余量不足的根因确认（未用 scroll-margin 时；例：vh=600、P=80 时 tail=540 仍可达且 gap=0，不能拿 `tail < vh` 当判据）。
- 同时量 `getComputedStyle(document.documentElement).scrollPaddingTop` 与 `@media` 下 header 的实际 `getBoundingClientRect().height`：P 应与 H 同步；header 变高且 P 同步变大时 gap 反而变小（实测 94→130px 时 286→250px），别把"header 换行变高"误判成缺口变大的原因。

## 修复（按优先级，都在"加页尾余量"这一族）

**首选：给页尾/footer 增加 `padding-bottom`**，让 `maxScrollY` 变大到能容纳锚点目标位置。

```css
.site-footer { padding-bottom: max(96px, var(--header-h)); }
/* 需要更保险时按视口留一屏的余量： */
/* .site-footer { padding-bottom: calc(100vh - var(--header-h)); } */
```

- 判据：`padding-bottom ≥ need + 安全余量`，`need = targetScroll - maxScroll`（不可达时 = `vh - P - tail`，量出来的像素差）。
- 桌面和移动端要分别量：header 变高（如 94px → 130px）且 `scroll-padding-top` 同步变大时，目标滚动位置更靠前、所需页尾余量反而更小（实测 gap 286→250）；要盯的是 `tail` 相对 `vh - P` 够不够，不是 header 高度。
- 备选：在页面最底加一个不可见 spacer，本质同样是增大 `maxScrollY`。`scroll-margin-bottom` 实测不改变 `maxScrollY`（before/after 都是 1120），补不了滚动余量；`scroll-margin-top` 只把锚点最终位置往下推（实测 +50px 后 sectionTop 130、header 下沿 80），也不增加滚动余量。不推荐用负 margin 或改 `scroll-padding-top` 去"将就"——P 应与 header 高度匹配，不是拿来补页尾的。
- 不要动 tab 跳转逻辑、不要改 `scrollIntoView` 的 JS —— 锚点是对的，是页面滚不动。

## 适用边界（什么时候不适用 / 不用修）

- 如果 `gap ≤ 1px`（取整差）→ 已经顶到头，别改。
- 如果中间锚点也顶不到头 → 不是本陷阱，查 header 高度同步（`syncHeaderOffset` 是否把 `--header-h` 写对）或 `scroll-padding-top` 是否小了。
- 如果页面本来就没有 sticky/fixed 顶栏 → 没有 scroll-padding 需求，本陷阱不成立。
- 无导航锚点、纯滚动长文 → 不涉及。

## 为什么反复出现（沉淀意义）

这是"吸顶导航 + 锚点留白 + 页尾短"三件套的结构性后果，任何带 sticky header 和锚点导航的页面都可能踩到。
把本条写进 skill 是为了让**清单上出现它**——否则 agent 不会主动量"最后一段锚点能否顶到头"，用户就得反复报同一个问题。
交付前只要页面有 sticky header + 锚点导航，就把"最后一个锚点顶到头"列入验收项（见 `ui-acceptance` 的引用）。

## 与其它 skill 的接口

- 几何量测公式与重叠判定 → `layout-guardrails` / `ui-acceptance` 的矩形量测层
- 轴系统归因 → 属 Y 轴（滚动余量），不是 X/Z；不要用 `z-index` 或 padding 去修别的轴
- 验收清单挂载 → `ui-acceptance` 第二节阈值表、第四节页面覆盖对账；`layout-guardrails` SKILL.md §Scroll Ceiling
