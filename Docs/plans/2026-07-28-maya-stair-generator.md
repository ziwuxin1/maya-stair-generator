# Maya 参数化楼梯生成器 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 Maya 2026.3 构建参数化楼梯生成器插件：stairGenerator MPxNode 四路 mesh 输出、直/L/U 三梯型、实时分色、烘焙定型、PySide6 面板、shelf 按钮与拖拽安装。

**Architecture:** 纯 Python 分层——`params.py`（参数元数据，节点属性与 UI 控件共用）→ `layout.py`（布局求解，纯数学）→ `mesh_buffer.py`（六面体几何原语）→ `parts/`（四类构件 builder）→ `node.py`（MPxNode 只做读参数、调管线、写输出）。所有构件统一用"六面体"原语生成，MFnMesh 只在节点出口出现一次。

**Tech Stack:** maya.api.OpenMaya (OM2)、maya.cmds、PySide6 + shiboken6、pytest（纯 Python 层）、mayapy standalone（冒烟测试）。

**Spec:** `docs/superpowers/specs/2026-07-28-maya-stair-generator-design.md`

---

## 执行环境说明（先读）

- **两类任务**：① 纯 Python 任务（Task 1–7）——pytest 可在任何 Python ≥3.10 环境即时运行，严格 TDD；② Maya 依赖任务（Task 8–13）——代码照写，验证靠 (a) 用户机器上的 mayapy：`"C:\Program Files\Autodesk\Maya2026\bin\mayapy.exe" tests\test_smoke_maya.py`，或 (b) 计划中给出的脚本编辑器片段手动验证。无 Maya 的执行环境中，Maya 任务的"运行验证"步骤标记为**待 Maya 端确认**，不得谎报通过。
- 项目根目录 = 仓库根（含 `docs/`）。所有路径相对仓库根。
- 坐标约定（全项目统一）：Y 向上，单位 cm；第一跑沿 +Z 前进；跑段局部坐标 `(x, y, s)` = (横向，+x 为行进方向**左**侧；高度；前进距离)。
- 每阶高 `h = totalHeight / stepCount`；`d = stepDepth`；`w = stairWidth`；`t = treadThickness`。

**里程碑 ↔ 任务映射**（实现按模块推进，课程仍可按 M1–M6 分阶讲）：
M1 骨架+直梯踏板 = T1,T2,T3,T4,T8,T9 ｜ M2 踢面+侧梁 = T5,T6 ｜ M3 L/U 布局 = T2 已含 ｜ M4 栏杆 = T7 ｜ M5 面板 = T11 ｜ M6 烘焙+安装+测试 = T10,T12,T13

## 文件结构总览

```
Maya Stair Plugin/
├─ install.mel                       # T12 拖拽安装（whatIs 取路径 → installer.install）
├─ conftest.py                       # T1 pytest 路径注入
├─ plug-ins/stairGeneratorPlugin.py  # T8 注册节点；T9 追加注册命令
├─ scripts/stair_generator/
│  ├─ __init__.py                    # T1 空
│  ├─ params.py                      # T1 StairParams + PARAMS 元数据 + clamp_params
│  ├─ layout.py                      # T2 Frame/Flight/Landing/Edge + solve + edge_rect
│  ├─ mesh_buffer.py                 # T3 MeshBuffer（六面体 + 盒式 UV）
│  ├─ parts/__init__.py              # T4 空
│  ├─ parts/treads.py                # T4 踏板+平台板
│  ├─ parts/risers.py                # T5 踢面
│  ├─ parts/stringers.py             # T6 封闭/锯齿侧梁+平台梁
│  ├─ parts/railings.py              # T7 扶手+立柱+平台栏杆
│  ├─ node.py                        # T8 MPxNode
│  ├─ materials.py                   # T9 四材质
│  ├─ create_cmd.py                  # T9 stairGenCreate 命令
│  ├─ bake.py                        # T10 烘焙定型
│  ├─ ui/__init__.py  ui/panel.py    # T11 PySide6 面板
│  ├─ shelf.py                       # T12 shelf 按钮
│  └─ installer.py                   # T12 安装逻辑（.mod 文件方案）
├─ icons/stairGen.png                # T12 生成
├─ tests/test_params.py              # T1
├─ tests/test_layout.py              # T2
├─ tests/test_mesh_buffer.py         # T3
├─ tests/test_treads.py …test_railings.py   # T4–T7
├─ tests/test_smoke_maya.py          # T13 mayapy 冒烟
└─ README.md                         # T13
```

对 spec 的两处实现级细化（已在任务中落实并注明）：① 安装改用 Maya 模块描述文件（`.mod`）代替"拷贝到 plug-ins 目录"——不复制文件、源目录即装即用，行为对用户不变；② 平台栏杆在 railSide ≠ None 时始终包全部外沿（不按左右过滤），属合理简化。

---

### Task 1: 项目骨架 + params.py（参数元数据与钳制）

**Files:**
- Create: `conftest.py`
- Create: `scripts/stair_generator/__init__.py`（空文件）
- Create: `scripts/stair_generator/params.py`
- Test: `tests/test_params.py`

- [ ] **Step 1: 写失败测试**

`conftest.py`（仓库根）：

```python
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "scripts"))
```

`tests/test_params.py`：

```python
from stair_generator.params import StairParams, clamp_params, L_SHAPE


def test_defaults():
    p = StairParams()
    assert p.step_count == 12
    assert p.total_height == 240.0
    assert abs(p.riser_height - 20.0) < 1e-9


def test_clamp_landing_index():
    p = StairParams(stair_type=L_SHAPE, step_count=5, landing_index=99)
    assert clamp_params(p).landing_index == 4


def test_clamp_lu_min_steps():
    p = StairParams(stair_type=L_SHAPE, step_count=2)
    assert clamp_params(p).step_count == 3


def test_clamp_returns_same_when_valid():
    p = StairParams()
    assert clamp_params(p) is p
```

- [ ] **Step 2: 运行确认失败**

Run: `pytest tests/test_params.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'stair_generator'`

- [ ] **Step 3: 实现 params.py**

`scripts/stair_generator/__init__.py` 为空。`scripts/stair_generator/params.py`：

```python
"""参数定义：StairParams 数据类（唯一默认值来源）+ PARAMS 元数据表（节点属性与 UI 共用）+ 参数钳制"""
from dataclasses import dataclass, replace

STRAIGHT, L_SHAPE, U_SHAPE = 0, 1, 2
CLOSED, SAWTOOTH = 0, 1
RAIL_NONE, RAIL_LEFT, RAIL_RIGHT, RAIL_BOTH = 0, 1, 2, 3
TURN_LEFT, TURN_RIGHT = 0, 1


@dataclass(frozen=True)
class StairParams:
    stair_type: int = STRAIGHT
    step_count: int = 12
    total_height: float = 240.0
    stair_width: float = 120.0
    step_depth: float = 30.0
    tread_thickness: float = 5.0
    stringer_style: int = CLOSED
    stringer_width: float = 8.0
    rail_side: int = RAIL_BOTH
    rail_height: float = 90.0
    post_spacing: float = 50.0
    post_width: float = 4.0
    rail_radius: float = 3.0
    landing_index: int = 6
    turn_direction: int = TURN_LEFT
    flight_gap: float = 10.0

    @property
    def riser_height(self):
        return self.total_height / self.step_count


# 节点属性与 UI 控件共用的元数据。attr=Maya 属性名，field=StairParams 字段名。
PARAMS = (
    dict(attr="stairType", field="stair_type", label="梯型", kind="enum", options=("Straight", "L", "U")),
    dict(attr="stepCount", field="step_count", label="台阶数", kind="int", min=2, max=100),
    dict(attr="totalHeight", field="total_height", label="总高", kind="float", min=10.0, max=10000.0),
    dict(attr="stairWidth", field="stair_width", label="梯宽", kind="float", min=10.0, max=2000.0),
    dict(attr="stepDepth", field="step_depth", label="进深", kind="float", min=5.0, max=200.0),
    dict(attr="treadThickness", field="tread_thickness", label="踏板厚", kind="float", min=0.5, max=20.0),
    dict(attr="stringerStyle", field="stringer_style", label="侧梁样式", kind="enum", options=("Closed", "Sawtooth")),
    dict(attr="stringerWidth", field="stringer_width", label="侧梁厚", kind="float", min=1.0, max=50.0),
    dict(attr="railSide", field="rail_side", label="栏杆位置", kind="enum", options=("None", "Left", "Right", "Both")),
    dict(attr="railHeight", field="rail_height", label="扶手高", kind="float", min=20.0, max=200.0),
    dict(attr="postSpacing", field="post_spacing", label="立柱间距", kind="float", min=10.0, max=500.0),
    dict(attr="postWidth", field="post_width", label="立柱宽", kind="float", min=1.0, max=20.0),
    dict(attr="railRadius", field="rail_radius", label="扶手半径", kind="float", min=0.5, max=15.0),
    dict(attr="landingIndex", field="landing_index", label="平台位置", kind="int", min=1, max=99),
    dict(attr="turnDirection", field="turn_direction", label="转折方向", kind="enum", options=("Left", "Right")),
    dict(attr="flightGap", field="flight_gap", label="U型间隙", kind="float", min=0.0, max=200.0),
)

_FLOAT_MIN = dict(total_height=10.0, stair_width=10.0, step_depth=5.0, tread_thickness=0.5,
                  stringer_width=1.0, rail_height=20.0, post_spacing=10.0, post_width=1.0,
                  rail_radius=0.5, flight_gap=0.0)


def clamp_params(p):
    """防线 2：对派生约束做防御性钳制，返回修正副本（合法时原样返回）"""
    kw = {}
    for f, mn in _FLOAT_MIN.items():
        if getattr(p, f) < mn:
            kw[f] = mn
    sc = max(2, p.step_count)
    if p.stair_type != STRAIGHT:
        sc = max(3, sc)
    if sc != p.step_count:
        kw["step_count"] = sc
    li = min(max(1, p.landing_index), sc - 1)
    if li != p.landing_index:
        kw["landing_index"] = li
    return replace(p, **kw) if kw else p
```

