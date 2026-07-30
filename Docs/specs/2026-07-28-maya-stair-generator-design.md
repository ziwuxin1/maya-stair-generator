# Maya 参数化楼梯生成器插件 — 设计文档

- 日期：2026-07-28
- 目标版本：Maya 2026.3（Python 3 / PySide6）
- 技术基线：maya.api.OpenMaya（OpenMaya 2.0）+ PySide6
- 用途定位：麦壳思课程教学案例（代码按"可分节讲解"组织，注释为中文，兼顾可实际使用）

---

## 1. 概述

开发一个参数化楼梯生成器插件。核心是一个 `stairGenerator` 自定义 DG 节点（MPxNode）：参数在 Channel Box 或 PySide6 面板中改动后，视口中的楼梯 mesh 实时重建。支持直梯、L 型、U 型三种梯型；几何上分为台阶（踏板）、踢面、侧梁、栏杆四类构件，四类各自带独立材质实时分色；提供"烘焙定型"把活的程序化楼梯转为普通单 mesh（保留四个材质面组 + 四个面选择集）；配 PySide6 参数面板、shelf 按钮和拖拽安装脚本。

## 2. 目标与非目标

**目标**

1. Channel Box 拖参数 → 视口实时重建，无卡顿（毫秒级 compute）。
2. 四类构件（台阶/踢面/侧梁/栏杆）实时分色显示，所见即所得。
3. 直梯 / L 型 / U 型三种梯型，含转折平台。
4. 侧梁两种样式：封闭侧板、锯齿式。
5. 栏杆 = 扶手 + 立柱，可选左/右/双侧/无。
6. 烘焙定型：一键转普通 mesh，含四材质面组 + 四面选择集，可一步撤销。
7. PySide6 参数面板与 Channel Box 双向同步；shelf 按钮；拖拽安装。
8. 代码模块化，每个模块可独立成课；布局求解层纯 Python 可脱离 Maya 测试。

**非目标（明确不做）**

- 螺旋梯、扇形梯、异形踏步。
- 栏杆竖条（栏杆芯）、雕花等高细节样式。
- 精细 UV 排版（只做够用级盒式投影 UV）。
- 引擎导出（FBX 导出由用户在烘焙后用 Maya 自带流程完成）。
- 多语言 UI（面板文案为中文）。

## 3. 架构方案

### 3.1 备选方案与决策

| 方案 | 思路 | 结论 |
|---|---|---|
| **A. 四路 mesh 输出（采用）** | 一个节点四个输出 mesh 属性，连四个 shape，各自对象级指定材质 | 分色永不因拓扑重建断开；零回调机制；性能最好；四类几何代码天然分离，最适合分节授课 |
| B. 单 mesh + 回调重指定面材质 | 输出单 mesh，事件回调按面区间重指定材质 | 否决：DG compute 中禁止改材质连接，回调机制在 undo/打开文件/引用下脆弱，拖参数时性能差 |
| C. 单 mesh + 顶点色预览 | 预览分色写顶点色，烘焙时才给真材质 | 否决：顶点色非真材质，需手动开视口显示，预览与成品割裂 |

方案 A 的"缺点"（调参阶段是一组四个 shape 而非单 mesh）由烘焙环节补齐：烘焙产物即"单 mesh + 四材质面组 + 选择集"的标准交付。

### 3.2 场景结构与数据流

```
stair1 (transform 组)
 ├─ stair1_treadShape     ← stairGenerator1.outTreadMesh
 ├─ stair1_riserShape     ← stairGenerator1.outRiserMesh
 ├─ stair1_stringerShape  ← stairGenerator1.outStringerMesh
 └─ stair1_railShape      ← stairGenerator1.outRailMesh
```

- `stairGenerator1` 是 DG 节点，出现在各 shape 的历史（Channel Box INPUTS 区）。选中 transform 或任意 shape 即可在 Channel Box 编辑其全部参数。
- 所有输入属性 `attributeAffects` 到全部四个输出；任一参数变化 → Maya 标脏 → compute 一次性重建四路 mesh（`MFnMeshData` 建容器 + `MFnMesh.create` 写入）。
- 实时性完全由 Maya DG 求值驱动，无回调、无 scriptJob 参与重建。

