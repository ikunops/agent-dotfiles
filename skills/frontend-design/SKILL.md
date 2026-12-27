---
name: frontend-design
description: Use when designing without an existing brand system. Pushes for a committed, distinctive aesthetic rather than generic defaults — extreme directions, bold typography, decisive color commitment.
---

Loaded when designing without an existing brand system. Push for a committed, distinctive aesthetic. Generic defaults are a failure state.

## Output location

Write all output files to `./opendesign/mockups/<task-slug>/`. Derive the slug from the page or feature name (e.g. `landing-page`, `pricing-redesign`).

## Reference before invention

Before choosing an original direction, inspect any reference the user supplied: screenshots, current product UI, brand assets, prior artifacts, visual systems, and real product imagery. Treat a reference as evidence of structure — rhythm, hierarchy, proportions, motion logic, information order — not as a surface to copy. State which structural parts are being followed.

If no reference exists, say so explicitly. A small set of deliberately different directions is better than presenting a generic default as if it were grounded.

## Pre-build thinking

Before touching HTML, answer three questions in your plan:
- **Purpose.** What job does this page do in one sentence?
- **Tone.** Which human adjective describes the feeling — clinical, warm, severe, playful, reverent, brash?
- **Differentiation.** What would make a viewer remember this over a generic SaaS landing page?

Pick an extreme direction and execute it with precision: brutalist, maximalist, editorial, retro-futuristic, organic, industrial, anti-design, swiss-modernist, zine-punk. Indecisive middles read as stock templates.

## Floor before style

Every direction below, including the extreme ones, sits on the same floor. When spacing or images were removed from acclaimed pages in blind comparison, the page stopped being acceptable on every site tested; broken alignment did the same on two of three. A page that breaks one of these does not read as a bolder direction; it reads as unfinished.

- Images and media render: real assets, no gray or empty boxes, nothing stretched. No placeholder copy (`Lorem ipsum`, `undefined`, `NaN`, `{{var}}`) and no repeated identical text.
- Spacing follows one scale: gaps that should match do match, and similar components share padding.
- Edges that should align do align; separators and icons stay on the line of the text they belong to.
- Nothing overlaps by accident, clips, overflows its container, or scrolls the page sideways. Overlap composed on purpose (a badge on a photo, a caption over a scrim) is fine; overlap that hides content is not. Two thin or faint things do not stack: a rule, a number or small type laid across a watermark reads as an accident. A frame belongs to the page and sits behind its content; fixed to the viewport, it rides above everything that scrolls past it.
- A screen built as one screen fits one screen. On a page that snaps or pages by screen, no section is taller than the viewport and no frame is cut by a screen edge; a section that must be longer belongs on a page that scrolls freely.
- One font size per level. Body text stays legible in size, line length and contrast, and the hierarchy reads at a glance.
- Line breaks stay under control: a name or a list item is never split across lines, and no line is left with a single character. Keep each name unbreakable and let the line break at the separators.
- No browser defaults left showing: links in default blue, buttons and inputs without styling.

Most of this is measurable. `frontend-ui-consistency` owns the values; `ui-acceptance` and `layout-guardrails` own overflow and overlap. Check with them rather than trusting the eye.

## Typography

Pair a distinctive display face with a refined body face. Avoid Inter, Roboto, Arial, and generic system stacks. Candidates: editorial serifs (Fraunces, GT Sectra, Tiempos), geometric display (Space Grotesk, PP Neue Montreal, Söhne Breit), mono accents (JetBrains Mono, IBM Plex Mono), quirky unicase and variable fonts where the direction supports it. Set a real type scale with intentional ratios; do not rely on default browser sizes.

## Color

Commit to a cohesive palette. Dominant colors with one or two sharp accents outperform timid even distribution. Use oklch for accents so chroma and lightness stay consistent across hues. Restrict neutrals to chroma ≤ 0.02.

## Color resources

- 渐变色彩库：https://www.qijishow.com/Colors/gradient
- 中国色彩：https://www.qijishow.com/Colors/color
- 潘通年度：https://www.qijishow.com/Colors/pantone
- 色彩搭配：https://www.qijishow.com/Colors/pick

## Motion

One or two high-impact motion moments beat a dozen scattered micro-interactions. Favor CSS-only animation: transforms, transitions, `@keyframes`, `scroll-timeline` where it is supported. Reserve JS for motion that depends on state.

## Spatial composition

Break the grid deliberately: asymmetry, overlap, diagonal baselines, oversized type against tight columns, generous negative space — or controlled, dense information surfaces if the aesthetic demands it. Either direction beats an evenly padded three-column grid. Deliberate is the operative word: asymmetry and overlap are compositional choices, not a license for misalignment, and the floor above still holds.

## Backgrounds

Default to atmosphere: gradient meshes, film grain, noise, layered transparencies, dramatic shadows, tinted halftones, subtle paper textures. Flat white on flat black is a choice, not a default — use it only when the direction demands it.

## Variation across generations

Never converge on the same choices across different projects or variation runs. Rotate axes: aesthetic direction, dominant hue family, typographic register, motion philosophy, compositional strategy. Two designs in a row should not feel like siblings unless the user asked for continuity.

## Matching complexity to direction

Maximalist direction → elaborate implementation: layered textures, dense type, rich motion, intricate detail.
Minimalist direction → restrained implementation: fewer elements, tighter type scale, longer transitions, more white.
Do not half-commit. A restrained layout executed with maximalist intent reads as unfinished; a maximalist layout executed with minimalist intent reads as confused.