- [ ] **Step 4: 运行确认通过**

Run: `pytest tests/test_params.py -v`
Expected: 4 passed

- [ ] **Step 5: 提交**

```bash
git add conftest.py scripts/stair_generator/__init__.py scripts/stair_generator/params.py tests/test_params.py
git commit -m "feat: 参数数据类 StairParams + PARAMS 元数据 + clamp_params 钳制"
```

### Task 2: layout.py 布局求解（纯 Python）

**Files:**
- Create: `scripts/stair_generator/layout.py`
- Test: `tests/test_layout.py`

数值基准（默认参数 n=12, li=6, w=120, d=30 → h=20）：L 左转时 f2 起点 (60,120,210) 朝 +X；U 左转时 f2 起点 (130,120,150) 朝 −Z，平台 x∈[−60,190]。

- [ ] **Step 1: 写失败测试**

`tests/test_layout.py`：

```python
from stair_generator.params import StairParams, L_SHAPE, U_SHAPE, TURN_RIGHT
from stair_generator.layout import Frame, solve, edge_rect


def test_frame_side_and_to_world():
    fr = Frame((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    assert fr.side == (1.0, 0.0, 0.0)          # 面朝 +Z 时左侧是 +X
    assert fr.to_world(2.0, 3.0, 4.0) == (2.0, 3.0, 4.0)
    fr2 = Frame((10.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    assert fr2.side == (0.0, 0.0, -1.0)
    assert fr2.to_world(1.0, 0.0, 2.0) == (12.0, 0.0, -1.0)


def test_straight():
    els = solve(StairParams())
    assert len(els) == 1
    f = els[0]
    assert (f.step_count, f.start_step, f.ends_in_landing) == (12, 0, False)
    assert f.frame.direction == (0.0, 0.0, 1.0)


def test_l_left():
    f1, landing, f2 = solve(StairParams(stair_type=L_SHAPE))
    assert f1.step_count == 6 and f1.ends_in_landing
    assert landing.frame.origin == (0.0, 0.0, 150.0)
    assert (landing.x_min, landing.x_max, landing.depth, landing.top_height) == (-60.0, 60.0, 120.0, 120.0)
    assert len(landing.outer_edges) == 2
    assert f2.frame.origin == (60.0, 120.0, 210.0)
    assert f2.frame.direction == (1.0, 0.0, 0.0)
    assert (f2.step_count, f2.start_step) == (6, 6)


def test_l_right():
    f2 = solve(StairParams(stair_type=L_SHAPE, turn_direction=TURN_RIGHT))[2]
    assert f2.frame.origin == (-60.0, 120.0, 210.0)
    assert f2.frame.direction == (-1.0, 0.0, 0.0)


def test_u_left():
    f1, landing, f2 = solve(StairParams(stair_type=U_SHAPE))
    assert (landing.x_min, landing.x_max) == (-60.0, 190.0)
    assert len(landing.outer_edges) == 3
    assert f2.frame.origin == (130.0, 120.0, 150.0)
    assert f2.frame.direction == (0.0, 0.0, -1.0)


def test_edge_rect():
    from stair_generator.layout import Edge
    far = Edge((-60.0, 120.0), (60.0, 120.0), (0.0, -1.0))   # 远端边，向内收
    assert edge_rect(far, 8.0) == (-60.0, 60.0, 112.0, 120.0)
    side = Edge((-60.0, 0.0), (-60.0, 120.0), (1.0, 0.0))
    assert edge_rect(side, 8.0) == (-60.0, -52.0, 0.0, 120.0)
```

- [ ] **Step 2: 运行确认失败**

Run: `pytest tests/test_layout.py -v`
Expected: FAIL — `No module named 'stair_generator.layout'`

- [ ] **Step 3: 实现 layout.py**

```python
"""布局求解：参数 -> 跑段/平台描述。纯 Python，零 Maya 依赖，可独立单测。"""
from dataclasses import dataclass, field

from .params import STRAIGHT, L_SHAPE, TURN_LEFT


@dataclass(frozen=True)
class Frame:
    """跑段局部坐标系：s=前进距离, x=横向(+x 为行进方向左侧), y=高度"""
    origin: tuple
    direction: tuple

    @property
    def side(self):
        d = self.direction
        return (d[2], 0.0, -d[0])

    def to_world(self, x, y, s):
        o, d, sd = self.origin, self.direction, self.side
        return (o[0] + d[0] * s + sd[0] * x,
                o[1] + y,
                o[2] + d[2] * s + sd[2] * x)


@dataclass
class Flight:
    frame: Frame            # origin.y = 本跑段起始高度
    step_count: int         # 本跑段踏步数（ends_in_landing 时最后一步的踏板由平台板代替）
    start_step: int         # 全局起始阶序号
    ends_in_landing: bool = False


@dataclass(frozen=True)
class Edge:
    """平台外沿边（平台局部 (x, s) 坐标），inward 指向平台内部"""
    a: tuple
    b: tuple
    inward: tuple


@dataclass
class Landing:
    frame: Frame            # 与第一跑同向，origin.y = 0（高度用 top_height 绝对值）
    x_min: float
    x_max: float
    depth: float
    top_height: float
    outer_edges: list = field(default_factory=list)


def edge_rect(edge, thickness):
    """外沿边 -> 平台局部矩形 (x0, x1, s0, s1)，沿 inward 方向收 thickness"""
    (ax, as0), (bx, bs0) = edge.a, edge.b
    ix, is0 = edge.inward
    x_lo, x_hi = min(ax, bx), max(ax, bx)
    s_lo, s_hi = min(as0, bs0), max(as0, bs0)
    if ix > 0:
        x_hi = x_lo + thickness
    elif ix < 0:
        x_lo = x_hi - thickness
    if is0 > 0:
        s_hi = s_lo + thickness
    elif is0 < 0:
        s_lo = s_hi - thickness
    return (x_lo, x_hi, s_lo, s_hi)


def solve(p):
    """StairParams -> [Flight] 或 [Flight, Landing, Flight]"""
    h, w, d = p.riser_height, p.stair_width, p.step_depth
    if p.stair_type == STRAIGHT:
        return [Flight(Frame((0.0, 0.0, 0.0), (0.0, 0.0, 1.0)), p.step_count, 0)]

    li = p.landing_index
    sgn = 1.0 if p.turn_direction == TURN_LEFT else -1.0
    entry_z = (li - 1) * d                       # 平台入口边 z
    top = li * h                                 # 平台面高
    f1 = Flight(Frame((0.0, 0.0, 0.0), (0.0, 0.0, 1.0)), li, 0, ends_in_landing=True)
    steps2 = p.step_count - li
    lf = Frame((0.0, 0.0, entry_z), (0.0, 0.0, 1.0))

    if p.stair_type == L_SHAPE:
        landing = Landing(lf, -w / 2.0, w / 2.0, w, top)
        outer_x = -sgn * (w / 2.0)               # 出口对侧边
        landing.outer_edges = [
            Edge((-w / 2.0, w), (w / 2.0, w), (0.0, -1.0)),        # 远端边
            Edge((outer_x, 0.0), (outer_x, w), (sgn, 0.0)),
        ]
        f2 = Flight(Frame(lf.to_world(sgn * w / 2.0, top, w / 2.0), (sgn, 0.0, 0.0)), steps2, li)
        return [f1, landing, f2]

    # U 型
    x2 = sgn * (w + p.flight_gap)                # 第二跑中线（局部 x）
    x_min = min(-w / 2.0, x2 - w / 2.0)
    x_max = max(w / 2.0, x2 + w / 2.0)
    landing = Landing(lf, x_min, x_max, w, top)
    landing.outer_edges = [
        Edge((x_min, w), (x_max, w), (0.0, -1.0)),                 # 远端边
        Edge((x_min, 0.0), (x_min, w), (1.0, 0.0)),
        Edge((x_max, 0.0), (x_max, w), (-1.0, 0.0)),
    ]
    f2 = Flight(Frame(lf.to_world(x2, top, 0.0), (0.0, 0.0, -1.0)), steps2, li)
    return [f1, landing, f2]
```

- [ ] **Step 4: 运行确认通过**

