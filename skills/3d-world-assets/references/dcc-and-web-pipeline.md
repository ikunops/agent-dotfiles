# DCC 资产管线与 Web 实时浏览（Blender + GLB + React + Three.js）

本页把"代码里用原语拼建筑 + 运行时 Canvas 贴图 + 单 HTML"换成可交付的 DCC/Web 管线。结论来自 `castle-concept` 实测（Blender 5.2.2 LTS、Cycles CUDA GTX 1080、three 0.188、Chrome headless），不是对所有工具的保证。

## 1. 资产层级（与空间层级分开）

- L1 原语：只存在于生成器内部（盒、圆柱、锥、挤出、网格）。
- L2 基础件：可复用的最小构件（错缝石块、板岩瓦、木门/梁、铁栅、旗、玻璃、岩层、草簇），材质槽固定。
- L3 结构构件：有结构功能（拱窗/射孔、拱券、垛口/落孔、扶壁、隅石/腰线、托座、尖饰、老虎窗）。
- L4 建筑组件：可组合单元（圆塔/方塔、门楼、墙段、锥/四坡/双坡屋顶、厅堂、铺院、井）。
- L5 建筑：独立建筑（主堡 Keep、门楼、角塔、幕墙、内院、石径）。
- L6 场景：环境（岩台草坡、雪山、天空/云/雾/光）。
- 命名 `L5.keep`、`L4.tower.round.01`、`L3.window.arch.03`；每个 L4/L5 部件独立对象/装配点，**不要全部 union 成一个网格**（否则无法选中/替换/分 LOD）；同一部件内部的石块/瓦片可合批。
- GLB extras：`asset_id`、`level`（数值）、`domain`、`role`、`hotspot`；清单 `castle.asset.json` 记录父子、变换、材质、三角。

## 2. Blender 管线（真实几何 → 贴图 → GLB）

1. **真实几何**：石墙用错缝实体石块、屋面用叠瓦实体、垛口/扶壁/拱券/窗框/吊闸/旗都是网格；不要用运行时 Canvas 贴图或 L1 原语替代高模细节。
2. **材质**：Principled + 程序纹理做观感迭代；但 glTF 不导出 Blender 程序节点，**发布前必须落到贴图**。
3. **UV**：按世界米制做有向箱投影（石墙/屋面 1 UV = 2 m 左右），允许超出 0–1 重复采样；或对关键资产做唯一 UV 图集。
4. **烘焙**：至少烘出可平铺 PBR 集（BaseColor sRGB、切线法线、Roughness、Height、ORM=凹陷遮蔽/粗糙度/金属度），**不要把太阳/天空/雾色烘进贴图**。真正的 Selected-to-Active AO 是加分项；平铺 UV 无法直接套用唯一图集 AO——不要谎称做了全堡唯一图集烘焙。
5. **导出**：GLB 保留节点层级/父子变换/extras；三个 LOD（near/mid/far）保持同名节点，mid/far 去掉草簇、窗饰、独立砌块/瓦片等，被精简的节点保留同名空节点；每包内嵌贴图、0 外链。
6. **空场回读**：新空场景导入每个 GLB，核对节点数、层级、extras、三角、材质/图数、UV、无外链、建筑包围盒；记录字节/三角/图元数。
7. **Web 压缩**：`gltf-transform optimize --compress meshopt --flatten false --join false --instance false --simplify false --palette false --texture-compress webp --texture-size 1024`（保留层级，不 join/不 flatten）；实测 204.6 MB → 37.5 MB（near）、67.1 → 12.4 MB（mid）、15.9 → 2.8 MB（far）。

## 3. Web 端（React 管页面，Three.js 管场景）

- 模块：`CameraController`（轨道/正交/第一人称/机位过渡）、`ModelManager`（GLTFLoader+MeshoptDecoder、LOD 缓存、按 asset_id 查找、dispose）、`InteractionManager`（Raycaster、向上找资产祖先、包围盒/高亮、热点）、`EnvironmentManager`（程序天空/云、太阳、半球光、雾、昼夜、天气、降雪粒子、PMREM）、`EffectsManager`（AgX/曝光、阴影、抗锯齿、Bloom 按需 composer）。
- React 只做 UI/状态；Three.js 在 engine 类里；统计 2–4 Hz 节流，不要每帧 setState。
- 拾取多图元子网格时向上爬父级找 `userData.asset_id`，不要依赖加载器改名后的对象名。
- LOD 切换用距离阈值 + 滞回，切换时保留选中 ID，新场景可用后再释放旧几何/材质/贴图。
- 实测：near 1.31 s ready / 60 FPS / 3,535 calls / 1.51M 三角（GTX 1080）；mid 815 ms / 428k 三角；far 437 ms / 97k 三角。多图元导致中景调用数仍接近近景——合批/剔除是后续优化项，不要用"60 FPS"掩盖调用数。

## 4. 观感对齐检查（离线 vs 实时）

- 同一机位、同一目标/焦距；Web 默认机位按 Blender 相机换算（Blender Z-up → glTF Y-up：`(x,y,z) → (x,z,-y)`；36 mm 横画幅 16:9 垂直 FOV≈32°）。
- 雾按深度分层，只保留约 25–35% 空气透视，别把远山洗成淡蓝白；天空云层要可辨，不是纯色渐变。
- 曝光/环境光/太阳/`envMapIntensity` 调到接近离线终帧；对比图并排记录。
- 用分区均值（天空/建筑/山体/近地）与参考对齐，但注明参考区域取样与遮罩统计不是同一组像素；数值接近不等于视觉通过。

## 5. 交付前反证

- 有没有用运行时 Canvas/程序色替代贴图？有没有用 L1 原语拼 L4/L5？有没有把 848 个部件 union 成 1 个网格？
- 贴图是"可平铺 PBR 集 + 几何细节"还是"唯一图集烘焙"？AO 是否真的接入 GLB？
- 三个 GLB 是否回读过？节点/ID/三角/extras/外链是否对账？Web 包是否保留层级？
- Web 端是否真实加载、拾取、切换、释放、截图、记录 console error？第一人称/昼夜/天气/自动 LOD 是否实测？
- 人工美术签收是否做过？没做就写未验。
