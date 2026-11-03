# SL0-P1：PETG 全打印结构单腿样机

更新：2026-11-03。用于尺寸试配、断电装配，以及完成实物检查后的悬空低速调试。
**所有自制结构件均可用 PETG 打样；PLA 先用于配合样件。尚无实物装配、承载或疲劳验收。**
钢螺杆、螺钉、螺母、垫片、精密隔套、舵机与电子件仍需采购。“全打印结构”不是全塑料机器人。
此版独立于 SL0-R1 铝台架；请勿混用其底板、立柱、脚帽、采购数量或 2 N 加载流程。

## 给打印同事的交付

下载 [SL0-P1_PETG_print_package.zip](generated/printed/SL0-P1_PETG_print_package.zip)，先看包内 `01_START_HERE.txt`。
`STL/` 是独立、按建议方向摆好并落在 Z=0 的打印模型，文件名含数量。单位选 **mm，比例 100%**。
`STEP/` 是可在 SOLIDWORKS 编辑的工程坐标零件。STL 与 STEP 的位置/朝向不同是有意的，不代表尺寸不同。
`ASSEMBLY/printed_frame.step` 只用于理解装配，包含简化金属紧固件，不要整件打印。
不提供 G-code 或假定已验证的打印机配置。打印机实际可用空间需至少容纳下表单件与支撑/brim。
打印包不含原厂舵机 CAD；完整单腿/台架参照总成可按下方命令本地重建。

![打印台架](generated/printed/printed_frame_preview.png)

## 数量、方向与支撑

默认按 220 × 220 × 250 mm 打印空间设计；最大脚座长 200 mm，加两端各 5 mm brim 为 210 mm。
每件分别摆盘，不能把下表总数量全部塞入同一盘。共 **24 个装机打印件 + 1 个试配板**，10 种 STL。

| 图号 | 中文名称 | 数量 | 单件外形/打印方向与处理 |
|---|---|---:|---|
| SL01P_root_mount | 加筋根支座 | 1 | 97 × 120 × 16 mm；舵机安装顶面朝床、筋朝上；检查沉孔与径向槽 |
| SL02P_yaw_carrier | 偏航支架 | 1 | 65.5 × 29 × 37 mm；下臂朝床；上臂和壳体桥接处需要可拆支撑 |
| SL03P_femur_yoke | 大腿连接架 | 1 | 70.5 × 37 × 26 mm；外侧板朝床；上侧板/壳体需要支撑 |
| SL04P_tibia_yoke | 小腿连接架 | 1 | 69.5 × 37 × 17 mm；外侧板朝床；上侧板与末端支撑，末端后攻 M3 |
| SL05P_tip_cap | PETG 硬脚帽 | 1 | Ø8 × 8 mm，端部倒角；孔口朝床；Ø2.5 × 4.5 盲孔后攻 M3，不是 TPU 压配帽 |
| TB01P_foot | 长条脚座 | 2 | 200 × 44 × 18 mm；底面朝床；底部工具孔支撑须能全部取出 |
| TB02P_column_segment | 分段立柱 | 4 | 30 × 30 × 116 mm；沿长侧面横放，贯穿孔与销孔需清理 |
| TB03P_rear_beam | 后横梁 | 1 | 20 × 134 × 7 mm；大面朝床 |
| TB04P_alignment_pin | 接口定位销 | 12 | Ø5 × 8 mm；竖放加可去除 brim；先试配，不能强压劈开孔壁 |
| CP01_case_fit_coupon | 舵机宽度试配板 | 1 | 130 × 34 × 12 mm；平底朝床，无支撑；1/2/3 点对应 23.3/23.5/23.7 mm 槽宽 |

STL 已按上述方向旋转；**不要再照表旋转一遍**。切片软件若自动改方向，恢复后再预览每层。
先打 CP01、1 根销和至少 1 段柱，检查舵机宽度、定位销、M5 贯穿孔和支撑去除，再做全套。
CP01 只检查局部宽度，不验证完整壳体高度、裸轴装入、螺钉和线缆。

## PETG 切片起点（待实机验证）

- 使用打印机和线材厂商的 PETG 配置与温度；确认热床表面兼容 PETG。PLA 样件不能替代 PETG 配合/强度验收。
- 若采用 0.4 mm 喷嘴，可从 0.20 mm 层高、5 圈外壁、6 层顶底开始。根座、腿部连接架、脚帽与销用 100% 填充；脚座、柱、后梁可先用 50% gyroid。它们是打样起点，不是强度保证。
- 根座大平面、脚座和销建议约 5 mm brim。细孔、沉孔、两前侧卸料槽必须在切片预览中保留，不能由软件自动修复为封孔。
- SL02/03/04 的支撑须能从前开口、Ø18 侧孔和连杆间取出。不要只选“仅接触平台”后默认所有内部悬空都被支撑；检查预览并手动添加/屏蔽支撑。PETG 支撑粘连需先做小样。
- 清理 Ø2.2 螺钉通孔、Ø5.5 杆孔及定位销孔；不能整件缩放来调孔，否则会同时改变轴距和舵机孔距。孔补偿需回写源码或记录独立修订。
- 脚帽用 M3 底攻控制盲孔深度，保留孔底；无头螺柱进入脚帽名义 4 mm，孔深 4.5 mm 留出余量。若切片后孔已缩小，先按加工工艺修底孔再攻牙。

