# Handoff: 楼梯生成器 (Stair Generator) — Maya 插件面板重设计

## Overview
Redesign of a Maya stair-generator plugin panel. The original UI was a single scrolling
column of ~19 parameter rows split across 5 collapsible groups, which made the panel very
tall and hard to scan. The redesign keeps **every parameter and its Chinese label**, but
reorganizes them into:

1. A **shape selector** (4 icon buttons: 直行 / L型 / U型 / 螺旋) at the top — the primary decision.
2. **Three tabs** (主体 / 结构 / 形态) instead of 5 collapsibles — the panel is ~half the height
   and nothing needs to be expanded before use.
3. A consistent **slider + numeric spinner** row for every numeric parameter, and a compact
   combo row for every enum parameter.
4. A footer action bar: 烘焙定型 (primary) + ↺ reset.

## About the Design Files
The files in this bundle are **design references created in HTML** — prototypes that show the
intended look, layout, and behavior. They are **not production code to copy directly**.

The target environment here is **Maya's Qt UI** (PySide2 for Maya 2020–2024, PySide6 for
Maya 2025+), so the task is to **recreate these HTML designs using Qt widgets + a QSS
stylesheet** in the plugin's existing structure — same widget/controller patterns the plugin
already uses. If the plugin currently builds its UI with `cmds`/MEL controls, migrating this
panel to PySide is recommended, because the visual treatment below (custom slider grooves,
glow, tab underline, icon toggles) is only reachable via QSS / `QPainter`.

Nothing in the HTML depends on the web: all layout is flex/grid that maps 1:1 to
`QVBoxLayout` / `QHBoxLayout` / `QGridLayout`.

## Fidelity
**High-fidelity (hifi).** Final colors, type sizes, spacing, radii, and interaction states are
all specified. Recreate pixel-for-pixel at the stated panel width of **400 px**; the panel
should stay fixed-width and be dockable in Maya as a workspace control.

Note: the HTML uses `system-ui / Segoe UI / Microsoft YaHei / PingFang SC`. In Maya, use the
host application font family (Qt default) at the sizes given — do not ship a custom font.

---

## Screens / Views

There is one screen (the docked panel), with 3 tab states × 4 shape states.

### Panel shell
- Width **400 px**, fixed. Height content-driven (~640 px with 主体 tab active).
- Background `#1C1E21`, 1 px border `#08090A`, corner radius **8 px** (radius applies to the
  floating/undocked window only; when docked in Maya, drop the radius and outer shadow).
- Outer shadow in the mock is presentation only: `0 30px 70px rgba(0,0,0,.65)`.

