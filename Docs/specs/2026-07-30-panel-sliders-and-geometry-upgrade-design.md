# 面板滑杆 + 几何补齐 — 设计文档

- 日期：2026-07-30
- 基线：v1.0 交付终检（提交 `580b43f`）
- 目标版本：Maya 2026.3 / Python 3 / PySide6

---

## 1. 背景

v1.0 终检对照 spec 第 2 节 8 项目标，6 项完全达成、2 项部分达成；spec 第 6 节要求的「滑杆 + 数值框」也未实现。本次一次性补齐四块：

| 编号 | 内容 | 对应 spec |
|---|---|---|
| A | 面板每个数值参数加滑杆 | §6 |
| B | 锯齿侧梁改为连通棱柱 | §2 目标 4、§5.2、§5.3 |
| C | 平台栏杆区分左右 | §2 目标 5 |
| D | 同步第 11/12 节模块树与里程碑映射 | §11、§12 |

## 2. 已决策项

1. **滑杆量程**：直接用 `PARAMS` 的 `min`/`max`，不引入软量程。
2. **拖动行为**：实时重建视口；按下滑杆开 undoChunk、松开关闭，一次拖动 = 一步撤销。
3. **平台栏杆**：左右侧边按 `railSide` 过滤；**远端边始终保留**（坠落面，左右皆需）。
4. **锯齿侧梁**：新增 `append_prism` 原语，每侧输出单个实心棱柱。

## 3. A — 面板滑杆

### 3.1 数值转换（`params.py`，纯 Python）

`QSlider` 只接受整数，float 参数按 ×10 缩放——数值框本就是 1 位小数，刻度一一对应。

```
SLIDER_SCALE = 10
to_slider(spec, value)  -> int     参数值 -> 滑杆刻度
from_slider(spec, tick) -> number  滑杆刻度 -> 参数值
```

放在 `params.py` 而非 `panel.py`，使其可被 pytest 覆盖（`panel.py` 依赖 PySide6）。

### 3.2 控件组装（`ui/panel.py`）

`_make_widget` 由「返回单个控件」改为「返回一行控件」：

- `enum` → 维持 `QComboBox`，不加滑杆
- `int` / `float` → `QSlider(Horizontal)` + 原有 SpinBox，同一行，滑杆占伸缩空间
- 三方同步：滑杆 ↔ 数值框 ↔ 节点，复用现有 `_updating` 旗标防回环
- `sliderPressed` → `cmds.undoInfo(openChunk=True)`；`sliderReleased` → `closeChunk`

`_from_node` 刷新时需同时写回滑杆与数值框。

## 4. B — 锯齿侧梁棱柱

### 4.1 新原语 `MeshBuffer.append_prism(frame, x_range, profile)`

沿 x 方向挤出一个 `(s, y)` 截面多边形。`profile` 按侧视图（s 向右、y 向上）**逆时针**给点。

- 顶点：2 × len(profile)（两端盖各一份）
- 面：2 个盖（n 边形）+ len(profile) 个侧面四边形
- 绕序：侧视图 CCW 对应 −x 法线，故 −x 盖用原序、+x 盖用逆序

### 4.2 截面推导

n 阶、阶高 h、进深 d、踏板厚 t：

- 顶部锯齿：`(0, h−t)`，随后 i=1..n−1 各给 `(i·d, i·h−t)` 与 `(i·d, (i+1)h−t)`，末点 `(n·d, n·h−t)`，共 2n 点
- 底部直斜面：`y = (h/d)·s − t − h`，两端点 `(0, −t−h)` 与 `(n·d, (n−1)h−t)`

该直线恰穿过原每阶方块的底后角，故棱柱完整包含旧几何，外观由「角点相接的散块」变为「连通实体 + 笔直斜底面」。

截面点数 `2n+2`，每侧面数 `2n+4`。**12 阶双侧由 144 面变为 56 面**，相关断言同步更新。

### 4.3 已知取舍

端盖是**凹多边形** n 边形。Maya 可正常渲染，但三角化结果不受控。属棱柱方案的固有代价，记录于 README。

## 5. C — 平台栏杆左右

`layout.Edge` 增加 `side` 字段：`+1` 左（+x 侧）、`−1` 右（−x 侧）、`0` 远端边。

- L 型：远端边 `side=0`；出口对侧边位于 `x = −sgn·(w/2)`，`side = −sgn`
- U 型：远端边 `side=0`；`x_min` 边 `side=−1`，`x_max` 边 `side=+1`

`railings._landing_rail` 过滤规则：`e.side == 0 or e.side in sides`，其中 `sides` 取自现有 `_SIDES[p.rail_side]`。

`railSide=Both` 时行为与现状一致，故既有断言不变；新增 L + `RAIL_LEFT` 用例覆盖过滤。

## 6. D — 文档同步

spec 第 11 节模块树补 `params.py`、`installer.py`；第 12 节 M3 由「`layout`」改为「`layout.py` + `parts/treads.py`(`_landing_board`) + `parts/stringers.py`(`_landing_beams`)」，并注明 M3 会回头修改 M1/M2 已写文件——这正是 `Flight`/`Landing` 多态见效的一课。

## 7. 测试策略

- **纯 Python（pytest）**：`to_slider`/`from_slider` 往返；`append_prism` 顶点/面数与**每面法线背离质心**（外向性检查，无需 Maya）；锯齿截面端点坐标；`Edge.side` 取值；L + `RAIL_LEFT` 平台栏杆过滤。
- **mayapy 冒烟**：更新锯齿面数断言，其余流程不变，须仍输出 `SMOKE OK`。
- **面板**：滑杆拖动手感需交互式 GUI 验证；`to_slider`/`from_slider` 与控件装配可在 mayapy 中导入 `panel` 后间接检查。

## 8. 非目标

- 不改滑杆量程为软范围（已决策）。
- 不为端盖做受控三角化。
- 不改 Channel Box 侧行为。