Run: `pytest tests/test_layout.py tests/test_params.py -v`
Expected: 全部 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/stair_generator/layout.py tests/test_layout.py
git commit -m "feat: 布局求解 layout.solve（直/L/U 跑段与平台，纯 Python）"
```

### Task 3: mesh_buffer.py 几何原语

**Files:**
- Create: `scripts/stair_generator/mesh_buffer.py`
- Test: `tests/test_mesh_buffer.py`

八角点约定：0–3 底环 (−x,−y,−z)(+x,−y,−z)(+x,−y,+z)(−x,−y,+z)，4–7 顶环同序。面片绕序按 Maya 右手定则外向法线（已逐面用叉积核算）。

- [ ] **Step 1: 写失败测试**

`tests/test_mesh_buffer.py`：

```python
from stair_generator.layout import Frame
from stair_generator.mesh_buffer import MeshBuffer


def _frame():
    return Frame((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))


def test_append_box_counts_and_corners():
    b = MeshBuffer()
    b.append_box(_frame(), (-1.0, 1.0), (0.0, 2.0), (0.0, 3.0))
    assert len(b.points) == 8
    assert b.face_counts == [4] * 6
    assert len(b.face_connects) == 24
    assert len(b.us) == 24 and len(b.vs) == 24 and len(b.uv_ids) == 24
    assert (1.0, 0.0, 0.0) in b.points
    assert (-1.0, 2.0, 3.0) in b.points


def test_append_box_rotated_frame():
    b = MeshBuffer()
    fr = Frame((10.0, 0.0, 0.0), (1.0, 0.0, 0.0))     # 前进 +X，side=(0,0,-1)
    b.append_box(fr, (0.0, 1.0), (0.0, 1.0), (0.0, 2.0))
    assert (12.0, 0.0, -1.0) in b.points


def test_two_hexahedra_indexing():
    b = MeshBuffer()
    b.append_box(_frame(), (0.0, 1.0), (0.0, 1.0), (0.0, 1.0))
    b.append_box(_frame(), (2.0, 3.0), (0.0, 1.0), (0.0, 1.0))
    assert b.face_count == 12
    assert max(b.face_connects) == 15                  # 第二个盒体顶点索引从 8 起


def test_slanted_box():
    b = MeshBuffer()
    b.append_slanted_box(_frame(), (0.0, 1.0), (0.0, 10.0), -1.0, 4.0, 0.0, 5.0)
    assert (0.0, 5.0, 10.0) in b.points                # 后端顶
    assert (1.0, -1.0, 0.0) in b.points                # 前端底
```

- [ ] **Step 2: 运行确认失败**

Run: `pytest tests/test_mesh_buffer.py -v`
Expected: FAIL — `No module named 'stair_generator.mesh_buffer'`

- [ ] **Step 3: 实现 mesh_buffer.py**

```python
"""MeshBuffer：攒 顶点/面/UV 数据，节点出口一次性交给 MFnMesh.create。零 Maya 依赖。"""

UV_SCALE = 0.01        # 盒式投影：1cm = 0.01 UV（1 米一个 0-1 循环）

# 六面体 6 个面（外向法线，Maya 逆时针绕序；索引对应模块头部的八角点约定）
_HEX_FACES = (
    (0, 1, 2, 3),      # 底 (-y)
    (4, 7, 6, 5),      # 顶 (+y)
    (0, 4, 5, 1),      # 前 (-s)
    (3, 2, 6, 7),      # 后 (+s)
    (1, 5, 6, 2),      # 右
    (0, 3, 7, 4),      # 左
)


class MeshBuffer:
    def __init__(self):
        self.points = []          # [(x, y, z), ...] 世界坐标
        self.face_counts = []     # 每面顶点数
        self.face_connects = []   # 顶点索引平铺
        self.us = []
        self.vs = []
        self.uv_ids = []          # 每个面角的 UV 索引（与 face_connects 对齐）

    @property
    def face_count(self):
        return len(self.face_counts)

    def append_hexahedron(self, corners):
        """corners: 8 个世界坐标点，按模块头部约定排列"""
        base = len(self.points)
        self.points.extend(corners)
        for face in _HEX_FACES:
            self.face_counts.append(4)
            self.face_connects.extend(base + i for i in face)
            self._append_face_uvs([corners[i] for i in face])

    def append_box(self, frame, x_range, y_range, s_range):
        """跑段局部坐标轴对齐盒体 -> 世界六面体"""
        x0, x1 = x_range
        y0, y1 = y_range
        s0, s1 = s_range
        self.append_hexahedron([frame.to_world(x, y, s) for (x, y, s) in (
            (x0, y0, s0), (x1, y0, s0), (x1, y0, s1), (x0, y0, s1),
            (x0, y1, s0), (x1, y1, s0), (x1, y1, s1), (x0, y1, s1))])

    def append_slanted_box(self, frame, x_range, s_range,
                           y_bottom_front, y_bottom_back, y_top_front, y_top_back):
        """端头竖直、顶底沿 s 方向倾斜的盒体（封闭侧板 / 扶手用）"""
        x0, x1 = x_range
        s0, s1 = s_range
        self.append_hexahedron([frame.to_world(x, y, s) for (x, y, s) in (
            (x0, y_bottom_front, s0), (x1, y_bottom_front, s0),
            (x1, y_bottom_back, s1), (x0, y_bottom_back, s1),
            (x0, y_top_front, s0), (x1, y_top_front, s0),
            (x1, y_top_back, s1), (x0, y_top_back, s1))])

    def _append_face_uvs(self, pts):
        """盒式投影：取面法线主轴，把其余两轴坐标缩放为 UV（每面独立 4 个 UV）"""
        n = _face_normal(pts)
        ax = max(range(3), key=lambda i: abs(n[i]))
        keep = [i for i in range(3) if i != ax]
        base = len(self.us)
        for pt in pts:
            self.us.append(pt[keep[0]] * UV_SCALE)
            self.vs.append(pt[keep[1]] * UV_SCALE)
        self.uv_ids.extend(range(base, base + len(pts)))


def _face_normal(pts):
    ax = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    bx = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
    return (ax[1] * bx[2] - ax[2] * bx[1],
            ax[2] * bx[0] - ax[0] * bx[2],
            ax[0] * bx[1] - ax[1] * bx[0])
```

- [ ] **Step 4: 运行确认通过**

Run: `pytest tests/test_mesh_buffer.py -v`
Expected: 4 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/stair_generator/mesh_buffer.py tests/test_mesh_buffer.py
git commit -m "feat: MeshBuffer 六面体几何原语 + 盒式投影 UV"
```

### Task 4: parts/treads.py 踏板 + 平台板

**Files:**
- Create: `scripts/stair_generator/parts/__init__.py`（空文件）
- Create: `scripts/stair_generator/parts/treads.py`
- Test: `tests/test_treads.py`

- [ ] **Step 1: 写失败测试**

`tests/test_treads.py`：

```python
from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer
from stair_generator.params import StairParams, L_SHAPE, clamp_params
from stair_generator.parts import treads


def test_straight_treads():
    p = StairParams()
    buf = MeshBuffer()
    treads.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6
    assert (-60.0, 240.0, 360.0) in buf.points        # 末阶顶面角点


def test_l_treads_and_landing():
    p = clamp_params(StairParams(stair_type=L_SHAPE))
    buf = MeshBuffer()
    treads.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6                    # 5 + 6 踏板 + 1 平台板
    assert (60.0, 120.0, 270.0) in buf.points          # 平台板顶面角点
```

- [ ] **Step 2: 运行确认失败**

Run: `pytest tests/test_treads.py -v`
Expected: FAIL — `No module named 'stair_generator.parts'`

- [ ] **Step 3: 实现 treads.py**

`scripts/stair_generator/parts/__init__.py` 为空。`scripts/stair_generator/parts/treads.py`：

```python
"""台阶面组：踏板 + 平台板"""
from ..layout import Flight


def build(elements, p, buf):
    for el in elements:
        if isinstance(el, Flight):
            _flight_treads(el, p, buf)
        else:
            _landing_board(el, p, buf)


def _flight_treads(f, p, buf):
    h, d, t = p.riser_height, p.step_depth, p.tread_thickness
    half = p.stair_width / 2.0
    count = f.step_count - 1 if f.ends_in_landing else f.step_count
    for i in range(1, count + 1):
        buf.append_box(f.frame, (-half, half), (i * h - t, i * h), ((i - 1) * d, i * d))


def _landing_board(l, p, buf):
    t = p.tread_thickness
    buf.append_box(l.frame, (l.x_min, l.x_max),
                   (l.top_height - t, l.top_height), (0.0, l.depth))
```

- [ ] **Step 4: 运行确认通过**

Run: `pytest tests/test_treads.py -v`
Expected: 2 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/stair_generator/parts/__init__.py scripts/stair_generator/parts/treads.py tests/test_treads.py
git commit -m "feat: 踏板与平台板生成器 parts/treads"
```

### Task 5: parts/risers.py 踢面

**Files:**
- Create: `scripts/stair_generator/parts/risers.py`
- Test: `tests/test_risers.py`

- [ ] **Step 1: 写失败测试**

`tests/test_risers.py`：

```python
from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer
from stair_generator.params import StairParams, L_SHAPE, clamp_params
from stair_generator.parts import risers


