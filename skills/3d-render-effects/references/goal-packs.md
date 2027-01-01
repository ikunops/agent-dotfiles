# 目标 → 效果词包（Goal Packs）

用途：用户说“我要真实感 / 电影感 / 动漫 / 卡通 / 风格化 / 自然风景 / 赛博朋克”时，先在这里确定 **goal id** 和主效果词条，再去 `effect-catalog.md` 查机制与参数，最后用 `scene-slots.md` 填场景。

规则：

- 先选 **3–6 个主效果**，再按需加可选增强；不要把词包整表倒出。
- 主效果必须逐条过 `effect-catalog.md` 的“适用表面/前提”和管线支持。
- 目标可以叠加（如 `realism + cinematic`），冲突时（如 `realism + anime_cel`）必须先问用户哪个优先。
- `cyberpunk_theme` 是**主题 preset**，不是纯风格：霓虹、雨、城市都是场景元素，用户场景没有这些元素时不要自动加入。

| goal_id | 触发词（中/英） | 主效果 term_id（按优先级） | 可选增强 term_id | 避免 / 降级 | 风格描述词与代码/Blender 落点 |
|---|---|---|---|---|---|
| `realism` | 真实感、写实、照片级、photorealistic、realistic | `pbr_workflow`, `procedural_noise`, `normal_map`, `roughness_map`, `ao`, `hdri`, `soft_shadows`, `contact_shadows` | `gi`, `sss`（仅半透明材质）, `clearcoat`/`fresnel`（仅光泽/湿润表面）, `dof`, `color_grade`, 轻微 `film_grain`, `ray_tracing`/`baked_lightmap`（按管线） | `cel_shading`, `outline`, 平涂色块，大面积风格化；Three.js 避免 `displacement_map`、重体积光和过量粒子 | 风格词：`photorealistic, physically based rendering, natural lighting, true-to-life materials`；落点：PBR、物理灯光、真实相机、克制的后期 |
| `cinematic` | 电影感、电影镜头、大片感、cinematic、film look | `color_grade`（filmic/ACES/AgX）, `dof`, `motion_blur`, `soft_shadows`, `hdri`, `gi`（或 `ray_tracing`） | 轻微 `bloom`, `volumetric`（有介质时）, 轻微 `film_grain`, 轻微 `chromatic_aberration`, 镜头/画幅描述 | 过度 bloom、过重色差/颗粒、全画面糊；没有介质硬上体积光 | 风格词：`cinematic lighting, filmic color management, shallow depth of field, subtle film grain`；落点：tone mapping、DOF、构图与光比 |
| `archviz_product` | 建筑可视化、室内、产品渲染、archviz、product render、工业设计 | `pbr_workflow`, `hdri`, `gi`, `soft_shadows`, `contact_shadows`, `clearcoat`/`fresnel`（按材质）, `ray_tracing`（Cycles）或 `baked_lightmap`/`light_probes`（实时） | `caustics`（玻璃/水等折射材质）, `procedural_noise`（材质微变化）, `dof`（产品）, 轻微 `bloom`, `roughness_map`/`normal_map` | 无意义粒子、卡通描边、过重噪点；实时网页慎用真置换和重光追 | 风格词：`physically based materials, accurate global illumination, clean product lighting`；落点：GI、反射、材质层、干净背景 |
| `anime_cel` | 日系动画、二次元、赛璐璐、anime、cel shaded、Ghibli/新海诚/原神/塞尔达风格参考 | `cel_shading`, `outline`, stylized PBR（背景/材质）, `color_grade` | 轻微 `bloom`, 边缘光, 简化 `soft_shadows`, 风格化 `hdri`/天空 | 写实微凹凸 `normal_map`/`roughness_map` 过重、写实 `sss`、全写实皮肤；参考品牌词不要原样堆叠 | 风格词：`cel shading, clean line art, flat color, discrete shadow bands, stylized PBR`；落点：toon shader、outline 后处理、Blender Shader to RGB + ColorRamp |
| `stylized_3d` | 3D 动画电影、风格化 3D、Pixar/Disney 风格参考、stylized 3D、cute 3D | stylized PBR, `sss`（角色/柔软材质）, `soft_shadows`, `ao`, `hdri`, `dof` | 轻微 `bloom`, `procedural_noise` 做风格化表面变化, `fresnel` 边缘光, `color_grade` | 高频写实纹理、照片级 micro-detail、硬阴影、过量写实 SSS | 风格词：`stylized 3D, appealing proportions, clean shapes, soft subsurface scattering, stylized lighting`；落点：风格化 PBR、柔光、干净造型 |
| `claymation` | 黏土、定格动画、粘土风、claymation、stop-motion、clay render | `procedural_noise`（手工不规则/指纹）, `normal_map`, `roughness_map`, 轻微 `sss`, `soft_shadows`, `contact_shadows`, `ao`, `hdri` | `film_grain`, `color_grade`, `motion_blur`（按动作） | 强金属/镜面清漆、照片级微细节、过锐高光 | 风格词：`clay texture, handmade imperfection, stop-motion look`；落点：程序化黏土材质、柔光、手工不规则 |
| `lowpoly_pixel` | 低模、像素风、复古游戏、low poly、pixel art、PS1 style | 低模/平面着色（风格轴）, 有限色板, `cel_shading`（可选）, `outline`（可选） | 极简 `ao`, 简单主光, 像素化后处理 | PBR 微细节、高分辨率 normal/roughness、真实 GI/光追、复杂粒子 | 风格词：`low poly, flat shading, vertex color, limited palette, pixel art`；落点：低面、平面着色、后处理像素化 |
| `cyberpunk_theme` | 赛博朋克、霓虹、雨夜、cyberpunk、neon noir | `ssr`/`planar_reflection`（湿润反光面）, `volumetric`, `bloom`, `chromatic_aberration`, `color_grade`, `film_grain`, `clearcoat`（湿润/车漆）, `procedural_noise`（湿面破碎）, 夜景 `hdri` | `motion_blur`, `dof`, `fresnel`, `particles`（雨/雾滴，仅场景需要时） | 在非城市/非湿润场景默认加雨、霓虹、湿地反射；全屏过曝 bloom、过重色差 | 主题 preset：高对比霓虹色板、冷暖对比、湿反射、夜景光源；**雨/霓虹招牌/城市是 scene slots，不是通用风格词** |
| `nature_landscape` | 自然风景、户外、森林、草地、山脉、landscape、nature、outdoor | `procedural_noise`, `hdri`, `soft_shadows`, `gi`, `sss`（逆光叶片等半透明材质）, `color_grade` | `volumetric`（有雾/光柱时）, `particles`（尘/花粉/落叶，按场景）, `clearcoat`/`fresnel`（露水/湿润表面）, `dof` | 没有雪却写 snow、没有水却写 planar reflection；正午无雾硬上体积光 | 风格词：`natural lighting, true-to-life materials, atmospheric depth`；落点：程序化地表、HDRI、软阴影、局部透光 |

## 目标冲突速判

- `realism` + `cinematic`：可叠加，电影感作为后期/镜头增强。
- `realism` + `anime_cel`：冲突，先问用户是写实材质还是卡通明暗；可考虑 `stylized_3d` 折中。
- `realism` + `lowpoly_pixel`：冲突，先确定是否真低模；不要同时写 PBR micro-detail。
- `cyberpunk_theme` + `nature_landscape`：只有场景同时包含城市/霓虹和自然元素时才成立，否则询问或删掉主题 preset。