### 1. Title bar
- Height **40 px**, padding `0 12px`, vertical gradient `#2B2F34 → #22252A`.
- Row layout, gap **10 px**: mark → title → version → close.
- **Mark**: 18×18, radius 5, gradient `150deg #6EE0F5 → #1C7C94`, glow
  `0 0 12px rgba(79,211,234,.45)`, glyph "S" 10 px / weight 800 / `#05242C`.
  (Replace with the plugin's own icon; keep size, radius, and glow.)
- **Title**: `楼梯生成器`, 13 px, weight 700, `#EAEEF1`, letter-spacing .6 px.
- **Version**: `V1.2`, 9.5 px, `#5F666B`, letter-spacing 1.2 px, tabular numerals.
- **Close**: 22×22, radius 4, glyph ✕ 13 px `#8F979C`; hover background `#B8382B`, glyph `#FFF`.
  (Omit when docked — Maya owns the frame.)
- **Accent hairline** along the bottom edge: 1 px, `linear-gradient(90deg, #4FD3EA, transparent 60%)`.

### 2. Action row
- Background `#1F2225`, padding **12 px**, row, gap **8 px**.
- **创建楼梯 (primary button)**: height 30, padding `0 16px`, radius 5,
  gradient `#4FD3EA → #2794AD`, text 11.5 px / weight 800 / `#04222A`, letter-spacing .6 px,
  glow `0 0 14px rgba(79,211,234,.28)` + top inner highlight `0 1px 0 rgba(255,255,255,.25)`.
  Hover: `#67DCF1 → #31A5C0`. **Must not shrink or wrap** (`flex:none; white-space:nowrap`).
- **Node/preset combo**: fills remaining width, height 30, radius 5, background `#141618`,
  border 1 px `#34383C`, text 11.5 px `#C6CCD1` (`stair1Generator`), ▼ 9 px `#666C70` at right.
  Lists existing generator nodes in the scene; selecting one loads its attribute values.

### 3. 梯型 shape selector
- Section caption `梯型`: 9.5 px, `#6B7378`, letter-spacing 2 px, 7 px below-margin.
- 4-column grid, gap **6 px**, each cell height **46 px**, radius 5, centered column layout
  with glyph (15 px) above label (10 px), gap 5 px.
- Options and glyphs used in the mock (swap for real 16–20 px icons in production):
  | key | label | glyph |
  |---|---|---|
  | Straight | 直行 | ▟ |
  | L-Shape | L型 | ◲ |
  | U-Shape | U型 | ⊐ |
  | Spiral | 螺旋 | ◉ |
- **Unselected**: background `#232629`, border `#34383C`, text `#8F979C`.
- **Selected**: background gradient `#2C3A3F → #20272B`, border `#4FD3EA`, text `#DFF7FC`,
  inner glow `0 0 14px rgba(79,211,234,.22) inset`.
- **Hover** (either state): border `#4FD3EA`.
- Behavior: single-select, radio semantics. Sets the generator's shape mode.

### 4. Tab bar
- Background `#1F2225`, padding `0 12px`, bottom border 1 px `#2C3034`, gap 2 px.
- Each tab: height **32 px**, padding `0 14px`, row with 5 px dot + label, gap 6 px,
  label 11.5 px / weight 700 / letter-spacing .8 px.
- Tabs and their accent colors — **the accent recolors every slider fill/glow in that tab**:
  | tab | accent |
  |---|---|
  | 主体 | `#4FD3EA` (cyan) |
  | 结构 | `#8FC06A` (green) |
  | 形态 | `#A48CE0` (violet) |
- **Active**: label `#EEF4F7`, dot = accent, 2 px underline bar in accent, inset 6 px from
  each side, sitting on the bottom border (`bottom:-1px`).
- **Inactive**: label `#7B8388`, dot `#4A5054`, no bar. Hover label `#E6EDF1`.

### 5. Tab body
- Padding `14px 14px 4px`, background `#1C1E21`, column, gap **14 px** between groups.
- **Group caption**: label 9.5 px `#7D858A` letter-spacing 2 px, followed by a 1 px rule
  `linear-gradient(90deg, #33373B, transparent)` filling the remaining width; 9 px below-margin.
- **Rows**: column, gap **7 px**; each row height **22 px**, row layout, gap 10 px.
- **Row label**: width **78 px**, right-aligned, 11 px, `#949B9F`, no wrap.
- **Combo control**: width 118, height 22, radius 4, background `#272B2E`, border `#3D4246`,
  text 11 px `#D6DBDF`, ▼ 8 px `#767C80`; hover border `#4FD3EA`.
- **Slider control** (fills remaining width, gap 10 px between track and field):
  - Track: 3 px tall, radius 2, background `#101214`.
  - Fill: accent color, radius 2, glow `0 0 8px <accent>55`.
  - Handle: 10×10 circle, `#F0F4F6`, border 1 px `#0B0C0D`, glow `0 0 8px <accent>55`,
    centered on the fill end.
  - Hit area is 18 px tall so the thin track stays easy to grab.
- **Numeric field**: width **68 px**, height 22, radius 4, background `#141618`,
  border `#383D41`. Value right-aligned, 11 px, `#E8ECEF`, tabular numerals, 5 px right padding.
  Stepper column on the right: 14 px wide, split in two, divider + left edge `#383D41` / `#2C3033`,
  arrows 6 px `#8B9195`; **hover: background `#4FD3EA`, arrow `#06232B`**.
- **Disabled row**: whole row at **opacity .4**, slider and steppers inert (see below).

#### Tab 主体
Group **尺寸**
| label | id | min | max | step | decimals | default |
|---|---|---|---|---|---|---|
| 层数 | floors | 1 | 8 | 1 | 0 | 1 |
| 层高 | height | 50 | 400 | 1 | 1 | 240.0 |
| 梯宽 | width | 40 | 300 | 1 | 1 | 120.0 |
| 进深 | depth | 10 | 60 | 0.5 | 1 | 30.0 |

Group **踏步**
| label | id | type | range / options | default |
|---|---|---|---|---|
| 台阶数来源 | src | combo | ByCount, ByRiser | ByCount |
| 台阶数 | steps | slider | 2–40, step 1, 0 dp | 12 |
| 目标踏步高 | riser | slider | 10–30, step 0.5, 1 dp | 17.5 |
| 踏板厚 | tread | slider | 1–20, step 0.5, 1 dp | 5.0 |
| 软硬边阈值 | edge | slider | 0–180, step 1, 1 dp | 30.0 |

#### Tab 结构
Group **侧梁**
| label | id | type | range / options | default |
|---|---|---|---|---|
| 侧梁样式 | stringerS | combo | Closed, Open, None | Closed |
| 侧梁厚 | stringerT | slider | 1–30, step 0.5, 1 dp | 8.0 |

Group **栏杆**
| label | id | type | range / options | default |
|---|---|---|---|---|
| 栏杆位置 | railPos | combo | Both, Left, Right, None | Both |
| 扶手高 | rail | slider | 40–140, step 1, 1 dp | 90.0 |
| 扶手半径 | handR | slider | 0.5–10, step 0.5, 1 dp | 3.0 |
| 立柱间距 | postGap | slider | 10–150, step 1, 1 dp | 50.0 |
| 立柱宽 | postW | slider | 1–15, step 0.5, 1 dp | 4.0 |

#### Tab 形态
Group **转折**
| label | id | type | range / options | default |
|---|---|---|---|---|
| 平台位置 | platform | slider | 1–20, step 1, 0 dp | 6 |
| 转折方向 | turnDir | combo | Left, Right | Left |
| U型间隙 | ugap | slider | 0–60, step 0.5, 1 dp | 10.0 |

Group **螺旋**
| label | id | type | range / options | default |
|---|---|---|---|---|
| 中心半径 | cRadius | slider | 0–120, step 1, 1 dp | 20.0 |
| 总转角 | angle | slider | 0–1080, step 5, 1 dp | 360.0 |

### 6. Footer
- Padding **14 px**, background `#1F2225`, top border 1 px `#2A2E31`, row, gap 8 px.
- **烘焙定型**: fills width, height **34 px**, radius 5, gradient `#33383C → #25292C`,
  border `#43484C`, text 12 px / weight 700 / `#E6EBEE` / letter-spacing 1.2 px, preceded by a
  6 px amber dot `#D9A24A` with glow `0 0 8px #D9A24A`. Hover: border `#D9A24A`, text `#FFF`.
  Destructive-ish (bakes the procedural node to static geometry) — confirm before running.
- **Reset ↺**: 38×34, radius 5, background `#25292C`, border `#3A3F43`, glyph 13 px `#9AA1A6`;
  hover border + glyph `#4FD3EA`. Restores the defaults in the tables above.

---

## Interactions & Behavior
- **Shape buttons**: single-select; switching shape does not reset other values. 形态 tab's
  转折 group is only meaningful for L/U shapes and 螺旋 group only for Spiral — recommended
  production behavior (not in the mock): dim the irrelevant group at opacity .4 rather than
  hide it, so the panel height stays stable.
- **Tabs**: instant switch, no animation. Remember the last active tab per session.
- **Slider drag**: press anywhere on the 18 px hit area jumps the handle to that position and
  begins dragging (pointer captured on the window, so dragging outside the track keeps working).
  Values are snapped to `step` and clamped to `[min, max]`. In Qt: `QSlider` with
  int units of `step` (or a custom-painted widget), `setPageStep`, and mouse-press-to-jump enabled.
- **Steppers**: ± one `step` per click; clamp at bounds. Support keyboard ↑/↓ and mouse wheel
  on the field, and direct typing with validation on focus-out.
- **Combos**: in the HTML mock a click cycles to the next option (prototype shorthand). In
  production use a real dropdown (`QComboBox`) styled to match the closed-state spec.
- **台阶数来源 dependency**: `ByCount` → 目标踏步高 is disabled (opacity .4, read-only, derived
  as `height / steps`); `ByRiser` → 台阶数 is disabled and derived as `round(height / riser)`.
  Keep the derived value updating live so users see the consequence of their input.
- **Live update**: every value change should push to the generator node immediately
  (`cmds.setAttr` / attribute proxy), with an undo chunk per gesture — one chunk for a whole
  drag, not one per pixel.
- **Transitions**: only the hover color changes animate; keep them ≤120 ms or omit in Qt.
- No loading or error states in this design. Validation is range clamping only.

## State Management
- `shape: 'Straight' | 'L-Shape' | 'U-Shape' | 'Spiral'`
- `tab: '主体' | '结构' | '形态'`
- `preset: string` — selected generator node name
- `values: { floors, height, width, depth, steps, riser, tread, edge, stringerT, rail, handR,
  postGap, postW, platform, ugap, cRadius, angle }` — numbers
- `combos: { src, stringerS, railPos, turnDir }` — enum strings
- Derived: `steps` or `riser` (whichever 台阶数来源 does not drive), each slider's fill percent
  `(value - min) / (max - min) * 100`, and the active accent color from `tab`.
- Data flow: panel state is a **view of the selected node's attributes** — on node selection
  change, repopulate; on attribute change from elsewhere in Maya, refresh (attribute-changed
  callback) so the panel never goes stale.

## Design Tokens

**Surfaces**
| token | hex |
|---|---|
| panel body | `#1C1E21` |
| raised bar (action row, tabs, footer) | `#1F2225` |
| title bar gradient | `#2B2F34 → #22252A` |
| inset field | `#141618` |
| slider groove | `#101214` |
| combo face | `#272B2E` |
| shape cell (off) | `#232629` |
| panel outline | `#08090A` |

**Borders / dividers**: `#34383C` (field), `#383D41` (numeric field), `#3D4246` (combo),
`#2C3034` (tab bar bottom), `#2A2E31` (footer top), `#43484C` (footer button),
rules `linear-gradient(90deg, #33373B, transparent)`.

**Text**: primary `#EAEEF1` · value `#E8ECEF` · combo `#D6DBDF` · label `#949B9F` ·
caption `#7D858A` / `#6B7378` · muted `#5F666B` · inactive tab `#7B8388`.

**Accents**: cyan `#4FD3EA` (primary + 主体) · green `#8FC06A` (结构) · violet `#A48CE0` (形态) ·
amber `#D9A24A` (bake) · red `#B8382B` (close hover). Glows use the accent at `~33%` alpha
(`<accent>55`) with an 8–14 px blur.

**Spacing scale**: 2, 5, 6, 7, 8, 10, 12, 14 px.
**Radii**: 4 (fields, combos), 5 (buttons, shape cells), 8 (panel).
**Row heights**: 22 (control row), 30 (action row), 32 (tab), 34 (footer button), 40 (title bar),
46 (shape cell).
**Type scale**: 9.5 (caption/version), 10 (shape label), 11 (label/value), 11.5 (tab/button/combo),
13 (title). Weights 400 / 700 / 800. Letter-spacing: .6 px title, .8 px tab, 1.2 px footer,
2 px captions.
**Fixed widths**: row label 78, numeric field 68 (14 of it stepper), combo 118, panel 400.

## Assets
No image assets. The mock uses Unicode glyphs as stand-ins (`▟ ◲ ⊐ ◉ ✕ ▼ ▲ ↺`) — replace the
four shape glyphs and the reset glyph with real 16–20 px monochrome icons drawn in the label
colors above (`#8F979C` off, `#DFF7FC` on). The title mark should be the plugin's own icon.
No custom webfont: use the host Qt application font.

## Files
- `Stair Generator Panel v2.dc.html` — **the design to implement** (tabbed, current).
- `Stair Generator Panel.dc.html` — earlier collapsible-groups version, for reference only.
- `support.js` — **NOT INCLUDED IN THIS REPOSITORY.** It is a generated third-party runtime
  (`dc-runtime`) shipped with the original design handoff, needed only to open the two HTML files
  locally. Its licence terms are unclear, so it was removed before publishing rather than
  redistributed. The two `.dc.html` files above still document the design faithfully when read as
  source; to interact with them, drop the original `support.js` back into this folder.

Open either HTML file in a browser to interact with it (drag sliders, click steppers, switch
tabs and shapes).