def test_straight_risers():
    p = StairParams()
    buf = MeshBuffer()
    risers.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6
    assert (60.0, 15.0, 2.0) in buf.points             # 首块踢面顶后角（h-t=15, rt=0.4*5=2）


def test_l_risers():
    p = clamp_params(StairParams(stair_type=L_SHAPE))
    buf = MeshBuffer()
    risers.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6                    # 两跑各 6 块（平台无踢面，但平台步有）
```

- [ ] **Step 2: 运行确认失败**

Run: `pytest tests/test_risers.py -v`
Expected: FAIL — `cannot import name 'risers'`

- [ ] **Step 3: 实现 risers.py**

```python
"""踢面面组：相邻两阶间的竖直薄板。厚度 = RISER_RATIO × 踏板厚（不单独开参数）。"""
from ..layout import Flight

RISER_RATIO = 0.4


def build(elements, p, buf):
    for el in elements:
        if isinstance(el, Flight):
            _flight_risers(el, p, buf)


def _flight_risers(f, p, buf):
    h, d, t = p.riser_height, p.step_depth, p.tread_thickness
    half = p.stair_width / 2.0
    rt = t * RISER_RATIO
    for i in range(1, f.step_count + 1):
        # 第 i 块踢面：从上一阶顶面升到本阶踏板底面（ends_in_landing 时最后一块顶着平台板）
        buf.append_box(f.frame, (-half, half),
                       ((i - 1) * h, i * h - t),
                       ((i - 1) * d, (i - 1) * d + rt))
```

- [ ] **Step 4: 运行确认通过**

Run: `pytest tests/test_risers.py -v`
Expected: 2 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/stair_generator/parts/risers.py tests/test_risers.py
git commit -m "feat: 踢面生成器 parts/risers"
```

### Task 6: parts/stringers.py 侧梁（封闭 / 锯齿 / 平台梁）

**Files:**
- Create: `scripts/stair_generator/parts/stringers.py`
- Test: `tests/test_stringers.py`

几何定义：封闭侧板 = 斜置六面体，顶沿为过各阶前上角的坡线（前端 y=h，后端 y=(n+1)h；ends_in_landing 时后端恰为平台面高 k·h，与平台梁齐平），竖向厚度 h+t（前端底 −t 略入地，spec 已注明）。锯齿式 = 每阶一个高 h 的矩形块（顶 = 本阶踏板底 i·h−t），侧视呈阶梯锯齿。平台梁 = 沿外沿边的水平盒体，两样式共用。

- [ ] **Step 1: 写失败测试**

`tests/test_stringers.py`：

```python
from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer
from stair_generator.params import StairParams, L_SHAPE, SAWTOOTH, clamp_params
from stair_generator.parts import stringers


def test_straight_closed():
    p = StairParams()
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == 2 * 6                     # 两块侧板
    assert (60.0, 20.0, 0.0) in buf.points             # 右板前端顶
    assert (60.0, -5.0, 0.0) in buf.points             # 右板前端底（-t）
    assert (60.0, 260.0, 360.0) in buf.points          # 后端顶 (n+1)h=260


def test_straight_sawtooth():
    p = StairParams(stringer_style=SAWTOOTH)
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == 12 * 2 * 6                # 每阶每侧一块
    assert (60.0, 15.0, 30.0) in buf.points            # 首块顶后角 (h-t)


def test_l_closed_with_landing_beams():
    p = clamp_params(StairParams(stair_type=L_SHAPE))
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == (2 + 2 + 2) * 6           # 两跑各 2 板 + 平台 2 梁
```

- [ ] **Step 2: 运行确认失败**

Run: `pytest tests/test_stringers.py -v`
Expected: FAIL — `cannot import name 'stringers'`

- [ ] **Step 3: 实现 stringers.py**

```python
"""侧梁面组：Closed 封闭侧板 / Sawtooth 锯齿块，平台外沿水平梁（两样式共用）"""
from ..layout import Flight, edge_rect
from ..params import CLOSED


def build(elements, p, buf):
    for el in elements:
        if isinstance(el, Flight):
            if p.stringer_style == CLOSED:
                _closed_plates(el, p, buf)
            else:
                _sawtooth_blocks(el, p, buf)
        else:
            _landing_beams(el, p, buf)


def _tread_run(f, p):
    """跑段上的踏板数与覆盖长度（ends_in_landing 时最后一步归平台）"""
    n = f.step_count - 1 if f.ends_in_landing else f.step_count
    return n, n * p.step_depth


def _side_ranges(p):
    half = p.stair_width / 2.0
    sw = p.stringer_width
    return ((-half, -half + sw), (half - sw, half))


def _closed_plates(f, p, buf):
    h, t = p.riser_height, p.tread_thickness
    n, length = _tread_run(f, p)
    if length <= 0.0:
        return
    top_f, top_b = h, h + n * h          # 顶沿坡线：过各阶前上角
    depth = h + t                        # 板的竖向厚度
    for x0, x1 in _side_ranges(p):
        buf.append_slanted_box(f.frame, (x0, x1), (0.0, length),
                               top_f - depth, top_b - depth, top_f, top_b)


def _sawtooth_blocks(f, p, buf):
    h, d, t = p.riser_height, p.step_depth, p.tread_thickness
    n, _ = _tread_run(f, p)
    for x0, x1 in _side_ranges(p):
        for i in range(1, n + 1):
            buf.append_box(f.frame, (x0, x1),
                           ((i - 1) * h - t, i * h - t),
                           ((i - 1) * d, i * d))


def _landing_beams(l, p, buf):
    h, t, sw = p.riser_height, p.tread_thickness, p.stringer_width
    for e in l.outer_edges:
        x0, x1, s0, s1 = edge_rect(e, sw)
        buf.append_box(l.frame, (x0, x1),
                       (l.top_height - (h + t), l.top_height), (s0, s1))
```

- [ ] **Step 4: 运行确认通过**

Run: `pytest tests/test_stringers.py -v`
Expected: 3 passed

- [ ] **Step 5: 提交**

```bash
git add scripts/stair_generator/parts/stringers.py tests/test_stringers.py
git commit -m "feat: 侧梁生成器（封闭/锯齿/平台梁）parts/stringers"
```

### Task 7: parts/railings.py 栏杆（扶手 + 立柱 + 平台栏杆）

**Files:**
- Create: `scripts/stair_generator/parts/railings.py`
- Test: `tests/test_railings.py`

几何定义：跑段扶手 = 沿坡线的斜盒体（截面 2r×2r，顶沿 = 阶前上角坡线 + railHeight）；立柱 = 方盒，在跑段内按 postSpacing 均分（含两端），底在所站踏面、顶到扶手底。平台栏杆沿全部外沿（railSide ≠ None 时，简化不分左右，spec 已注明）。中线 xc = ±(w/2 − postWidth/2)。

- [ ] **Step 1: 写失败测试**

`tests/test_railings.py`：

```python
from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer
from stair_generator.params import StairParams, L_SHAPE, RAIL_NONE, RAIL_LEFT, clamp_params
from stair_generator.parts import railings


def test_straight_both_sides():
    p = StairParams()
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    # 每侧：1 扶手 + (ceil(360/50)+1)=9 立柱 = 10 个六面体
    assert buf.face_count == 10 * 2 * 6
    assert (55.0, 350.0, 360.0) in buf.points          # 左侧扶手后端顶 (xc-r=55, h+rh+L*h/d=350)


def test_rail_none():
    p = StairParams(rail_side=RAIL_NONE)
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    assert buf.face_count == 0


def test_rail_left_only():
    p = StairParams(rail_side=RAIL_LEFT)
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    assert buf.face_count == 10 * 6


def test_l_has_landing_rails():
    p = clamp_params(StairParams(stair_type=L_SHAPE))
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    # f1(n=5,L=150): 每侧 1+4=5；f2(n=6,L=180): 每侧 1+5=6；平台 2 边: 每边 1+(ceil(120/50)+1)=1+4=5
    assert buf.face_count == ((5 + 6) * 2 + 5 * 2) * 6
```

- [ ] **Step 2: 运行确认失败**

Run: `pytest tests/test_railings.py -v`
Expected: FAIL — `cannot import name 'railings'`

- [ ] **Step 3: 实现 railings.py**