### 3.3 节点定义

- 节点名 `stairGenerator`，`maya_useNewAPI = True`。
- TypeId 暂用测试段 `0x0007F001`（课程内部使用；若公开分发需向 Autodesk 申请正式 ID 段，课上作为知识点说明）。
- 输出属性四个：`outTreadMesh` / `outRiserMesh` / `outStringerMesh` / `outRailMesh`（kMesh，不可写、不可存储）。

### 3.4 创建命令

注册 MPxCommand `stairGenCreate`：用 `MDagModifier` / `MDGModifier` 创建 transform + 四 shape + 生成节点、完成连线、确保材质存在并指定、选中 transform。doIt/redoIt/undoIt 齐全，创建整体可一步撤销。shelf 按钮与 PySide6 面板均调用此命令。

### 3.5 材质

首次创建时确保存在四个共享材质（已存在则复用，不重复创建）：

| 材质 | 指定对象 | 预设颜色 |
|---|---|---|
| MAT_stairTread | treadShape | 木色 |
| MAT_stairRiser | riserShape | 浅灰 |
| MAT_stairStringer | stringerShape | 深灰 |
| MAT_stairRail | railShape | 金属蓝灰 |

均为 standardSurface；多个楼梯实例共享同一套材质。

## 4. 参数规范

单位：cm（Maya 默认线性单位）。默认值按真实人体尺度。

| 属性 | 类型 | 默认 | 范围 | 说明 |
|---|---|---|---|---|
| stairType | enum | 0 Straight | Straight/L/U | 梯型 |
| stepCount | int | 12 | 2–100（L/U 最小 3） | 踏步总数（= 竖向爬升的阶数，每阶高 = totalHeight ÷ stepCount） |
| totalHeight | float | 240 | ≥10 | 总高固定；每阶高 = totalHeight ÷ stepCount（派生，不存储） |
| stairWidth | float | 120 | ≥10 | 梯段宽 |
| stepDepth | float | 30 | ≥5 | 每阶进深 |
| treadThickness | float | 5 | 0.5–20 | 踏板厚度 |
| stringerStyle | enum | 0 Closed | Closed/Sawtooth | 封闭侧板 / 锯齿式 |
| stringerWidth | float | 8 | 1–50 | 侧梁厚度（侧板厚 / 锯齿梁宽） |
| railSide | enum | 3 Both | None/Left/Right/Both | 栏杆位置 |
| railHeight | float | 90 | 20–200 | 扶手离踏面高度 |
| postSpacing | float | 50 | 10–500 | 立柱最大间距，每段内均分 |
| postWidth | float | 4 | 1–20 | 立柱方形截面边长 |
| railRadius | float | 3 | 0.5–15 | 扶手杆半径（以方杆盒体近似表现） |
| landingIndex | int | 6 | 1 – stepCount−1 | 转折平台位置 = 第一跑台阶数（仅 L/U） |
| turnDirection | enum | 0 Left | Left/Right | 转折方向（仅 L/U） |
| flightGap | float | 10 | 0–200 | U 型两跑间隙（仅 U） |

**梯型语义**

- 直梯：一跑 stepCount 阶到顶。
- L 型：第一跑 landingIndex 阶 → 方形转折平台（边长 = stairWidth）→ 沿 turnDirection 转 90° 第二跑走完剩余 stepCount − landingIndex 阶。
- U 型：同 L，但第二跑反向 180°，平台为长方形（宽 = 2 × stairWidth + flightGap，深 = stairWidth）。
- **台阶分配（消除二义）**：平台不额外占步数，平台板即"第 landingIndex 阶的放大踏面"（台面高 = landingIndex × 每阶高）。第一跑绘制 landingIndex − 1 个普通踏板 + 平台板；第二跑绘制 stepCount − landingIndex 个踏板，最后一阶踏面与 totalHeight 平齐。两跑踏步数之和恒等于 stepCount。
- 平台板归台阶面组；平台段栏杆归栏杆面组；平台无踢面；平台外沿由侧梁样式延续包边（封闭侧板延续为水平板；锯齿式在平台段退化为水平直梁）。

