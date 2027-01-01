# 目标包与取舍

按用户目标取候选，合并点名效果后去重。再从[场景槽位](scene-slots.md)确认表面与运动，按[效果目录](effect-catalog.md)和[管线预算](pipelines.md)过滤。只启用满足前提且预算允许的项，避免整表套用。叠加目标后主选通常共 3–6 项，简单风格可更少。可选项未经选择不写入正向提示词或实现。

## 九个目标包

| goal_id | 触发词 | 主选候选 term_id | 可选增强 term_id | 取舍与落点 |
|---|---|---|---|---|
| `realism` | 写实、真实感、去塑料感、photorealistic | `pbr_workflow`, `roughness_map`, `normal_map`, `soft_shadows`, `contact_shadows`, `env_light` | `procedural_noise`, `weathering`, `decal`, `hdri`, `gi`, `sss`, `clearcoat`, `fresnel`, `displacement_map`, `tessellation`, `color_grade` | 先按[写实诊断](realism-animation-craft.md)定位高光、尺度与接触。按使用痕迹做旧，剪影有可见起伏才评估真置换 |
| `cinematic` | 电影感、镜头感、film look | `color_grade`, `soft_shadows`, `dof`, `motion_blur` | `bloom`, `volumetric`, `volumetric_light`, `film_grain`, `chromatic_aberration`, `env_light`, `hdri`, `gi` | 先定构图和光比，再试焦点与快门。画面静止省去运动模糊，介质与定向光齐备才做光柱 |
| `archviz_product` | 建筑可视化、产品、archviz、product render | `pbr_workflow`, `env_light`, `gi`, `soft_shadows`, `contact_shadows`, `roughness_map` | `hdri`, `decal`, `clearcoat`, `fresnel`, `ray_tracing`, `planar_reflection`, `baked_lightmap`, `light_probes`, `caustics`, `dof` | 标识可用贴花。实时分静态烘焙和动态更新，反射查出屏。焦散核聚光路径与采样成本 |
| `anime_cel` | 动漫、卡通、赛璐璐、cel shaded | `cel_shading`, `outline`, `color_grade` | `bloom`, `soft_shadows`, `env_light` | 约定色阶和线宽。Shader to RGB 仅在确认支持的 Eevee 版本使用，其他管线选兼容分层方法 |
| `stylized_3d` | 风格化 3D、stylized 3D | `soft_shadows`, `ao`, `color_grade` | `pbr_workflow`, `sss`, `dof`, `fresnel`, `procedural_noise` | 用造型、光影分组和受控纹理表现材质，柔软不等于半透明 |
| `claymation` | 黏土、定格、stop-motion | `procedural_noise`, `normal_map`, `roughness_map`, `contact_shadows` | `soft_shadows`, `ao`, `sss`, `film_grain`, `color_grade` | 控手工痕迹尺度，散射须有半透明依据。刻意停格保留节拍 |
| `lowpoly_pixel` | 低模、像素风、low poly、pixel art | 可以只留风格轴 | `cel_shading`, `outline`, `ao` | 平面着色、有限色板与像素化按要求取舍，删高频贴图、写实微表面和多余后期 |
| `cyberpunk_theme` | 赛博朋克、cyberpunk | `color_grade`, `bloom`, `env_light` | `planar_reflection`, `ssr`, `volumetric`, `volumetric_light`, `decal`, `clearcoat`, `motion_blur`, `particles` | 主题只给色彩与明暗倾向，天气、光源、地点均从槽位取。分区检查反射条件 |
| `nature_landscape` | 自然风景、户外、landscape | `procedural_noise`, `env_light`, `soft_shadows`, `gi` | `hdri`, `weathering`, `sss`, `volumetric`, `volumetric_light`, `particles`, `fresnel`, `color_grade` | 从远近尺度和光照层次入手，透光、介质与粒子按实际来源添加 |

## 场景选型速查

按场景从同一候选池缩选。下列为起点，不与上表累加。无外部资产时可用程序天空或半球光，镜面贡献另核环境采样。

| scene | 常用主选 | 常见慎用或不用 |
|---|---|---|
| 实时网页首屏 | `env_light`、`procedural_noise`、`roughness_map`、`soft_shadows` | 先保首屏加载、留白与帧时。慎用全屏追踪、高步数体积和透明粒子叠层，无对应材质时删贴图 |
| 写实静帧 | `pbr_workflow`、`env_light`、`normal_map`、`roughness_map`、`soft_shadows` | 静止画面省运动模糊。避免全表面同幅做旧、重复遮蔽或过强虚化 |
| 电影短片 | `env_light`、`soft_shadows`、`color_grade`、`motion_blur`、`dof` | 运动和焦点有依据才加快门与离焦。无介质省光柱，细线多时慎用辉光和逐帧颗粒 |
| 产品建筑 | `pbr_workflow`、`env_light`、`roughness_map`、`soft_shadows`、`contact_shadows` | 保护标识和材质本色。避免无依据风化、色差或重调色。已有接触暗部时慎叠 AO |
| 卡通低模 | `cel_shading`、`outline`、`color_grade` | 仅按画风取舍。纯平涂可全省，避免写实微纹理、密集污渍和复杂反射 |

## 反射方案选择

按还原需求依次评估 `ray_tracing`（C）> `planar_reflection`（平整面）> `ssr`（屏内可见源）> 外廓遮罩／解析天空。跳过管线不支持或前提不符的项，可直接选满足目标的低成本方案。用户指定算法时保留原要求并说明差距。

| 路径 | 何时值得用 | 成本、失效与回退 |
|---|---|---|
| Cycles 追踪 | 曲面、画外源或精细遮挡影响主体 | 反弹和采样增加时间，低采样易有噪点。先核光泽路径与收敛 |
| 镜像相机或平面探针 | T/E 有平整、清晰的反射区，需画外信息 | 额外视图、裁切与纹理开销。限制对象层、尺寸与更新率，查滞后。大起伏面会错位 |
| 屏幕空间反射 | T/E 近景动态细影可读、源大多在屏内，能取匹配的颜色、深度和法线且帧时有余量 | 限区域、距离、步数和分辨率，测开关差。出屏、遮挡或漏命中时按置信度渐退到环境或探针，查边缘闪断 |
| 外廓遮罩／解析天空 | 只需大形明暗或方向高光，局部细影收益低 | 按反射方向查轮廓与天空，成本低，损失细缝、局部遮挡与深度视差。侧视核错位 |

**scene · 起伏海面**　远处倒影被波纹打碎时，先按扰动法线采天空，用外廓遮罩压出岸影。只有近岸动态细节明显改善且实测有余量才试局部 SSR，避免默认增加独立缓冲和全屏查找。

## 冲突处理

- `realism` 与 `cinematic` 可叠加。先校材质和照明，再调镜头、调色与景深。两包共用一份主选清单。
- `realism` 与 `anime_cel` 或 `lowpoly_pixel` 同时出现，先看是否分别限定在材质、造型、背景或主体上。无法兼容时按明确优先级删冲突段。硬要求相斥才问哪个优先。
- 主题与其他目标组合时仅取已确认元素。即使某效果未列入所选包，用户点名也要进入前提检查。不可实现时列明原因、替代与损失，保留原要求待决。
- 纯解释直接按目录答。维护词库时核对主选和可选列所有 ID，风格描述和引擎属性放在取舍列或管线页。