```python
"""栏杆面组：跑段扶手+立柱，平台外沿栏杆"""
import math

from ..layout import Flight, edge_rect
from ..params import RAIL_BOTH, RAIL_LEFT, RAIL_NONE, RAIL_RIGHT

_SIDES = {RAIL_LEFT: (1.0,), RAIL_RIGHT: (-1.0,), RAIL_BOTH: (1.0, -1.0)}


def build(elements, p, buf):
    if p.rail_side == RAIL_NONE:
        return
    sides = _SIDES[p.rail_side]
    for el in elements:
        if isinstance(el, Flight):
            for sgn in sides:
                _flight_rail(el, sgn, p, buf)
        else:
            _landing_rail(el, p, buf)


def _flight_rail(f, sgn, p, buf):
    h, d = p.riser_height, p.step_depth
    r, rh, pw = p.rail_radius, p.rail_height, p.post_width
    xc = sgn * (p.stair_width / 2.0 - pw / 2.0)
    n = f.step_count - 1 if f.ends_in_landing else f.step_count
    length = n * d
    if length <= 0.0:
        return
    slope = h / d
    top0, top1 = h + rh, h + rh + length * slope
    # 扶手：沿坡线的斜盒体
    buf.append_slanted_box(f.frame, (xc - r, xc + r), (0.0, length),
                           top0 - 2 * r, top1 - 2 * r, top0, top1)
    # 立柱：均分（含两端），站在所处踏面，顶到扶手底
    max_step = f.step_count if f.ends_in_landing else n
    k = max(1, int(math.ceil(length / p.post_spacing)))
    for j in range(k + 1):
        s = length * j / k
        step_idx = min(max_step, int(s // d) + 1)
        base = step_idx * h
        rail_bottom = h + rh + s * slope - 2 * r
        buf.append_box(f.frame, (xc - pw / 2.0, xc + pw / 2.0),
                       (base, rail_bottom), (s - pw / 2.0, s + pw / 2.0))


def _landing_rail(l, p, buf):
    r, rh, pw = p.rail_radius, p.rail_height, p.post_width
    top = l.top_height + rh
    for e in l.outer_edges:
        x0, x1, s0, s1 = edge_rect(e, pw)      # 立柱带宽 pw；扶手同带宽（略宽于 2r，视觉可接受）
        buf.append_box(l.frame, (x0, x1), (top - 2 * r, top), (s0, s1))
        horiz = (x1 - x0) >= (s1 - s0)         # 边沿走向：沿 x 还是沿 s
        length = (x1 - x0) if horiz else (s1 - s0)
        k = max(1, int(math.ceil(length / p.post_spacing)))
        lo = x0 if horiz else s0
        hi = x1 if horiz else s1
        for j in range(k + 1):
            c = min(max(lo + length * j / k, lo + pw / 2.0), hi - pw / 2.0)
            if horiz:
                buf.append_box(l.frame, (c - pw / 2.0, c + pw / 2.0),
                               (l.top_height, top - 2 * r), (s0, s1))
            else:
                buf.append_box(l.frame, (x0, x1),
                               (l.top_height, top - 2 * r), (c - pw / 2.0, c + pw / 2.0))


```

- [ ] **Step 4: 运行确认通过**

Run: `pytest tests/ -v --ignore=tests/test_smoke_maya.py`
Expected: 全部 passed（T1–T7 所有测试）

- [ ] **Step 5: 提交**

```bash
git add scripts/stair_generator/parts/railings.py tests/test_railings.py
git commit -m "feat: 栏杆生成器（扶手/立柱/平台栏杆）parts/railings"
```

### Task 8: node.py MPxNode + 插件入口（Maya 依赖）

**Files:**
- Create: `scripts/stair_generator/node.py`
- Create: `plug-ins/stairGeneratorPlugin.py`

- [ ] **Step 1: 实现 node.py**

```python
"""stairGenerator 节点：读参数 -> 布局求解 -> 四路构件生成 -> 写四个输出 mesh"""
import maya.api.OpenMaya as om

from . import layout
from .mesh_buffer import MeshBuffer
from .params import PARAMS, StairParams, clamp_params
from .parts import railings, risers, stringers, treads


class StairGeneratorNode(om.MPxNode):
    TYPE_NAME = "stairGenerator"
    # 测试段 TypeId（课程内部使用；公开分发需向 Autodesk 申请正式 ID 段）
    TYPE_ID = om.MTypeId(0x0007F001)

    OUTPUTS = ("outTreadMesh", "outRiserMesh", "outStringerMesh", "outRailMesh")
    BUILDERS = (treads.build, risers.build, stringers.build, railings.build)

    a_inputs = {}      # attr 名 -> MObject（initialize 填充）
    a_outputs = {}     # 输出名 -> MObject

    @staticmethod
    def creator():
        return StairGeneratorNode()

    @staticmethod
    def initialize():
        cls = StairGeneratorNode
        defaults = StairParams()
        for spec in PARAMS:
            name = spec["attr"]
            dv = getattr(defaults, spec["field"])
            if spec["kind"] == "enum":
                fn = om.MFnEnumAttribute()
                attr = fn.create(name, name, dv)
                for i, opt in enumerate(spec["options"]):
                    fn.addField(opt, i)
            else:
                fn = om.MFnNumericAttribute()
                ntype = om.MFnNumericData.kInt if spec["kind"] == "int" else om.MFnNumericData.kFloat
                attr = fn.create(name, name, ntype, dv)
                fn.setMin(spec["min"])          # 防线 1：Channel Box 拖不出非法值
                fn.setMax(spec["max"])
            fn.keyable = True
            cls.a_inputs[name] = attr
            cls.addAttribute(attr)
        t_fn = om.MFnTypedAttribute()
        for out in cls.OUTPUTS:
            attr = t_fn.create(out, out, om.MFnData.kMesh)
            t_fn.writable = False
            t_fn.storable = False
            cls.a_outputs[out] = attr
            cls.addAttribute(attr)
        for in_attr in cls.a_inputs.values():
            for out_attr in cls.a_outputs.values():
                cls.attributeAffects(in_attr, out_attr)

    def compute(self, plug, data):
        if plug.attribute() not in self.a_outputs.values():
            return
        try:
            p = self._read_params(data)              # 内含防线 2：clamp_params
            elements = layout.solve(p)
            for out_name, builder in zip(self.OUTPUTS, self.BUILDERS):
                buf = MeshBuffer()
                builder(elements, p, buf)
                self._write_mesh(data, self.a_outputs[out_name], buf)
            for out_name in self.OUTPUTS:            # 四路一次算全，全部标净
                data.setClean(om.MPlug(self.thisMObject(), self.a_outputs[out_name]))
        except Exception as exc:                     # 防线 3：报错不崩溃，保留上次输出
            om.MGlobal.displayError("stairGenerator 重建失败: %s" % exc)

    def _read_params(self, data):
        kwargs = {}
        for spec in PARAMS:
            handle = data.inputValue(self.a_inputs[spec["attr"]])
            if spec["kind"] == "enum":
                v = handle.asShort()
            elif spec["kind"] == "int":
                v = handle.asInt()
            else:
                v = handle.asFloat()
            kwargs[spec["field"]] = v
        return clamp_params(StairParams(**kwargs))

    @staticmethod
    def _write_mesh(data, attr, buf):
        mesh_data = om.MFnMeshData().create()
        fn = om.MFnMesh()
        if buf.points:
            pts = om.MPointArray([om.MPoint(*pt) for pt in buf.points])
            fn.create(pts, buf.face_counts, buf.face_connects, parent=mesh_data)
            fn.setUVs(buf.us, buf.vs)
            fn.assignUVs(buf.face_counts, buf.uv_ids)
        else:
            # 空面组（如 railSide=None）：空 mesh。若此调用在实际 Maya 版本报错，
            # 退路是生成一个 0.001 边长的退化三角形并注释说明。
            fn.create(om.MPointArray(), [], [], parent=mesh_data)
        data.outputValue(attr).setMObject(mesh_data)
```

- [ ] **Step 2: 实现插件入口 plug-ins/stairGeneratorPlugin.py**

```python
"""插件入口：注册 stairGenerator 节点。要求 scripts/ 已在 sys.path（install.mel 或 .mod 负责）。"""
import maya.api.OpenMaya as om

maya_useNewAPI = True


def initializePlugin(obj):
    from stair_generator.node import StairGeneratorNode
    plugin = om.MFnPlugin(obj, "MAXs", "1.0", "Any")
    plugin.registerNode(StairGeneratorNode.TYPE_NAME, StairGeneratorNode.TYPE_ID,
                        StairGeneratorNode.creator, StairGeneratorNode.initialize)


def uninitializePlugin(obj):
    from stair_generator.node import StairGeneratorNode
    plugin = om.MFnPlugin(obj)
    plugin.deregisterNode(StairGeneratorNode.TYPE_ID)
```

- [ ] **Step 3: Maya 端验证（脚本编辑器 Python 页执行）**

```python
import maya.cmds as cmds
import sys
sys.path.insert(0, r"G:/Claude Code Projects/Maya Stair Plugin/scripts")
cmds.loadPlugin(r"G:/Claude Code Projects/Maya Stair Plugin/plug-ins/stairGeneratorPlugin.py")
node = cmds.createNode("stairGenerator")
tf = cmds.createNode("transform", name="stairTest")
for out in ("outTreadMesh", "outRiserMesh", "outStringerMesh", "outRailMesh"):
    shape = cmds.createNode("mesh", parent=tf)
    cmds.connectAttr(node + "." + out, shape + ".inMesh")
cmds.setAttr(node + ".stairType", 2)   # U 型
```

Expected: 视口出现 U 型楼梯（灰色，材质在 T9）；选中 stairTest 后在 Channel Box 拖 stepCount / totalHeight，mesh 实时重建；stringerStyle 切 1 变锯齿。无 Maya 环境时此步标记**待 Maya 端确认**。

- [ ] **Step 4: 提交**

