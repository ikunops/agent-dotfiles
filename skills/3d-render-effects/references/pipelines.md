# 管线档案与模板（Pipelines）

按用户目标选一个管线，使用对应正向词 / 禁写词 / 模板。模板全部是槽位式：`{...}` 必须替换，不能原样保留。

---

## 1. Three.js / WebGL（浏览器实时 3D）

**定位**：实时 3D 网页；轻量、GPU 友好、面数可控；昂贵效果要数量上限、降分辨率或可开关。

**正向偏好词汇（场景无关，可直接用于需求/提示词）**

```text
Three.js, WebGL, real-time 3D render, PBR, mesh, albedo map, roughness map, normal map,
simple light setup, directional light, point light, environment map, PMREM, tone mapping,
bloom, SSAO, screen space ambient occlusion, planar reflection,
lightweight geometry, optimized mesh, low to mid poly, GPU friendly
```

**风格补充（按目标选，不要同时全写）**

- 写实网页 3D：`clean PBR materials, subtle reflection, soft ambient fill, no heavy volumetric fog`
- 卡通网页 3D：`toon shader, cel shading, outline post process, stylized PBR`

**尽量少写 / 不写**

```text
Nanite, path tracing, heavy displacement, millions of polygons,
baked global illumination, subdivided high poly, cycles render
```

**视觉提示词模板（给参考图 / 视觉描述用）**

```text
Three.js WebGL real-time render, {subject}, {surface/material} with PBR materials,
albedo + roughness + normal maps, PMREM environment lighting, {key_light_description},
subtle bloom, soft SSAO, {optional: planar reflection on {flat_reflective_surface}},
{optional applicable effects}, optimized mesh, low-to-mid poly, GPU friendly,
{composition/camera}, {target resolution if needed}
```

**代码需求模板（给文字模型生成 Three.js 代码用）**

```text
使用 Three.js 构建实时 3D 场景：{scene/subject}。
需求效果：
- {term_id / 术语}：{绑定到哪个 surface}，{关键槽位参数}，{预期视觉结果}
- ...
约束：
1. 中低面优化网格，移动端/浏览器性能优先；
2. 粒子数上限 {N}；平面反射仅用于 {flat_reflective_surface}，限制反射对象/分辨率；
3. SSS/体积光使用近似实现并设开关或低权重；
4. 不使用 path tracing / Nanite / heavy displacement / Cycles 等离线方案；
5. 输出完整可运行代码，附注释，分离材质、灯光、后处理逻辑。
```

**Three.js 支持注意**

- `sss`：着色器近似（wrap/backlight/厚度图），不要承诺原生高质量 SSS。
- `volumetric`：开销高；用低密度/片状假光柱/可选开关；无雾介质不要写。
- `planar_reflection`：可用但需控制 RT 分辨率、反射层和对象数量；粗糙表面不可用。
- `ray_tracing` / `gi` / `caustics`：默认不做光追；GI 用 PMREM/烘焙/探针近似，焦散一般不支持。
- `displacement_map`：实时网页不推荐，改法线/高度近似或静态烘焙。
- `outline` / `cel_shading`：需自定义 shader/后处理，写入需求时说明“toon shader / outline post process”。
- 静态场景可用 `baked_lightmap`；动态场景用实时光/环境贴图/简化探针。

---

## 2. Blender Eevee（实时预览 / 动画）

**定位**：Blender 内置实时预览渲染，适合动画、预览、快速迭代；比 Three.js 自由，支持 SSR、体积、接触阴影、SSS 等，但不是路径追踪。

**正向偏好词汇**

```text
Blender Eevee render, real-time preview, PBR, screen space reflections,
volumetric light, volumetric fog, contact shadows, soft shadow, bloom,
depth of field, subsurface scattering, light probes
```

**风格补充**

```text
PBR textures, stylized lighting, clean topology reference
```

（`clean topology reference` 仅在“建模参考/资产”需求中使用；纯渲染不一定加。）

**尽量不写 / 避免混用**

- `cycles path tracing`（除非明确切换 Cycles）
- `heavy displacement`（除非明确要求；Eevee 真置换开销高）
- `Three.js / WebGL` 等实时网页词

**视觉提示词模板**

```text
Blender Eevee render, {subject}, {surface/material} with PBR textures,
{lighting/environment description},
{applicable effects: SSR / contact shadows / volumetric fog / SSS on {translucent_material}},
{camera / DOF}, {style_reference if any}
```

