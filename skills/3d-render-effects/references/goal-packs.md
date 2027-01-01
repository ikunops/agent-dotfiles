# 目标包与取舍

按用户目标取候选，合并点名效果后去重。再从[场景槽位](scene-slots.md)确认表面与运动，按[效果目录](effect-catalog.md)过滤。表格按优先级排列，主选通常共 3–6 项，可少选。可选项未经选择不写入正向提示词或实现。

| goal_id | 触发词 | 主选候选 term_id | 可选增强 term_id | 取舍与落点 |
|---|---|---|---|---|
| `realism` | 写实、真实感、去塑料感、photorealistic | `pbr_workflow`, `roughness_map`, `normal_map`, `soft_shadows`, `contact_shadows`, `hdri` | `procedural_noise`, `gi`, `sss`, `clearcoat`, `fresnel`, `displacement_map`, `tessellation`, `color_grade` | 先按[写实诊断](realism-animation-craft.md)定位高光、尺度与接触。剪影有可见起伏且预算允许才做真置换 |
| `cinematic` | 电影感、镜头感、film look | `color_grade`, `soft_shadows`, `dof`, `motion_blur` | `bloom`, `volumetric`, `film_grain`, `chromatic_aberration`, `hdri`, `gi` | 先定构图和光比，再试焦点与快门。画面静止省去运动模糊，按介质放行体积 |
| `archviz_product` | 建筑可视化、产品、archviz、product render | `pbr_workflow`, `hdri`, `gi`, `soft_shadows`, `contact_shadows`, `roughness_map` | `clearcoat`, `fresnel`, `ray_tracing`, `baked_lightmap`, `light_probes`, `caustics`, `dof` | 实时分静态烘焙和动态更新，反射查出屏。焦散核聚光路径与采样成本 |
| `anime_cel` | 动漫、卡通、赛璐璐、cel shaded | `cel_shading`, `outline`, `color_grade` | `bloom`, `soft_shadows`, `hdri` | 约定色阶和线宽。Shader to RGB 仅在确认支持的 Eevee 版本使用，其他管线选兼容分层方法 |
| `stylized_3d` | 风格化 3D、stylized 3D | `soft_shadows`, `ao`, `color_grade` | `pbr_workflow`, `sss`, `dof`, `fresnel`, `procedural_noise` | 用造型、光影分组和受控纹理表现材质，柔软不等于半透明 |
| `claymation` | 黏土、定格、stop-motion | `procedural_noise`, `normal_map`, `roughness_map`, `contact_shadows` | `soft_shadows`, `ao`, `sss`, `film_grain`, `color_grade` | 控手工痕迹尺度，散射须有半透明依据。刻意停格保留节拍 |
| `lowpoly_pixel` | 低模、像素风、low poly、pixel art | 可以只留风格轴 | `cel_shading`, `outline`, `ao` | 平面着色、有限色板与像素化按要求取舍，删高频贴图、写实微表面和多余后期 |
| `cyberpunk_theme` | 赛博朋克、cyberpunk | `color_grade`, `bloom`, `ssr`, `planar_reflection` | `volumetric`, `clearcoat`, `motion_blur`, `particles` | 主题只给色彩与明暗倾向，天气、光源、地点均从槽位取。分区检查反射条件 |
| `nature_landscape` | 自然风景、户外、landscape | `procedural_noise`, `hdri`, `soft_shadows`, `gi` | `sss`, `volumetric`, `particles`, `fresnel`, `color_grade` | 从远近尺度和光照层次入手，透光、介质与粒子按实际来源添加 |

## 冲突处理

- `realism` 与 `cinematic` 可叠加。先校材质和照明，再调镜头、调色与景深。两包共用一份主选清单。
- `realism` 与 `anime_cel` 或 `lowpoly_pixel` 同时出现，先看是否分别限定在材质、造型、背景或主体上。无法兼容时按明确优先级删冲突段。硬要求相斥才问哪个优先。
- 主题与其他目标组合时仅取已确认元素。即使某效果未列入所选包，用户点名也要进入前提检查。不可实现时列明原因、替代与损失，保留原要求待决。
- 纯解释直接按目录答。维护词库时核对主选和可选列所有 ID，风格描述和引擎属性放在取舍列或管线页。