```bash
git add scripts/stair_generator/node.py plug-ins/stairGeneratorPlugin.py
git commit -m "feat: stairGenerator MPxNode 四路 mesh 输出 + 插件入口"
```

### Task 9: materials.py + create_cmd.py 创建命令（Maya 依赖）

**Files:**
- Create: `scripts/stair_generator/materials.py`
- Create: `scripts/stair_generator/create_cmd.py`
- Modify: `plug-ins/stairGeneratorPlugin.py`（追加命令注册）

- [ ] **Step 1: 实现 materials.py**

```python
"""四个共享分色材质：存在即复用，多楼梯实例共用"""
import maya.cmds as cmds

MATERIALS = (
    ("MAT_stairTread", (0.55, 0.35, 0.18)),      # 木色
    ("MAT_stairRiser", (0.75, 0.75, 0.72)),      # 浅灰
    ("MAT_stairStringer", (0.28, 0.28, 0.30)),   # 深灰
    ("MAT_stairRail", (0.35, 0.45, 0.55)),       # 金属蓝灰
)


def ensure_materials():
    """确保四材质与 SG 存在，返回 [shadingGroup, ...]（顺序同 MATERIALS）"""
    sgs = []
    for name, color in MATERIALS:
        sg = name + "SG"
        if not cmds.objExists(name):
            cmds.shadingNode("standardSurface", asShader=True, name=name)
            cmds.setAttr(name + ".baseColor", *color, type="double3")
        if not cmds.objExists(sg):
            cmds.sets(name=sg, renderable=True, noSurfaceShader=True, empty=True)
            cmds.connectAttr(name + ".outColor", sg + ".surfaceShader", force=True)
        sgs.append(sg)
    return sgs


def assign(shape, sg):
    cmds.sets(shape, edit=True, forceElement=sg)
```

- [ ] **Step 2: 实现 create_cmd.py**

```python
"""stairGenCreate 命令：建 transform + 四 shape + 生成节点，连线并指材质。支持 undo/redo。
材质创建/指定不入命令 undo（共享资产，残留无害；shape 删除时 Maya 自动清理 SG 成员）。"""
import maya.api.OpenMaya as om
import maya.cmds as cmds

from . import materials
from .node import StairGeneratorNode

maya_useNewAPI = True

SHAPE_SUFFIXES = ("TreadShape", "RiserShape", "StringerShape", "RailShape")


def _unique_base(prefix="stair"):
    i = 1
    while cmds.objExists("%s%d" % (prefix, i)) or cmds.objExists("%s%dGenerator" % (prefix, i)):
        i += 1
    return "%s%d" % (prefix, i)


class StairGenCreateCmd(om.MPxCommand):
    NAME = "stairGenCreate"

    def __init__(self):
        super().__init__()
        self._dag = None
        self._dg = None
        self._shape_names = []
        self._base = ""

    @staticmethod
    def creator():
        return StairGenCreateCmd()

    def isUndoable(self):
        return True

    def doIt(self, args):
        self._base = _unique_base()
        self._dag = om.MDagModifier()
        tf = self._dag.createNode("transform")
        self._dag.renameNode(tf, self._base)
        shapes = []
        for suffix in SHAPE_SUFFIXES:
            sh = self._dag.createNode("mesh", tf)
            self._dag.renameNode(sh, self._base + suffix)
            shapes.append(sh)
        self._dag.doIt()

        self._dg = om.MDGModifier()
        gen = self._dg.createNode(StairGeneratorNode.TYPE_NAME)
        self._dg.renameNode(gen, self._base + "Generator")
        for sh, out in zip(shapes, StairGeneratorNode.OUTPUTS):
            in_mesh = om.MFnDagNode(sh).attribute("inMesh")
            self._dg.connect(gen, StairGeneratorNode.a_outputs[out], sh, in_mesh)
        self._dg.doIt()

        self._shape_names = [self._base + s for s in SHAPE_SUFFIXES]
        self._assign_materials()
        cmds.select(self._base, replace=True)
        self.setResult(self._base)

    def redoIt(self):
        self._dag.doIt()
        self._dg.doIt()
        self._assign_materials()
        cmds.select(self._base, replace=True)

    def undoIt(self):
        self._dg.undoIt()
        self._dag.undoIt()

    def _assign_materials(self):
        sgs = materials.ensure_materials()
        for shape, sg in zip(self._shape_names, sgs):
            materials.assign(shape, sg)
```

- [ ] **Step 3: 修改插件入口注册命令**

`plug-ins/stairGeneratorPlugin.py` 全文改为：

```python
"""插件入口：注册 stairGenerator 节点 + stairGenCreate 命令。"""
import maya.api.OpenMaya as om

maya_useNewAPI = True


def initializePlugin(obj):
    from stair_generator.create_cmd import StairGenCreateCmd
    from stair_generator.node import StairGeneratorNode
    plugin = om.MFnPlugin(obj, "MAXs", "1.0", "Any")
    plugin.registerNode(StairGeneratorNode.TYPE_NAME, StairGeneratorNode.TYPE_ID,
                        StairGeneratorNode.creator, StairGeneratorNode.initialize)
    plugin.registerCommand(StairGenCreateCmd.NAME, StairGenCreateCmd.creator)


def uninitializePlugin(obj):
    from stair_generator.create_cmd import StairGenCreateCmd
    from stair_generator.node import StairGeneratorNode
    plugin = om.MFnPlugin(obj)
    plugin.deregisterCommand(StairGenCreateCmd.NAME)
    plugin.deregisterNode(StairGeneratorNode.TYPE_ID)
```

- [ ] **Step 4: Maya 端验证**

新场景执行 `cmds.stairGenCreate()`。Expected: 返回 `stair1`，视口出现四色分色直梯；Ctrl+Z 整体消失，Ctrl+Shift+Z（redo）恢复且分色仍在；再次执行得 `stair2`，共用同一套 MAT_stair* 材质。无 Maya 环境时标记**待 Maya 端确认**。

- [ ] **Step 5: 提交**

```bash
git add scripts/stair_generator/materials.py scripts/stair_generator/create_cmd.py plug-ins/stairGeneratorPlugin.py
git commit -m "feat: 四分色材质 + stairGenCreate 创建命令（undo/redo）"
```

### Task 10: bake.py 烘焙定型（Maya 依赖）

**Files:**
- Create: `scripts/stair_generator/bake.py`

依赖的既有事实：polyUnite 输出面序 = 输入参数顺序拼接；`duplicate`（无 -ic）得到无历史副本且保留材质指定；选择集名加烘焙体后缀避免多次烘焙冲突（对 spec 的实现级细化）。

- [ ] **Step 1: 实现 bake.py**

```python
"""烘焙定型：活楼梯 -> 单 mesh + 四材质面组 + 四面选择集，一步可撤销"""
import maya.cmds as cmds

SUFFIX_ORDER = ("TreadShape", "RiserShape", "StringerShape", "RailShape")
SET_NAMES = ("stairTreadFaces", "stairRiserFaces", "stairStringerFaces", "stairRailFaces")


def is_stair(tf):
    """transform 是否为活的程序化楼梯（任一 shape 的 inMesh 来自 stairGenerator）"""
    for sh in cmds.listRelatives(tf, shapes=True, type="mesh") or []:
        if cmds.listConnections(sh + ".inMesh", type="stairGenerator"):
            return True
    return False


def find_stair_transform(sel=None):
    """从选择解析楼梯 transform（选中本体或其 shape 均可）"""
    for s in (sel or cmds.ls(selection=True) or []):
        tf = s
        if cmds.nodeType(s) == "mesh":
            parents = cmds.listRelatives(s, parent=True)
            tf = parents[0] if parents else s
        if cmds.objExists(tf) and cmds.nodeType(tf) == "transform" and is_stair(tf):
            return tf
    return None


def _ordered_shapes(tf):
    """按 踏板/踢面/侧梁/栏杆 固定顺序返回 shape（靠创建命令的命名后缀识别）"""
    shapes = cmds.listRelatives(tf, shapes=True, type="mesh") or []
    ordered = []
    for suf in SUFFIX_ORDER:
        match = [s for s in shapes if suf in s]
        if not match:
            raise RuntimeError("找不到 %s 后缀的 shape，%s 不是本插件创建的楼梯" % (suf, tf))
        ordered.append(match[0])
    return ordered


def bake(tf):
    """烘焙 tf，返回成品 mesh transform 名。整体在一个 undoChunk 内。"""
    cmds.undoInfo(openChunk=True, chunkName="stairBake")
    try:
        shapes = _ordered_shapes(tf)
        counts = [cmds.polyEvaluate(s, face=True) for s in shapes]
        dup = cmds.duplicate(tf, name=tf + "_bakeTmp")[0]
        dup_shapes = _ordered_shapes(dup)
        alive = [(s, c, n) for s, c, n in zip(dup_shapes, counts, SET_NAMES) if c > 0]
        baked = cmds.polyUnite([s for s, _, _ in alive],
                               constructionHistory=False, name="stairBaked1")[0]
        offset = 0
        for _, count, set_name in alive:
            cmds.sets("%s.f[%d:%d]" % (baked, offset, offset + count - 1),
                      name="%s_%s" % (set_name, baked))
            offset += count
        cmds.delete(tf)
        if cmds.objExists(dup):        # polyUnite(ch=False) 留下的空 transform
            cmds.delete(dup)
        cmds.select(baked, replace=True)
        return baked
    finally:
        cmds.undoInfo(closeChunk=True)
```