**bpy 需求模板（Eevee）**

```text
在 Blender 中使用 Eevee 渲染，编写 bpy 脚本完成场景搭建：{scene/subject}。
需求效果：
- {term_id / 术语}：{绑定到哪个 surface}，{关键槽位参数}，{预期视觉结果}
- ...
约束：
1. 开启 Eevee 对应功能：{SSR / 体积光 / 接触阴影 / 其他适用项}；
2. 材质节点规范，PBR 流程；
3. 相机、灯光参数合理，适合 {动画/静帧预览}；
4. 输出脚本，执行后得到该场景；{采样/阴影/分辨率设置}。
```

**Eevee 支持注意**

- `ray_tracing`：不是 Cycles 路径追踪；屏幕空间/近似为主，不要写成“物理正确光追”。
- `caustics`：弱，不建议作主效果；需要时改用 Cycles。
- `displacement_map`：⚠️ 开销高，非明确需求不用。
- `ssr` / `planar_reflection` / `volumetric` / `contact_shadows` / `sss`：可用。
- 建模参考需求额外加：`clean hard surface model, topology flow friendly, quad mesh, suitable for modeling in Blender, edge loops clear, no messy overlapping geometry`。

---

## 3. Blender Cycles（离线路径追踪）

**定位**：离线高质量静帧 / 资产渲染；可上重效果：路径追踪、GI、焦散、真置换、SSS、高模/细分。

**正向偏好词汇**

```text
Blender Cycles render, path tracing, physically accurate light, global illumination,
caustics, subsurface scattering, displacement map, high poly, subdivision surface,
detailed texture, filmic color management, light baking, noise free
```

**风格补充**

```text
physically based materials, accurate global illumination, filmic color grade, noise-free, ultra detailed
```

**尽量不写 / 避免混用**

```text
webgl, three.js, performance optimization, low quality
```

（实时性能/网页约束词不适用于 Cycles；不要写 `low poly` 除非风格目标本身是低模。）

**视觉提示词模板**

```text
Blender Cycles path tracing render, {subject}, {surface/material} with physically based materials,
{applicable effects: GI / ray-traced reflection / displacement on {displaceable_surface} /
SSS on {translucent_material} / caustics with {transmissive_material}},
{lighting}, {camera/DOF}, filmic color management, noise-free, {resolution}
```

**bpy 需求模板（Cycles）**

```text
在 Blender 中使用 Cycles 路径追踪渲染，编写 bpy 脚本。
需求效果：
- {term_id / 术语}：{绑定到哪个 surface}，{关键槽位参数}，{预期视觉结果}
- ...
约束：
1. 材质支持置换 / 次表面散射 / 焦散等按适用项；
2. 采样设置合理，开启降噪；
3. 输出 bpy 脚本，附带渲染设置；
4. {分辨率/相机/输出格式}。
```

**Cycles 支持注意**

- `ray_tracing`、`gi`、`caustics`、`displacement_map`、`sss`、`tessellation`：原生可用。
- `ssr`：不适用（用光追代替）；`volumetric` 可用（体积材质）；`hdri`、`soft_shadows`、`ao` 可用。
- 焦散需要透明/折射材质 + 光源 + 接收面，不要无介质硬加。

---

## 4. 管线选择速查

| 需求 | 选管线 |
|---|---|
| 浏览器可交互 3D、网页、移动端性能 | `three.js` |
| Blender 快速预览、动画、Eevee 功能 | `blender-eevee` |
| Blender 离线静帧、照片级、光追/焦散/真置换 | `blender-cycles` |
| 需要直接生成代码 | `three.js` 代码需求模板 |
| 需要 Blender 自动建模/渲染 | Eevee 或 Cycles 的 bpy 需求模板 |

## 5. 输出前检查

- 模板里的 `{...}` 是否全部填完；是否残留 `castle`、`snow`、`wet asphalt` 等示例词。
- Three.js 是否包含 `path tracing / Nanite / cycles render` 等禁写词；Blender Cycles 是否残留 `webgl / performance optimization`。
- 每个 `⚠️` 效果是否写明近似/上限；每个 `❌` 效果是否被拦截或替换。
- 画质词是否被错误地当成代码保证；如需要，改写成具体分辨率/采样/贴图参数。
