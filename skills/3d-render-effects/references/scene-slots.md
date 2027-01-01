# 场景槽位与材质填充（Scene Slots）

效果词只给“机制”；场景负责给“表面、颜色、环境、动态、镜头”。**先把槽位填清楚，再从 `effect-catalog.md` 选效果和参数。**

## 1. 槽位结构

| 槽位 | 作用 | 需要写清的内容 |
|---|---|---|
| `subject` | 主体 | 物体/角色/动物/车辆 + 正在发生的动作 |
| `surface` | 主要承接效果的表层 | 雪、草/土壤、湿沥青、岩石、水面/冰面、金属/车漆、皮肤/蜡/玉/叶片、布料等 |
| `material_traits` | 材质属性 | 哑光/光滑、干/湿、粗糙/平整、金属/介电、半透明/不透明、硬/软 |
| `environment` | 环境 | 室内/室外、时间/天气、季节感、大气（晴/雾/雨/尘） |
| `lighting` | 光照 | 主光方向/色温/强度、环境光（HDRI 氛围）、阴影软硬、是否逆光 |
| `dynamics` | 动态 | 运动主体、速度、粒子来源（如有）、风/重力等 |
| `camera` | 相机/构图 | 景别、视角、镜头感、对焦对象、景深 |
| `style_goal` | 目标 | `goal-packs.md` 的 goal id（可叠加） |
| `pipeline` | 管线 | `three.js` / `blender-eevee` / `blender-cycles` + 性能/质量约束 |

## 2. 句式公式

每个效果写成“机制 + 参数 + 预期结果”，不要只写英文单词：

```text
{surface} + {term mechanism} + {scale/strength/roughness/color/…} + {expected visual result}
```

示例（**通用占位**，不要直接复制到具体场景）：

```text
{surface}, multi-scale procedural noise: scale {s}, octaves {n}, color ramp {a→b}, drives {albedo/roughness/height}
{surface}, {roughness range} roughness with {mask} for wet/gloss variation
{surface}, {term} with strength {x}, limited to {budget} for real-time use
```

## 3. 材质词汇表（填槽参考）

| surface / material | 基础属性 | 常用 term_id | 禁用 / 注意 |
|---|---|---|---|
| 雪 Snow | 高粗糙、细颗粒、局部透光、冷色阴影 | `procedural_noise`, `normal_map`（压痕/风纹）, `roughness_map`, `sss`（雪堆）, `hdri`, `soft_shadows`, `contact_shadows`, `color_grade`; 冰面/水洼才加 `planar_reflection` | 不能整片当镜面；不要草/花/暖绿词；`displacement` 在 Three.js 不推荐 |
| 草地 + 土壤 Meadow / soil | 植被哑光、土壤粗糙、露水局部低粗糙、草叶逆光透光 | `procedural_noise`（地表色斑/土壤）, `normal_map`（土壤起伏/草根）, `roughness_map`（露水 mask）, `sss`（向光叶片）, `hdri`, `soft_shadows`, `ao`; 水洼/溪流才加 `planar_reflection` | 草地本身不能 `planar_reflection`；不能出现雪粒/雪雾/冷蓝雪地色；草叶需几何/实例化，不是整片法线 |
| 湿润沥青 Wet asphalt | 基础粗糙、积水低粗糙、反光破碎 | `roughness_map`（干/湿 mask）, `planar_reflection` 或 `ssr`, `procedural_noise`（积水/磨损）, `normal_map`, `hdri` | 不能整条路都是镜面；Three.js 控反射分辨率/对象数；`displacement` 不推荐 |
| 岩石 / 石质 Rock / stone | 粗糙、裂隙遮挡、起伏 | `procedural_noise`, `normal_map`, `roughness_map`, `ao`, `soft_shadows`; `displacement_map` 仅 Cycles/静态高模 | 不要 `clearcoat`/强 Fresnel（除非抛光石材）；实时慎用真置换 |
| 水面 / 冰面 Water / ice | 低粗糙、反射、折射/透光 | `fresnel`, `planar_reflection`, `ssr`/`ray_tracing`, `roughness_map`, `hdri`; `caustics` 仅透明水+接收面且用 Cycles | 不能高粗糙哑光；冰面平面反射仅平整区域 |
| 金属 / 车漆 Metal / car paint | 金属度、涂层高光、环境反射 | `pbr_workflow`, `roughness_map`（金属粗糙度）, `metalness`（PBR 参数）, `clearcoat`, `fresnel`, `hdri`, `ray_tracing`/反射近似 | 金属/不透明材质不用 `sss`；不要用 `cel_shading`（除非风格化） |
| 皮肤 / 蜡 / 玉 / 叶片 Skin / wax / jade / leaf | 半透明、内部散射、柔和边缘 | `sss`, `roughness_map`, `normal_map`, `hdri`, `soft_shadows` | 不透明金属/塑料不适用 `sss`；不要把 SSS 当全场滤镜 |
| 布料 Fabric | 哑光、纤维纹理、接缝遮蔽 | `roughness_map`, `normal_map`, `ao`, `soft_shadows`, `contact_shadows`, `hdri` | 默认不写 `clearcoat`/高反射；透明薄纱才考虑 `sss` 近似 |
| 玻璃 Glass | 低粗糙、透射、反射/折射、焦散 | `fresnel`, `ray_tracing` 或 `ssr`, `roughness_map`, `clearcoat`（可选）, `caustics`（Cycles） | 实时光追默认不可用；不要用 `sss` 代替透射 |

