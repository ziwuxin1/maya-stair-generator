<p align="center"><img src="assets/maxs-logo.png" width="420" alt="MAXs"></p>

<p align="center"><b>Maya 参数化楼梯生成器 · 直行 / L 型 / U 型 / 螺旋 · 多层楼梯 · 实时分色 · 烘焙定型</b><br>
Parametric stair generator for Maya — straight / L / U / spiral, multi-storey, live per-part materials, bake to static</p>

<p align="center">
  <a href="https://github.com/ziwuxin1/maya-stair-generator/stargazers"><img src="https://img.shields.io/github/stars/ziwuxin1/maya-stair-generator?style=flat&logo=github&label=stars&color=e05d44" alt="stars"></a>
  <a href="https://github.com/ziwuxin1/maya-stair-generator/releases/latest"><img src="https://img.shields.io/github/v/release/ziwuxin1/maya-stair-generator?label=release&color=fe7d37" alt="release"></a>
  <img src="https://img.shields.io/badge/tests-90%20passed-2ea44f" alt="tests">
  <img src="https://img.shields.io/github/last-commit/ziwuxin1/maya-stair-generator?label=updated&color=9f7be1" alt="updated">
  <br>
  <img src="https://img.shields.io/badge/platform-Maya%202026-1f6feb" alt="platform">
  <img src="https://img.shields.io/badge/stack-Python%203%20%2F%20PySide6-8957e5" alt="stack">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="license"></a>
</p>

# Maya 参数化楼梯生成器

MAXs Education 麦壳思游戏CG教育 出品。

面向 Maya 2026.3（Python 3 / PySide6）的参数化楼梯生成器插件。核心是一个 `stairGenerator` 自定义 DG 节点（MPxNode）：参数在 Channel Box 或 PySide6 面板中改动后，视口中的楼梯 mesh 实时重建。