工艺依据：[Prusa PETG 材料说明](https://help.prusa3d.com/article/petg_2059)；上面的具体壁数、填充和方向是本项目待验证建议。

## 与 R1 的结构差异

根座后梁由 4 mm 铝板改成 16 mm 厚打印承力区并加三角筋。前缘延至 X=12 mm，使前沉孔外侧余料为 2.3 mm。
中央 idler 孔改成 Ø17，厂家 Ø16 实体名义径向间隙 0.5 mm。前侧两沉孔用 1.5 mm 宽径向槽连到中央孔，去除不适合打印的薄片；槽只在下方 2 mm 沉孔深度内，保留上方 2 mm 承压底。
中央侧承压底最窄约 1.366 mm，仍需实物确认；不可据此宣称可承载某个力。

两脚座、后横梁和两组分段柱构成框架，无铝型材。每柱 116 + 116 mm，接面世界高度 Z=18、134、250 mm；根座顶面 Z=266 mm，偏航输出面 Z=292 mm。
腿部 45 / 50 / 65 mm 轴距不变。髋/膝安装腔宽改为 23.5 mm，名义每侧留 0.25 mm；安装螺钉处用匹配厚度的精密垫片填隙，不能拧螺钉把侧板强拉到壳体上。
默认包络为 16 片厚 0.25、OD3.5、ID2.2 mm 垫片；实际厚度由打印腔宽和到货舵机实测决定。
原有裸轴装入槽仍要求拆外部舵盘/idler 后的凸台直径 ≤9.5 mm；尚未实测，超限须修改结构，不掰开支架。

## 需要另外准备的紧固件

| 项目 | 装机量 | 说明 |
|---|---:|---|
| M5 × 280 钢牙杆 | 2 | 贯穿每组柱；不是打印件 |
| M5 × 25 内六角螺栓 | 2 | 固定后横梁；头部包络 Ø8.5、高5 mm |
| M5 螺母 | 6 | 对边8、厚4 mm，按实件确认 |
| M5 大垫片 | 8 | OD15、ID5.5、厚1 mm，按实件确认 |
| M2 × 6 TAP | 44 | 腿部24 + 髋膝壳体16 + 根部4；原厂塑料孔专用，不用普通机牙替换 |
| 2 mm 长精密隔套 | 24 | 原有转动接口，OD≤3.5、ID2.2；不能遗漏背面支承 |
| 0.5 mm 根部垫片 | 4 | OD≤4.2；根部螺头须高≤1.5、直径≤4.2 mm |
| 0.25 mm 壳体补偿垫片 | 16（名义） | OD3.5、ID2.2；最终厚度按实测，不硬拉侧板 |
| M3 × 10 无头螺柱 | 1 | PETG 脚帽与小腿连接；两端后攻 M3 |
| 桌面压紧夹具 | 至少2，按台面选 | 脚座端部压紧；有Ø6.5孔但不假定桌面有螺孔 |

三颗 XC330-T288-T、原厂舵盘/idler 和电气件沿用 [R1 器件说明](ACTUATORS.md)。不再购买 R1 的两根 2020 型材、铝根板、铝底板及对应 M5×12/M5×16。
需要卡尺、去毛刺/清孔工具、M3 丝锥，以及与实际紧固件匹配的扳手。

## 装配顺序

1. 先试配、去支撑、清孔，检查裂纹/分层/翘曲；确认两脚座底面平整。
2. 将框架侧放或抬离桌面，从脚座底部 Ø18 工具口装入 M5 螺母与垫片。工具外径需留余量；不能在框架平放桌面时假定能从下方拧紧。
3. 装两根牙杆，每侧依次放底部两销、下柱、两销、上柱、两销、根座。销只是定位，压紧由螺杆承担。装后横梁及两颗 M5×25。
4. 上端装垫片和螺母。牙杆顶部露出螺母约10 mm；用开口/贯通扳手或内部净深≥14 mm的合适深套筒。螺母逐步对称锁紧，不能把打印柱压裂；没有未经测量的指定紧固扭矩。
5. 检查底部螺母/杆端不突出桌面，夹紧两脚座。按 [R1 装配步骤](README.md#零件加工与装配)装三颗舵机，但采用本版壳体补偿垫片和根座；拆装范围仅外部舵盘/idler，不拆齿轮箱。
6. 装硬脚帽、整理线束、逐轴断电小范围试动。所有关节限位取软件约束、实物不干涉与线束余量的交集；硬脚帽不代表已验证抓地或接触传感。

本包仅交付机械打印设计。已有电气方案、看门狗/急停和校准仍要独立完成；机械打印完成不代表已经具备通电验收条件。

## 生成、核验与封包（Windows PowerShell）

从仓库根目录执行；每一步失败立即停止：

```powershell
uv sync --project hardware/single_leg_v0 --frozen
if ($LASTEXITCODE -ne 0) { throw 'sync failed' }
uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/fetch_vendor.py
if ($LASTEXITCODE -ne 0) { throw 'vendor verification failed' }
uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/build_printed.py
if ($LASTEXITCODE -ne 0) { throw 'CAD generation failed' }
uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/check_printed.py
if ($LASTEXITCODE -ne 0) { throw 'CAD/STL checks failed' }
uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/render_printed.py
if ($LASTEXITCODE -ne 0) { throw 'preview failed' }
uv run --project hardware/single_leg_v0 --frozen pytest hardware/single_leg_v0/tests -q
if ($LASTEXITCODE -ne 0) { throw 'tests failed' }
uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/package_printed.py
if ($LASTEXITCODE -ne 0) { throw 'package failed' }
```

`validation.json` 记录实际源文件和输出哈希、STEP回读、STL网格、打印尺寸及11姿态干涉结果。
STL审计检查闭合边、方向、退化面和拓扑；不证明无自交、支撑可去除、强度或疲劳寿命。
封包程序拒绝未通过或已过期的验证记录；不将原厂几何放入公开打印包。