## 4. 场景串词检查（必做）

- 输出前扫描：当前场景是否包含 `snow / ice / grass / meadow / soil / rain / neon / castle / stone` 等具体词；如果来自其他场景示例，删除。
- `planar_reflection` 只能绑定“平整反射面”：水面、冰面、湿路面、抛光地面、镜面；草地、粗糙土面、粗糙岩石不行。
- `sss` 只能绑定半透明材质；`caustics` 只能绑定透明/折射材质；`volumetric` 必须有雾/尘/水汽。
- 粒子颜色/形态必须跟当前场景一致：雪粒≠草屑≠雨滴≠火花。
- 颜色与环境一致：雪地通常是冷调/低饱和阴影（除非灯光设定不同）；草地通常是暖绿/自然光（除非夜景/特殊风格）。
- 如果槽位缺失且无法推断，只问一个最短问题，不要用默认场景填充。

## 5. 两个“同机制、不同场景”的完整填表示例

> 以下是**场景示例**，只演示槽位如何替换；不要把其中任何名词写进通用定义。

### 示例 A：雪地赛车（`goal=realism`，管线 `three.js`）

槽位：

- `subject`: 赛车在雪原赛道疾驰
- `surface`: 积雪路面、冰湖、车漆
- `environment`: 冬季黄昏，冷蓝天空 + 低角度暖夕阳，薄雪雾
- `dynamics`: 轮胎卷起雪雾、高速运动
- `camera`: 低机位追车、浅景深可选

选词与填参：

- `procedural_noise`：雪面多尺度噪声（细粒 + 风纹 + 压痕边缘），冷白→冷蓝色带，驱动 albedo/roughness/bump
- `normal_map`：轮胎压痕与雪面波纹
- `roughness_map`：雪面高粗糙 + 冰面低粗糙局部
- `hdri` + `soft_shadows` + `ao`：冷调黄昏环境光、低角度长树影、车底接触暗部
- `planar_reflection`：仅冰湖面，限制反射对象数
- `sss`：雪堆边缘逆光透光（着色器近似，低权重）
- `particles`：轮胎扬雪（数量上限）、`volumetric`：车灯低密度光柱（可开关）、`motion_blur`、`color_grade`

提示词（示例输出）：

```text
Three.js WebGL real-time render, rally car speeding on a snow track at winter dusk,
snow surface with multi-scale procedural noise (fine grain, wind ripples, compacted track breakup),
normal map tire ruts and snow ripples, roughness map (snow matte, local ice low-roughness),
PBR materials, PMREM HDRI cold dusk lighting, low-angle soft shadows, soft SSAO,
planar reflection only on an ice lake (limited reflected objects), subtle subsurface scattering on snow drifts,
capped snow-spray particle system, low-density volumetric headlight beams (optional),
natural motion blur, cold cinematic color grade, optimized mid-poly mesh, GPU friendly
```

约束：平面反射只作用于冰湖且降分辨率；粒子设上限；体积光低密度/可关闭；不写 displacement/path tracing/Nanite。

### 示例 B：夏日草地动物奔跑（`goal=realism`，管线 `three.js`）

槽位：

- `subject`: 动物在夏日青草地上奔跑
- `surface`: 草地、土壤、小水洼
- `environment`: 夏日晴天，暖阳，树荫斑驳
- `dynamics`: 四肢奔跑、草屑/尘土/花粉、草叶随风
- `camera`: 侧面跟拍、浅景深

选词与填参：

- `procedural_noise`：草地大中小尺度色斑（黄绿/深绿块 + 草丛密度 + 枯草/泥土斑点），驱动地表 albedo/roughness/bump
- `normal_map`：土壤起伏与草根簇；草叶本身用实例化几何/草卡片 + 风摆
- `roughness_map`：草/土高粗糙哑光；露水/水洼局部低粗糙
- `hdri` + `soft_shadows` + `ao`：夏季蓝天暖阳、树冠斑驳软影、草丛根部接触暗部
- `sss`：逆光草叶半透明透光（近似）
- `particles`：奔跑踢起的草屑/尘土/花粉，数量上限
- `motion_blur`：四肢/耳朵/尾巴；`dof` 对焦主体；`color_grade` 暖绿、通透但不过曝

提示词（示例输出）：

```text
Three.js WebGL real-time render, animals running across a summer green meadow,
meadow ground with multi-scale procedural noise (yellow-green and deep-green patches,
grass-clump density variation, dry grass and soil speckles), soil normal map (small bumps and root clumps),
matte roughness map for grass and soil with dew/low-roughness patches, PBR materials,
PMREM HDRI summer daylight, dappled soft tree shadows, soft SSAO, subtle subsurface scattering
on backlit grass blades, capped particles of grass clippings, dust and pollen, natural motion blur
on limbs and ears, shallow depth of field, warm natural color grade, optimized instanced grass,
GPU friendly, no snow, no ice, no snow spray, no cold winter palette
```

约束：草叶用实例化/卡片而非整片法线；粒子限上限；水洼才可用平面反射；明确禁用雪地词。