> **装插件请到 [Releases](https://github.com/ziwuxin1/maya-stair-generator/releases/latest) 下载 `maya-stair-generator-x.y.z.zip`，不要下 Source code**——后者是 GitHub 自动生成的，含实现计划、测试等开发脚手架，装插件用不上。

- **四种梯型**：直行 / L 型 / U 型（含转折平台）/ 螺旋（极坐标求解，侧梁语义变为细分中心柱）
- **多层楼梯**：层数 1–20，层与层接续上一层终点——U 型自然形成折返楼梯间，L 型每层转 90°，螺旋继续盘旋而上
- **四类构件独立输出、实时分色**：踏板 / 踢面 / 侧梁 / 栏杆，各带独立材质，分色永不因拓扑重建断开
- **自动软硬边**：按相邻面夹角判定，阈值可调（默认 30°）。平面盒体保持硬边，螺旋中心柱的 24 段细分自动转软边
- **台阶数两种驱动**：直接给阶数，或由层高 ÷ 目标踏步高自动推导
- 侧梁两种样式：封闭侧板 / 锯齿式（每侧一根实心连通棱柱）
- 栏杆 = 扶手 + 立柱，可选无 / 左 / 右 / 双侧
- **一键烘焙定型**：活的程序化楼梯 → 普通单 mesh（保留四材质面组 + 四个面选择集），可一步撤销
- **PySide6 面板**：三主题色页签、滑杆 + 数值框、**中英文实时切换**（选择存入 optionVar，重启仍生效）
- 布局求解层为纯 Python，零 Maya 依赖，**90 个用例可脱离 Maya 用 pytest 跑**

相关文档：

- 设计文档：[`Docs/specs/2026-07-28-maya-stair-generator-design.md`](Docs/specs/2026-07-28-maya-stair-generator-design.md)
- 实现计划：[`Docs/plans/2026-07-28-maya-stair-generator.md`](Docs/plans/2026-07-28-maya-stair-generator.md)

---

## 1. 安装

把仓库根目录下的 **`install.mel` 从资源管理器拖进 Maya 视口**即可。安装完成后会弹出"安装完成"确认框，当前 shelf 页上出现名为 `stairGen` 的台阶图标按钮。

### 安装做了什么

`install.mel` 用 `whatIs` 反查自身路径，得到仓库根目录，然后调用 `stair_generator.installer.install()`，它做三件事：

1. **写 Maya 模块描述文件（`.mod`）** —— 在 `<我的文档>/maya/modules/stairGenerator.mod` 写入一行：

   ```
   + stairGenerator 1.0 <仓库根目录绝对路径>
   ```

   Maya 启动时扫描 `modules` 目录，按这行把该目录下的 `plug-ins/` 挂到 `MAYA_PLUG_IN_PATH`、`scripts/` 挂到 `PYTHONPATH`、`icons/` 挂到 `XBMLANGPATH`。
2. **当前会话立即可用** —— 把 `scripts/` 注入 `sys.path` 并 `loadPlugin` 插件文件，不必等重启。
3. **创建 shelf 按钮** —— 在当前 shelf 页放一个 `stairGen` 按钮（点击打开 PySide6 参数面板）；重复安装会先删掉同名旧按钮再新建。

### 三个要点

- **不复制任何文件。** `.mod` 只是把源目录注册进 Maya 的搜索路径，仓库放在哪里就在哪里用，改代码即改插件，无需重新安装。
- **重启后永久生效。** `.mod` 是持久配置：重启 Maya 后 `plug-ins` / `scripts` / `icons` 自动在路径上，可以直接按短名加载：

  ```python
  import maya.cmds as cmds
  cmds.loadPlugin("stairGeneratorPlugin.py")
  ```

- **路径含空格没问题。** 本仓库路径 `G:/Claude Code Projects/Maya Plugins` 本身就带空格，已实测 `.mod` 三条路径注册与短名 `loadPlugin` 均正常。

> **与设计文档的差异（实现级细化）**：spec 第 8 节原写"拷贝插件文件到用户 plug-ins 目录"，实现改用 Maya 模块描述文件（`.mod`）注册源目录，**不拷贝文件**。对用户而言行为不变（拖一次、重启后依然可用），但避免了源码与安装副本不同步的问题。

### 卸载

删除 `<我的文档>/maya/modules/stairGenerator.mod`，并手动删掉 shelf 上的 `stairGen` 按钮即可。仓库目录本身可随意移动或删除。

---

## 2. 快速上手

1. **打开面板** —— 点 shelf 上的 `stairGen` 按钮（等价于在脚本编辑器执行 `import stair_generator.ui.panel as sp; sp.show()`）。
2. **创建楼梯** —— 点面板顶部的"创建楼梯"按钮。视口出现一座四色分色的直梯，顶部的目标下拉框自动选中新建的 `stairGenerator` 节点。
   也可以直接在脚本编辑器里调命令：

   ```python
   import maya.cmds as cmds
   tf = cmds.stairGenCreate()[0]      # 返回单元素列表，如 ['stair1']
   ```

3. **调参** —— 两条等价途径，节点是唯一数据源：
   - **Channel Box**：选中楼梯 transform（或任一 shape），在 INPUTS 区的 `stair1Generator` 下拖参数，视口毫秒级实时重建。
   - **PySide6 面板**：参数按"整体 / 侧梁 / 栏杆 / 转折"分组，滑杆与数值框改动即 `setAttr`。两边双向同步（面板用 scriptJob 监听节点属性变化反向刷新控件）。
4. **烘焙定型** —— 点面板底部的"烘焙定型"按钮，或在脚本编辑器执行：

   ```python
   from stair_generator import bake
   baked = bake.bake("stair1")
   ```

   得到单 mesh `stairBaked1`：分色以**面级材质指定**保留，同时生成四个面选择集 `stairTreadFaces_stairBaked1` / `stairRiserFaces_stairBaked1` / `stairStringerFaces_stairBaked1` / `stairRailFaces_stairBaked1`。整个烘焙包在一个 undoChunk 内，**Ctrl+Z 一步回到活楼梯**。

### 场景结构

```
stair1 (transform)
 ├─ stair1TreadShape     ← stair1Generator.outTreadMesh     (MAT_stairTread)
 ├─ stair1RiserShape     ← stair1Generator.outRiserMesh     (MAT_stairRiser)
 ├─ stair1StringerShape  ← stair1Generator.outStringerMesh  (MAT_stairStringer)
 └─ stair1RailShape      ← stair1Generator.outRailMesh      (MAT_stairRail)
```

四个材质是共享资产，多座楼梯复用同一套，不重复创建。

---

## 3. 参数表

单位：cm（Maya 默认线性单位）。默认值按真实人体尺度。

| 属性 | 类型 | 默认 | 范围 | 说明 |
|---|---|---|---|---|
| stairType | enum | 0 Straight | Straight/L/U/Spiral | 梯型 |
| stepMode | enum | 0 ByCount | ByCount/ByRiser | 台阶数来源：直接给阶数，还是由层高 ÷ 目标踏步高推导 |
| stepCount | int | 12 | 2–100（L/U/螺旋最小 3） | 踏步总数（ByRiser 下被自动推导覆盖） |
| targetRiser | float | 17.5 | 5–30 | 目标踏步高（仅 ByRiser）：取最接近的整数阶数，实际踏步高再反算 |
| totalHeight | float | 240 | 10–10000 | 层高；每阶高 = totalHeight ÷ stepCount（派生，不存储） |
| smoothAngle | float | 30 | 0–180 | 软硬边阈值：相邻两面法线夹角**严格小于**此值才算软边 |
| centerRadius | float | 20 | 0–500 | 中心柱半径 = 螺旋内径（仅螺旋；为 0 时不生成中心柱） |
| sweepAngle | float | 360 | 15–1440 | 螺旋总转角，每阶转角 = sweepAngle ÷ stepCount（仅螺旋） |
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
| turnDirection | enum | 0 Left | Left/Right | 转折方向（L/U）／旋向（螺旋） |
| flightGap | float | 10 | 0–200 | U 型两跑间隙（仅 U） |

### 梯型语义

- **直梯**：一跑 stepCount 阶到顶。
- **L 型**：第一跑 landingIndex 阶 → 方形转折平台（边长 = stairWidth）→ 沿 turnDirection 转 90° 第二跑走完剩余 stepCount − landingIndex 阶。
- **U 型**：同 L，但第二跑反向 180°，平台为长方形（宽 = 2 × stairWidth + flightGap，深 = stairWidth）。
- **螺旋**：极坐标绕中心轴爬升。θ=0 指向 +Z（与直梯第一跑同向），θ 增大转向 +X；旋向由 turnDirection 决定。内径 = centerRadius，外径 = centerRadius + stairWidth。**侧梁在螺旋梯下语义变为中心柱**（24 段细分圆柱），踏板与踢面变为楔块，扶手随螺旋线爬升。
- **台阶分配**：平台不额外占步数，平台板即"第 landingIndex 阶的放大踏面"（台面高 = landingIndex × 每阶高）。第一跑绘制 landingIndex − 1 个普通踏板 + 平台板；第二跑绘制 stepCount − landingIndex 个踏板。两跑踏步数之和恒等于 stepCount。

### 错误处理三道防线

1. 属性定义时 `setMin/setMax` 钳制，Channel Box 拖不出非法值。
2. `compute` 内 `clamp_params` 防御性钳制派生值：landingIndex 夹在 `[1, stepCount−1]`；L/U 下 stepCount < 3 时按 3 计算。
3. `compute` 整体 try/except：异常时 `MGlobal.displayError` 输出具体原因，保留上一次成功的输出 mesh，不崩溃、不清空视口。

---

## 4. 运行测试

### 纯 Python 单测（不需要 Maya，任意 Python ≥3.10）

```bash
python -m pytest tests/ -v --ignore=tests/test_smoke_maya.py
```

覆盖 `params` / `layout` / `mesh_buffer` / `parts`（踏板、踢面、侧梁、栏杆）七个模块。**实测结果：25 passed。**

### mayapy 冒烟测试（需要装有 Maya 2026 的机器）

```bash
"C:\Program Files\Autodesk\Maya2026\bin\mayapy.exe" tests\test_smoke_maya.py
```

流程：加载插件 → `stairGenCreate` → 逐参数 `setAttr` 并按公式断言四路 mesh 面数 → 切换三种梯型与两种侧梁样式 → 栏杆开关（空面组）→ 烘焙并断言单 mesh 面数 / 四个面选择集 → `undo` 回到活楼梯。**实测结果：末行打印 `SMOKE OK`，退出码 0。**

---

## 5. 模块结构

以下为磁盘上的**实际布局**（仓库根目录名为 `Maya Plugins`）：

```
Maya Plugins/
├─ README.md                          # 本文件
├─ install.mel                        # 拖拽安装（whatIs 取路径 → installer.install）
├─ conftest.py                        # pytest 路径注入（把 scripts/ 加进 sys.path）
├─ .gitignore
├─ Docs/
│  ├─ specs/2026-07-28-maya-stair-generator-design.md   # 设计文档
│  └─ plans/2026-07-28-maya-stair-generator.md          # 实现计划
├─ plug-ins/
│  └─ stairGeneratorPlugin.py         # 插件入口：注册节点 + stairGenCreate 命令
├─ scripts/stair_generator/
│  ├─ __init__.py
│  ├─ params.py                       # StairParams 数据类 + PARAMS 元数据 + clamp_params
│  ├─ layout.py                       # 布局求解 Frame/Flight/Landing/Edge + solve + edge_rect
│  ├─ mesh_buffer.py                  # MeshBuffer（六面体原语 + 盒式投影 UV）
│  ├─ parts/
│  │  ├─ __init__.py
│  │  ├─ treads.py                    # 踏板 + 平台板
│  │  ├─ risers.py                    # 踢面
│  │  ├─ stringers.py                 # 封闭 / 锯齿侧梁 + 平台梁
│  │  └─ railings.py                  # 扶手 + 立柱 + 平台栏杆
│  ├─ node.py                         # StairGeneratorNode（MPxNode：属性定义 + compute）
│  ├─ materials.py                    # 四个共享分色材质的创建 / 复用与指定
│  ├─ create_cmd.py                   # stairGenCreate（MPxCommand，undo/redo 支持）
│  ├─ bake.py                         # 烘焙定型
│  ├─ shelf.py                        # shelf 按钮创建
│  ├─ installer.py                    # 安装逻辑（.mod 模块文件方案）
│  └─ ui/
│     ├─ __init__.py
│     └─ panel.py                     # PySide6 参数面板
├─ icons/
│  └─ stairGen.png                    # 32×32 RGBA shelf 图标
└─ tests/
   ├─ test_params.py
   ├─ test_layout.py
   ├─ test_mesh_buffer.py
   ├─ test_treads.py
   ├─ test_risers.py
   ├─ test_stringers.py
   ├─ test_railings.py
   └─ test_smoke_maya.py              # mayapy 冒烟测试（不走 pytest）
```

数据流分层：`params.py` → `layout.py` → `mesh_buffer.py` → `parts/` → `node.py`。前四层零 Maya 依赖，`MFnMesh` 只在 `node.py` 的出口出现一次。

---

## 6. 课程分阶映射

每个阶段结束时插件均处于可运行状态。

| 阶段 | 内容 | 对应模块 |
|---|---|---|
| M1 | 节点跑通：直梯踏板 + 创建命令 + 实时重建 | `params.py` / `mesh_buffer.py` / `parts/treads.py` / `node.py` / `create_cmd.py` / `materials.py` / `plug-ins/stairGeneratorPlugin.py` |
| M2 | 踢面 + 两种侧梁样式 | `parts/risers.py` / `parts/stringers.py` |
| M3 | L / U 布局求解 + 转折平台 | `layout.py` |
| M4 | 栏杆（扶手 + 立柱） | `parts/railings.py` |
| M5 | PySide6 参数面板 | `ui/panel.py` |
| M6 | 烘焙定型 + 安装分发 + 测试 | `bake.py` / `install.mel` / `installer.py` / `shelf.py` / `tests/` |

---

## 7. 实现说明（与设计文档的差异 / 需要知道的约定）

1. **安装用 `.mod` 模块描述文件，不拷贝文件。**
   spec 第 8 节原写"拷贝插件文件到用户 plug-ins 目录"；实现改为在 `<我的文档>/maya/modules/` 写一个 `stairGenerator.mod` 指向源目录，由 Maya 自动把 `plug-ins` / `scripts` / `icons` 挂上搜索路径。这是一处**刻意的实现级细化**：源目录即装即用、改代码不用重装，对用户的操作与效果不变。

2. **平台栏杆按 `railSide` 过滤左右侧边，远端边始终保留。**
   平台的每条外沿边带一个 `side` 标记：`+1` 左（+x 侧）、`−1` 右（−x 侧）、`0` 远端边。左右侧边按 `railSide` 决定是否生成；**远端边是坠落面，不论选左选右都保留**。

3. **锯齿侧梁是每侧一根实心棱柱，不是每阶一个方块。**
   截面为「底部直斜面 + 顶部锯齿折线」，共 `2n+2` 点，每侧 `2n+4` 面（12 阶双侧 56 面）。端盖是**凹多边形**，Maya 可正常渲染，但三角化结果不受控——这是棱柱方案的固有取舍。实测每侧为单一连通壳体（`polyEvaluate -shell` = 2），非流形顶点 0。

4. **面板数值参数是「滑杆 + 数值框」，量程直接取 `PARAMS` 的 `min`/`max`。**
   `QSlider` 只接受整数，float 参数按 ×10 取整（`SLIDER_SCALE`），与数值框的 1 位小数精度一一对应。拖动滑杆实时重建视口；按下时开 undoChunk、松开时关闭，**一次拖动 = 一步撤销**。

5. **`cmds.stairGenCreate()` 返回单元素列表**，例如 `['stair1']`，不是裸字符串 `'stair1'`。
   原因是 `MPxCommand.setResult` 走字符串数组通道。这与 `cmds.polyCube` / `cmds.duplicate` 等创建类命令的返回约定一致，脚本里取名字请写 `cmds.stairGenCreate()[0]`。PySide6 面板不使用返回值，不受影响。

---

## 8. 验证状态

### 已实测通过

| 项 | 环境 | 结果 |
|---|---|---|
| 纯 Python 单测 | 任意 Python | `python -m pytest tests/ -v --ignore=tests/test_smoke_maya.py` → **56 passed / 0 failed** |
| 自动软硬边 | Maya 2026.3 standalone | 默认 `smoothAngle=30` 时四个 shape 全部硬边（soft=0/144、0/144、0/24、0/240）；改为 180 时全部转软，阈值确实生效。修复前是 **100% 软边** |
| 螺旋梯法线 | Maya 2026.3 standalone | 踏板带符号体积（散度定理）**+287999.99 → 法线外向**；12 个踏板顶面法线均为 +Y；改 `sweepAngle` 360→180 后包围盒 X 由 282 收窄至 161 |
| 螺旋中心柱 | Maya 2026.3 standalone | 26 面 / 1 个壳；默认阈值下 **soft=24 / hard=48** —— 24 段 × 15° 的细分圆柱自动判为软边 |
| 锯齿侧梁棱柱 | Maya 2026.3 standalone | 56 面 / 104 点；`polyEvaluate -shell` = **2**（左右各一根连通实体）；非流形顶点 **0**；两端盖法线精确 `(-1,0,0)` 与 `(1,0,0)` |
| mayapy 冒烟测试 | Maya 2026.3（API 20260300） | `mayapy tests\test_smoke_maya.py` → 打印 **`SMOKE OK`**，退出码 0 |
| 插件注册 | Maya 2026.3 standalone | `.mod` 三条路径（plug-ins / scripts / icons）在含空格的路径下均正确注册；`cmds.loadPlugin("stairGeneratorPlugin.py")` 按短名加载成功，`stairGenCreate` 已注册 |
| 烘焙面级材质分组 | Maya 2026.3 standalone | 默认参数下逐面核对：`MAT_stairTreadSG → f[0:71]`（72 面）、`MAT_stairRiserSG → f[72:143]`（72 面）、`MAT_stairStringerSG → f[144:155]`（12 面）、`MAT_stairRailSG → f[156:275]`（120 面），合计 276 面；另有 4 个 `stair*Faces_stairBaked1` 面选择集 |
| 烘焙撤销 | Maya 2026.3 standalone | 烘焙 undoChunk 可一步撤销，回到活楼梯 |
| 空面组输出 | Maya 2026.3 standalone | `railSide = None` 时 `MFnMesh.create()` 接受空点 / 空面数组，不报错；`cmds.polyEvaluate(<空 mesh>, face=True)` 返回整数 `0` |
| 图标 | 文件系统 | `icons/stairGen.png` 存在，153 字节，32×32 RGBA |

### 尚未验证（需要交互式 Maya GUI 会话）

以下三项在无头（`mayapy standalone`）环境下**无法验证**，既不能声称已通过，也没有任何迹象表明它们有问题——需要在带界面的 Maya 里实际操作确认：

- **`ui/panel.py` 面板的交互手感** —— 滑杆拖动的实时重建流畅度、拖动过程中 Channel Box 的同步刷新、scriptJob 回环、关闭时的清理。（面板的模块导入、`_transform_of` 目标解析、滑杆量程接线已进冒烟测试。）
- **`shelf.py` shelf 按钮创建** —— 按钮是否正确落在当前 shelf 页、图标是否显示。（`create_button` 本身已在打桩 `cmds` 的前提下真跑通过。）
- **`install.mel` 拖入视口安装** —— 拖拽触发路径。（`source` 方式与 `installer.install()` 全流程已实测通过。）

建议的 Maya 端一次性验证顺序：拖 `install.mel` 进视口 → 点 shelf 上的 `stairGen` 按钮 → 创建楼梯 → 面板与 Channel Box 互相调参 → 烘焙 → Ctrl+Z。