## 5. 几何生成层

两层分离：**布局求解** → **构件生成**。

### 5.1 布局求解（layout.py，纯 Python，零 Maya 依赖）

输入参数字典，输出布局描述（纯数据类）：

- `Flight`（跑段）：起点 (x,y,z)、朝向单位向量、台阶数、起始阶序号。
- `Landing`（平台）：中心位置、长宽、朝向、台面高度。

直梯 → `[Flight]`；L 型 → `[Flight, Landing, Flight(90°)]`；U 型 → `[Flight, Landing, Flight(180°)]`。此层可用 pytest 独立测试，也便于课堂先讲纯数学再进 Maya。

### 5.2 构件生成（parts/，四模块对应四面组）

每个 builder 接收布局描述 + 参数，向所属 MeshBuffer 追加几何：

- `treads.py`：沿跑段逐阶生成踏板盒体；平台板亦在此生成。
- `risers.py`：相邻两阶间的竖直踢面薄板（厚度取 treadThickness 的固定比例 0.4，不单独开参数）。
- `stringers.py`：Closed = 沿跑段斜置的六面棱柱侧板，上沿包住台阶端面；Sawtooth = 沿台阶上沿的锯齿轮廓棱柱，台阶搭在其上。两样式各一函数，enum 分派。平台段：Closed 延续为水平侧板包住平台外沿；Sawtooth 退化为水平直梁，与前后跑段侧梁端点对接。
- `railings.py`：扶手 = 沿跑段坡度倾斜的细长盒体（截面 2×railRadius）；立柱 = 方形盒体，按 postSpacing 在每段内均分、落在踏面上；平台段扶手水平；railSide 控制左/右/双侧；跑段与平台转角处扶手端点对接（不做圆角过渡）。

### 5.3 MeshBuffer（mesh_buffer.py）

攒 `points / faceCounts / faceConnects / uvs` 数组的小工具类，提供 `append_box()`、`append_prism(profile, path)` 等原语。四个 builder 各写各的 buffer；compute 末尾对每路输出各调一次 `MFnMesh.create()` + `setUVs/assignUVs`。MFnMesh 只在出口出现，几何逻辑不与 Maya API 纠缠。

### 5.4 UV 与法线

每个盒体/棱柱生成时写盒式投影 UV（0–1 空间，够用级）。法线由 MFnMesh 默认计算（盒体硬边正确）。课程中说明生产管线会替换为自动展 UV 或引擎三面映射。

### 5.5 性能预期

最重场景（U 型 + 双侧栏杆 + 锯齿侧梁，100 阶）约数百盒体、数千面；纯 Python compute 毫秒级，拖滑杆实时。

## 6. UI 面板（ui/panel.py）

- PySide6 单例 Dialog，经 shiboken6 `wrapInstance` parent 到 Maya 主窗口。
- 原则：**节点是唯一数据源，面板只是 Channel Box 的另一张脸**。
- 顶部："创建楼梯"按钮 + 目标楼梯下拉框（列出场景中所有 stairGenerator，默认跟随当前选择）。
- 中部：参数控件按"整体 / 侧梁 / 栏杆 / 转折"分组；滑杆 + 数值框，enum 用下拉。控件改动 → `cmds.setAttr`；反向用一个 scriptJob 监听目标节点属性变化刷新控件（仅刷 UI，不参与重建）。
- 底部："烘焙定型"按钮。
- 面板关闭时清理 scriptJob；目标节点被删时下拉框自动刷新。

## 7. 烘焙定型（bake.py）

对目标楼梯执行（整体包在一个 undoChunk 内，可一步撤销）：

1. duplicate 四个 shape（复制体自动脱离生成节点）。
2. `polyUnite` 合并为单 mesh（构件本就分离，不焊接顶点）；材质自动落为面级指定 → 四材质面组成立。
3. 创建四个面选择集：`stairTreadFaces / stairRiserFaces / stairStringerFaces / stairRailFaces`。
4. 删除原程序化楼梯（transform + 生成节点），成品命名 `stairBaked#`，删除历史。

## 8. 安装与 shelf