- [ ] **Step 2: Maya 端验证**

```python
from stair_generator import bake
tf = cmds.stairGenCreate()
baked = bake.bake(tf)
print(baked, cmds.polyEvaluate(baked, face=True))
print([s for s in cmds.ls(sets=True) if "Faces" in s])
```

Expected: 原楼梯消失，出现 `stairBaked1` 单 mesh、分色保持（面级材质）；打印出 4 个 `stair*Faces_stairBaked1` 选择集；面数 = 72+72+12+120 = 276（默认参数封闭侧板）；Ctrl+Z 一步回到活楼梯。无 Maya 环境时标记**待 Maya 端确认**。

- [ ] **Step 3: 提交**

```bash
git add scripts/stair_generator/bake.py
git commit -m "feat: 烘焙定型 bake（单 mesh + 材质面组 + 选择集，单步撤销）"
```

### Task 11: ui/panel.py PySide6 参数面板（Maya 依赖）

**Files:**
- Create: `scripts/stair_generator/ui/__init__.py`（空文件）
- Create: `scripts/stair_generator/ui/panel.py`

原则：节点是唯一数据源。控件改动 → `setAttr`；Channel Box 改动 → scriptJob（每参数一个）→ 刷新控件。`_updating` 旗标防止回环。

- [ ] **Step 1: 实现 panel.py**

```python
"""PySide6 参数面板：Channel Box 的另一张脸"""
from PySide6 import QtWidgets
from shiboken6 import wrapInstance
import maya.OpenMayaUI as omui
import maya.cmds as cmds

from .. import bake
from ..params import PARAMS

_panel = None

GROUPS_UI = (
    ("整体", ("stairType", "stepCount", "totalHeight", "stairWidth", "stepDepth", "treadThickness")),
    ("侧梁", ("stringerStyle", "stringerWidth")),
    ("栏杆", ("railSide", "railHeight", "postSpacing", "postWidth", "railRadius")),
    ("转折", ("landingIndex", "turnDirection", "flightGap")),
)


def maya_main_window():
    return wrapInstance(int(omui.MQtUtil.mainWindow()), QtWidgets.QWidget)


def show():
    global _panel
    if _panel is None:
        _panel = StairPanel(parent=maya_main_window())
    _panel.show()
    _panel.raise_()
    _panel.refresh_targets()


class StairPanel(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("楼梯生成器")
        self._jobs = []
        self._widgets = {}
        self._updating = False
        self._build_ui()

    # ---------- UI 搭建 ----------
    def _build_ui(self):
        lay = QtWidgets.QVBoxLayout(self)
        top = QtWidgets.QHBoxLayout()
        lay.addLayout(top)
        self.btn_create = QtWidgets.QPushButton("创建楼梯")
        self.combo_target = QtWidgets.QComboBox()
        top.addWidget(self.btn_create)
        top.addWidget(self.combo_target, 1)
        specs = {s["attr"]: s for s in PARAMS}
        for title, attrs in GROUPS_UI:
            box = QtWidgets.QGroupBox(title)
            form = QtWidgets.QFormLayout(box)
            for attr in attrs:
                w = self._make_widget(specs[attr])
                self._widgets[attr] = w
                form.addRow(specs[attr]["label"], w)
            lay.addWidget(box)
        self.btn_bake = QtWidgets.QPushButton("烘焙定型")
        lay.addWidget(self.btn_bake)
        self.btn_create.clicked.connect(self._on_create)
        self.btn_bake.clicked.connect(self._on_bake)
        self.combo_target.currentTextChanged.connect(self._on_target_changed)

    def _make_widget(self, spec):
        attr = spec["attr"]
        if spec["kind"] == "enum":
            w = QtWidgets.QComboBox()
            w.addItems(list(spec["options"]))
            w.currentIndexChanged.connect(lambda v, a=attr: self._to_node(a, v))
        elif spec["kind"] == "int":
            w = QtWidgets.QSpinBox()
            w.setRange(spec["min"], spec["max"])
            w.valueChanged.connect(lambda v, a=attr: self._to_node(a, v))
        else:
            w = QtWidgets.QDoubleSpinBox()
            w.setRange(spec["min"], spec["max"])
            w.setDecimals(1)
            w.valueChanged.connect(lambda v, a=attr: self._to_node(a, v))
        return w

    # ---------- 数据流 ----------
    def target(self):
        return self.combo_target.currentText() or None

    def _to_node(self, attr, value):
        node = self.target()
        if self._updating or not node or not cmds.objExists(node):
            return
        cmds.setAttr(node + "." + attr, value)

    def _from_node(self):
        node = self.target()
        if not node or not cmds.objExists(node):
            return
        self._updating = True
        try:
            for attr, w in self._widgets.items():
                v = cmds.getAttr(node + "." + attr)
                if isinstance(w, QtWidgets.QComboBox):
                    w.setCurrentIndex(int(v))
                else:
                    w.setValue(v)
        finally:
            self._updating = False

    # ---------- 目标管理 ----------
    def refresh_targets(self):
        nodes = cmds.ls(type="stairGenerator") or []
        cur = self.target()
        self._updating = True
        self.combo_target.clear()
        self.combo_target.addItems(nodes)
        self._updating = False
        if cur in nodes:
            self.combo_target.setCurrentText(cur)
        self._on_target_changed()

    def _on_target_changed(self, *_):
        self._kill_jobs()
        node = self.target()
        ok = bool(node and cmds.objExists(node))
        for w in self._widgets.values():
            w.setEnabled(ok)
        self.btn_bake.setEnabled(ok)
        if ok:
            self._from_node()
            for attr in self._widgets:
                self._jobs.append(cmds.scriptJob(
                    attributeChange=[node + "." + attr, self._from_node]))

    def _kill_jobs(self):
        for j in self._jobs:
            if cmds.scriptJob(exists=j):
                cmds.scriptJob(kill=j, force=True)
        self._jobs = []

    # ---------- 按钮 ----------
    def _on_create(self):
        cmds.stairGenCreate()
        self.refresh_targets()
        gens = cmds.ls(type="stairGenerator") or []
        if gens:
            self.combo_target.setCurrentText(gens[-1])

    def _on_bake(self):
        node = self.target()
        if not node:
            return
        tf = _transform_of(node)
        if tf:
            bake.bake(tf)
        self.refresh_targets()

    def closeEvent(self, event):
        self._kill_jobs()
        super().closeEvent(event)


def _transform_of(gen_node):
    """生成节点 -> 所属楼梯 transform"""
    shapes = cmds.listConnections(gen_node + ".outTreadMesh", type="mesh") or []
    if not shapes:
        return None
    parents = cmds.listRelatives(shapes[0], parent=True)
    return parents[0] if parents else None
```

`scripts/stair_generator/ui/__init__.py` 为空。

- [ ] **Step 2: Maya 端验证**

```python
import stair_generator.ui.panel as sp
sp.show()
```

Expected: 面板弹出；点"创建楼梯"出现分色楼梯且目标下拉自动选中；面板拖 stepCount 视口实时变、Channel Box 数值同步；反向在 Channel Box 改 totalHeight 面板数值跟着变；点"烘焙定型"得 stairBaked1，参数区变灰。无 Maya 环境时标记**待 Maya 端确认**。

- [ ] **Step 3: 提交**

```bash
git add scripts/stair_generator/ui/__init__.py scripts/stair_generator/ui/panel.py
git commit -m "feat: PySide6 参数面板（与 Channel Box 双向同步）"
```

### Task 12: shelf.py + installer.py + install.mel + 图标（Maya 依赖）

**Files:**
- Create: `scripts/stair_generator/shelf.py`
- Create: `scripts/stair_generator/installer.py`
- Create: `install.mel`
- Create: `icons/stairGen.png`（用 PIL 生成）

安装方案（对 spec 的实现级细化）：写 Maya 模块描述文件 `stairGenerator.mod` 指向源目录（重启后 plug-ins/scripts/icons 自动入路径，不拷贝文件），当前会话则手动入路径 + loadPlugin + 建 shelf 按钮。

- [ ] **Step 1: 生成图标**

在任意 Python 环境运行（需 `pip install pillow`）：

```python
from PIL import Image, ImageDraw
img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
for i in range(4):                       # 四级台阶剪影
    d.rectangle([2 + i * 7, 24 - i * 7, 30, 30], fill=(222, 165, 80, 255))
img.save("icons/stairGen.png")
```

- [ ] **Step 2: 实现 shelf.py**

```python
"""shelf 按钮：放在当前选中的 shelf 页上，重复安装先清旧按钮"""
import maya.cmds as cmds
import maya.mel as mel

BUTTON_LABEL = "stairGen"
COMMAND = "import stair_generator.ui.panel as _sp\n_sp.show()"


def create_button(icon_dir=""):
    shelf = mel.eval("tabLayout -q -selectTab $gShelfTopLevel")
    for b in cmds.shelfLayout(shelf, query=True, childArray=True) or []:
        if cmds.shelfButton(b, query=True, exists=True) and \
                cmds.shelfButton(b, query=True, label=True) == BUTTON_LABEL:
            cmds.deleteUI(b)
    icon = (icon_dir.rstrip("/") + "/stairGen.png") if icon_dir else "commandButton.png"
    cmds.shelfButton(parent=shelf, label=BUTTON_LABEL, annotation="打开楼梯生成器面板",
                     image=icon, image1=icon, sourceType="python", command=COMMAND)
```

- [ ] **Step 3: 实现 installer.py**

```python
"""安装逻辑：.mod 模块文件（重启持久化）+ 当前会话立即可用 + shelf 按钮"""
import os

import maya.cmds as cmds

from . import shelf


def install(source_dir):
    source_dir = source_dir.replace("\\", "/").rstrip("/")
    # 1) 模块描述文件：重启后 plug-ins/scripts/icons 自动入路径
    mod_dir = os.path.join(cmds.internalVar(userAppDir=True), "modules")
    if not os.path.isdir(mod_dir):
        os.makedirs(mod_dir)
    with open(os.path.join(mod_dir, "stairGenerator.mod"), "w", encoding="utf-8") as f:
        f.write("+ stairGenerator 1.0 %s\n" % source_dir)
    # 2) 当前会话：加载插件（scripts 路径由 install.mel 注入）
    plugin = source_dir + "/plug-ins/stairGeneratorPlugin.py"
    loaded = cmds.pluginInfo("stairGeneratorPlugin", query=True, loaded=True) \
        if cmds.pluginInfo("stairGeneratorPlugin", query=True, exists=True) else False
    if not loaded:
        cmds.loadPlugin(plugin)
    # 3) shelf 按钮
    shelf.create_button(source_dir + "/icons")
    cmds.confirmDialog(title="楼梯生成器", button=["好"],
                       message="安装完成！点击 shelf 上的 stairGen 按钮开始。")
```

- [ ] **Step 4: 实现 install.mel**

```mel
// 楼梯生成器：把本文件拖进 Maya 视口即完成安装
global proc stairGenInstall() {
    // whatIs 返回 "Mel procedure found in: <本文件路径>"，前缀恰好 24 字符
    string $whatIs = `whatIs stairGenInstall`;
    string $path = `substring $whatIs 25 (size($whatIs))`;
    string $dir = dirname($path);
    string $py = "import sys\n" +
                 "_p = r'" + $dir + "/scripts'\n" +
                 "sys.path.insert(0, _p) if _p not in sys.path else None\n" +
                 "from stair_generator import installer\n" +
                 "installer.install(r'" + $dir + "')";
    python($py);
}
stairGenInstall();
```

- [ ] **Step 5: Maya 端验证**

把 `install.mel` 从资源管理器拖进 Maya 视口。Expected: 弹出"安装完成"对话框；当前 shelf 出现台阶图标按钮；点按钮面板打开；`我的文档/maya/modules/stairGenerator.mod` 存在；重启 Maya 后 `cmds.loadPlugin("stairGeneratorPlugin.py")` 可直接按短名加载。无 Maya 环境时标记**待 Maya 端确认**。

- [ ] **Step 6: 提交**

```bash
git add scripts/stair_generator/shelf.py scripts/stair_generator/installer.py install.mel icons/stairGen.png
git commit -m "feat: shelf 按钮 + .mod 拖拽安装"
```

### Task 13: mayapy 冒烟测试 + README

**Files:**
- Create: `tests/test_smoke_maya.py`
- Create: `README.md`

- [ ] **Step 1: 实现 test_smoke_maya.py**

```python
"""mayapy 冒烟测试（不走 pytest）：
"C:\\Program Files\\Autodesk\\Maya2026\\bin\\mayapy.exe" tests\\test_smoke_maya.py
覆盖：加载 -> 创建 -> 改参面数断言 -> 三梯型/两侧梁/栏杆开关 -> 烘焙面组断言 -> undo。"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds

cmds.loadPlugin(os.path.join(ROOT, "plug-ins", "stairGeneratorPlugin.py"))
tf = cmds.stairGenCreate()
gen = tf + "Generator"
assert tf == "stair1", tf


def faces(suffix):
    return cmds.polyEvaluate(tf + suffix, face=True)


# 直梯默认（n=12, 封闭侧板, 双侧栏杆）
assert faces("TreadShape") == 72, faces("TreadShape")
assert faces("RiserShape") == 72
assert faces("StringerShape") == 12
posts = math.ceil(12 * 30.0 / 50.0) + 1                    # 9 根/侧
assert faces("RailShape") == (1 + posts) * 6 * 2            # 120

# 改台阶数实时重建
cmds.setAttr(gen + ".stepCount", 20)
assert faces("TreadShape") == 120
cmds.setAttr(gen + ".stepCount", 12)

# 锯齿侧梁
cmds.setAttr(gen + ".stringerStyle", 1)
assert faces("StringerShape") == 12 * 2 * 6                 # 144
cmds.setAttr(gen + ".stringerStyle", 0)

# L 型 / U 型
cmds.setAttr(gen + ".stairType", 1)
assert faces("TreadShape") == 12 * 6                        # 5+6 踏板 + 平台板
cmds.setAttr(gen + ".stairType", 2)
assert faces("TreadShape") == 12 * 6

# 栏杆开关（空面组输出）
cmds.setAttr(gen + ".railSide", 0)
assert faces("RailShape") == 0
cmds.setAttr(gen + ".railSide", 3)

# 烘焙：单 mesh + 面组 + 选择集
cmds.setAttr(gen + ".stairType", 0)
from stair_generator import bake
baked = bake.bake(tf)
assert cmds.polyEvaluate(baked, face=True) == 72 + 72 + 12 + 120
face_sets = [s for s in cmds.ls(sets=True) if "Faces_" in s]
assert len(face_sets) == 4, face_sets
assert not cmds.objExists(tf)

# undo 烘焙可回到活楼梯
cmds.undo()
assert cmds.objExists(tf) and cmds.objExists(gen)

print("SMOKE OK")
```

- [ ] **Step 2: 在装有 Maya 的机器运行**

Run: `"C:\Program Files\Autodesk\Maya2026\bin\mayapy.exe" tests\test_smoke_maya.py`
Expected: 末行输出 `SMOKE OK`，退出码 0。无 Maya 环境时标记**待 Maya 端确认**。

- [ ] **Step 3: 写 README.md**

内容必须包含（用实际值写全，不留 TBD）：安装（拖 install.mel）、快速上手（shelf 按钮 → 创建 → Channel Box/面板调参 → 烘焙）、参数表（照抄 spec 第 4 节表格）、运行测试两条命令（pytest / mayapy）、模块结构图（照抄本计划文件结构总览）、课程分阶映射（M1–M6 ↔ 模块）。

- [ ] **Step 4: 提交**

```bash
git add tests/test_smoke_maya.py README.md
git commit -m "test: mayapy 冒烟测试 + README"
```

### Task 14: 终检与交付

- [ ] **Step 1: 全量纯 Python 测试**

Run: `pytest tests/ -v --ignore=tests/test_smoke_maya.py`
Expected: 全部 passed（约 20 个用例）

- [ ] **Step 2: 对照 spec 逐节核查**

核对清单（spec 第 2 节目标 1–8）：实时重建=T8；实时分色=T9；三梯型=T2；两侧梁=T6；栏杆=T7；烘焙=T10；面板/shelf/安装=T11/T12；模块化+纯 Python 可测=T1–T7。两处实现级细化（.mod 安装、平台栏杆包全外沿）已在 README 与代码注释中注明。

- [ ] **Step 3: 提交并汇报**

```bash
git add -A
git commit -m "chore: 楼梯生成器 v1.0 交付终检"
```

向用户汇报：哪些已在无 Maya 环境验证（T1–T7 pytest），哪些**待 Maya 端确认**（T8–T13 的验证步骤清单），并给出 Maya 端一键验证顺序：拖 install.mel → 点 shelf 按钮 → 创建 → 调参 → 烘焙 → 跑 mayapy 冒烟。

---

## 计划自查记录

1. **Spec 覆盖**：目标 1–8 全部有对应任务（见 T14 Step 2 清单）；错误处理三道防线 = T8 节点内注释标注（防线 1 setMin/setMax，防线 2 clamp_params，防线 3 try/except）；UI 目标失效置灰 = T11 `_on_target_changed`。
2. **占位符扫描**：无 TBD/TODO；README 内容以"必须包含清单+照抄来源"方式给全。
3. **类型一致性**：`StairGeneratorNode.OUTPUTS`（T8）与 create_cmd 连线（T9）、panel `_transform_of` 用 `outTreadMesh`（T11）一致；`SHAPE_SUFFIXES`（T9）与 bake `SUFFIX_ORDER`（T10）、smoke 测试 `tf+"TreadShape"`（T13）一致；`edge_rect`（T2）被 T6/T7 引用签名一致；`clamp_params` 幂等语义（T1 测试 `is p`）与 T8 调用一致。