- `install.mel` 拖入视口：把 `scripts/` 加入 Python 路径（userSetup 追加）、拷贝插件文件到用户 plug-ins 目录、加载插件、在当前 shelf 创建带图标按钮（点击打开参数面板）。
- shelf.py 提供独立的按钮创建函数，供 install 调用，也可手动调用重建按钮。

## 9. 错误处理

三道防线：

1. 属性定义时 setMin/setMax 钳制，Channel Box 无法拖出非法值。
2. compute 内防御性 clamp 派生值：landingIndex 夹在 [1, stepCount−1]；L/U 下 stepCount < 3 时按 3 计算并 displayWarning。
3. compute 整体 try/except：异常时 `MGlobal.displayError` 输出具体原因，保留上一次成功的输出 mesh，不崩溃、不清空视口。

UI 层：目标节点不存在/被删时禁用参数区并提示；烘焙前校验目标有效。

## 10. 测试策略

- **纯 Python 单测（pytest，不需 Maya）**：layout.py —— 断言各梯型跑段数、起点、朝向、高度分布、平台尺寸；参数边界（landingIndex 极值、stepCount 最小值）。
- **mayapy 冒烟测试（maya.standalone）**：加载插件 → stairGenCreate → 逐参数 setAttr → 按公式断言四路 mesh 面数/点数 → 切换三种梯型与两种侧梁样式 → 烘焙 → 断言单 mesh、四材质面组、四选择集存在 → undo 烘焙恢复活楼梯。
- 面数公式随构件模块一起维护（如直梯踏板面数 = stepCount × 6）。

## 11. 模块结构

```
Maya Stair Plugin/
├─ install.mel                      # 拖拽安装
├─ plug-ins/
│  └─ stairGeneratorPlugin.py       # 插件入口：注册节点 + stairGenCreate 命令
├─ scripts/stair_generator/
│  ├─ __init__.py
│  ├─ params.py                     # StairParams + PARAMS 元数据 + 钳制/滑杆换算（纯 Python）
│  ├─ node.py                       # StairGeneratorNode（MPxNode：属性定义 + compute）
│  ├─ layout.py                     # 布局求解（纯 Python）
│  ├─ mesh_buffer.py                # MeshBuffer 几何原语（六面体 / 棱柱 / 盒式 UV）
│  ├─ parts/
│  │  ├─ treads.py  risers.py  stringers.py  railings.py
│  ├─ materials.py                  # 四材质创建/复用与指定
│  ├─ create_cmd.py                 # stairGenCreate（MPxCommand，undo 支持）
│  ├─ bake.py                       # 烘焙定型
│  ├─ ui/panel.py                   # PySide6 参数面板（滑杆 + 数值框）
│  ├─ shelf.py                      # shelf 按钮
│  └─ installer.py                  # 安装逻辑（.mod 模块描述文件）
├─ icons/stairGen.png
└─ tests/
   ├─ test_params.py  test_layout.py  test_mesh_buffer.py    # pytest 纯单测
   ├─ test_treads.py  test_risers.py  test_stringers.py  test_railings.py
   └─ test_smoke_maya.py            # mayapy 冒烟测试
```

## 12. 课程分阶里程碑

每阶段结束插件均处于可运行状态：

| 阶段 | 内容 | 对应模块 |
|---|---|---|
| M1 | 节点跑通：直梯踏板 + 创建命令 + 实时重建 | node / mesh_buffer / treads / create_cmd / materials |
| M2 | 踢面 + 两种侧梁样式 | risers / stringers |
| M3 | L / U 布局求解 + 转折平台 | layout / treads(`_landing_board`) / stringers(`_landing_beams`) |
| M4 | 栏杆（扶手 + 立柱） | railings |
| M5 | PySide6 参数面板 | ui/panel |
| M6 | 烘焙定型 + 安装分发 + 测试 | bake / install.mel / shelf / installer / tests |

> M3 会回头修改 M1/M2 已写好的 `treads.py` 与 `stringers.py`——平台的板与梁分别由这两个模块承担。
> 这不是返工，而是 `Flight` / `Landing` 多态见效的一课：布局层新增一种元素，构件层只加一个分支。
