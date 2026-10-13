# 单腿 v0：执行器选择与安装接口

核查日期：**2026-10-12**。这是桌面单腿样机的选型依据，尚未采购、通电或验证真实承载；不能作为六足整机已通过的证明。

## 选型结论

首轮采用 **3 × ROBOTIS DYNAMIXEL XC330-T288-T**，分别承担髋偏航、髋俯仰、膝俯仰。统一型号有利于测量同一控制指令在不同负载下的响应，并减少线缆、标定和备件差异。三颗执行器合计 **69 g**，尚未计入舵盘、支架和腿段。采购先覆盖这一条腿，暂不扩为 18 颗。

当前 SL0-R1 设计输入为髋偏航至髋俯仰轴距 **45 mm**、股段 **50 mm**、胫段 **65 mm**；初始测试候选区相对髋俯仰轴为 `x = 35–55 mm, z = −70…−85 mm`，中立角为髋 `−15°`、膝相对髋 `−85°`。候选区必须与 [design.json](design.json) 的关节限位取交集；不是整个矩形都可达。有效范围还受实际支架碰撞、线缆和标定影响。

初期外加足端力最高 **2 N**。在仅有竖直足力的静态近似下，髋俯仰外力矩为 `|τ| = F × |x| = 0.070–0.110 N·m`。设计另预留 **75 g、质心力臂 35 mm** 的下游自重假设，增加约 `0.075 × 9.81 × 0.035 = 0.0258 N·m`，最坏静态合计约 **0.136 N·m**。这仍未计入加速、冲击或侧向力；75 g/35 mm 必须由实际零件称量、质心和姿态复核。应计算 `τ = J(q)ᵀF + τ_gravity(q)`，再通过温升、误差和电流测试决定可用负载。全伸姿态仅用于纸面最坏力矩比较，不在当前允许关节范围内，不下发实机动作。

## 三个候选的官方参数

下表电流和速度与所列电压对应。厂商称为 estimated rated torque 的数值，明确采用 **堵转扭矩 × 20%** 的估算；它不是给定环境、散热、转速和寿命条件下的实测持续扭矩保证。

| 项目 | XC330-T288-T：主选 | XC330-T181-T：速度备选 | XM430-W350-T：更强台架备选 |
|---|---|---|---|
| ROBOTIS SKU | `902-0171-000` | `902-0170-000` | `902-0124-000` |
| 外形 W × H × D | 20 × 34 × 26 mm | 20 × 34 × 26 mm | 28.5 × 46.5 × 34 mm |
| 质量 | 23 g | 23 g | 82 g |
| 工作电压 / 推荐值 | 6.5–12 V / 11.1 V | 6.5–12 V / 11.1 V | 10–14.8 V / 12 V |
| 比较电压 | 11.1 V | 11.1 V | 12 V |
| 堵转扭矩 | 0.92 N·m | 0.76 N·m | 4.1 N·m |
| 堵转电流 | 0.80 A | 0.80 A | 2.3 A |
| 官方持续扭矩估算 | **0.184 N·m** | **0.152 N·m** | **0.82 N·m** |
| 空载转速 | 65 rpm | 104 rpm | 46 rpm |
| 位置分辨率 | 4096 count/rev | 4096 count/rev | 4096 count/rev |
| 本方案使用的接口 | TTL 3 pin，Protocol 2.0 | TTL 3 pin，Protocol 2.0 | **T 型** TTL 3 pin，Protocol 2.0 |
| 官方美国页面标价 | USD 103.39 | USD 103.39 | USD 310.39 |
| 本轮是否采购 | 3 颗 | 0 | 0 |

参数来源：[XC330-T288 官方手册](https://emanual.robotis.com/docs/en/dxl/x/xc330-t288/)、[T288 商品页](https://robotis.us/products/dynamixel-xc330-t288-t)；[XC330-T181 官方手册](https://emanual.robotis.com/docs/en/dxl/x/xc330-t181/)、[T181 商品页](https://robotis.us/products/dynamixel-xc330-t181-t)；[XM430-W350 官方手册](https://emanual.robotis.com/docs/en/dxl/x/xm430-w350/)、[XM430-T 商品页](https://robotis.us/products/dynamixel-xm430-w350-t)。

XC330-T288 在 12 V 下的官方堵转值为 1.0 N·m；本次使用 11.1 V，因此不拿 12 V 堵转值增加纸面裕量。T181 在相同外形内提高速度，但减少静态扭矩余量，首轮负载辨识不优先选它。XM430 的扭矩余量更大，但三颗总重为 **246 g**，必须重做安装、供电和自重计算；它不能直接替换当前 X330 CAD。XM430-T 商品页的包装表有一处型号写成 `-R`，收货应按 SKU 和 **TTL 三针接口**核对，不能据此购买 RS-485 版本。

无预算限制时，优先投入测力、温度、时间同步和刚性台架；这些能确认大脑模型的命令是否真实改变了腿的运动。更大的堵转数值本身不能解决反馈迟滞、机构间隙或错误的神经映射。

## 可购状态与价格边界

2026-10-12 读取上述三款商品的 ROBOTIS 官方公开商品 JSON（商品 URL 后加 `.js`），商品与对应 SKU 的 `available` 均为 `true`。静态页面同时渲染了 “Sold out” 与 “Add to cart”，因此本文件只记为 **官方商店当前接受订购**，不宣称仓库现货。两款 XC330 的说明还提示需要交期；确切发货日、税费和送货地区须以提交订单前的实际结算为准。本任务未下单、未联系厂商。

## X330 安装件：不要混淆铰架、侧架和舵盘

| 零件 | 官方料号 / 包装 | 实际作用 | 本轮采购数量 |
|---|---|---|---:|
| [FPX330-H101 4pcs Set](https://robotis.us/products/fpx330-h101-4pcs-set) | `903-0302-000`；4 铰架 + 4 idler + 4 idler cap | R1 取其中 3 组 idler/cap；框架本体作备件；**不是舵盘套装** | 1 套 |
| [FPX330-S101 4pcs Set](https://robotis.us/products/fpx330-s101-4pcs-set) | `903-0301-000`；4 侧架 | 备选壳体安装接口；R1 使用自制支架，不装 S101 | **可选 1 套** |
| [HNX330-N101 Set](https://robotis.us/products/hnx330-n101-set) | `903-0314-000`；**1 个金属舵盘** + 6 个 PHS M2×4 | 后续金属接口升级；R1 暂不装，待实测安装外伸再改 CAD | **升级备件 3 套** |

三种安装件均属于 XL330/XC330 系列；不得误买 FR12/HN12 的 X430 安装件。H101 包装中的 idler 不能在没有官方额定值的情况下当作已知径向承载能力的滚珠轴承。**R1 采用原厂标准塑料输出舵盘和背面 idler，以保持与完整官方 STEP 可核验的安装平面一致。** N101 独立图纸的总长并不能确定装到轴上的外伸；不能在未测量时假定金属与塑料舵盘同平面。实际用量和剩余备件以最终 CAD 装配表为准。

H101 套装还包括 BHS M2.6×6 TAP ×8、M2 螺母 ×20、PHS M2×4 ×20、PHS M2×4 TAP ×36。S101 套装包括 M2 螺母 ×20、PHS M2×4 ×20、PHS M2×4 TAP ×20、PHS M2×8 TAP ×20。**TAP 自攻螺钉与 M2 机牙螺钉不是同一紧固件。** R1 两侧塑料输出/支承接口按 2 mm 连杆板 + 2 mm 隔套 + M2×6 TAP 设计，名义进入塑料 2 mm；须实配确认不超过官方最大 3 mm 深度。金属 N101 升级后其周边孔改用 M2 机牙，原有自攻螺钉不可继续沿用。XC330 的金属舵盘中心固定图指定 BHS M2.5×6 NYLOC，不能拿 XL330 的 M2.6×6 TAP 代替。中心螺钉是否随执行器预装、可否复用，应按到货件和官方装配说明核对。

## 官方 CAD 与孔位依据

| 部件 | 官方 STEP | 官方尺寸 PDF |
|---|---|---|
| XL/XC330 执行器 | [下载 1987](https://www.robotis.com/service/download.php?no=1987) | [下载 1986](https://www.robotis.com/service/download.php?no=1986) |
| HNX330-N101 金属舵盘 | [下载 2164](https://www.robotis.com/service/download.php?no=2164) | [下载 2163](https://www.robotis.com/service/download.php?no=2163) |
| FPX330-H101 铰架 | [下载 2017](https://www.robotis.com/service/download.php?no=2017) | [下载 2016](https://www.robotis.com/service/download.php?no=2016) |
| FPX330-S101 侧架 | [下载 2021](https://www.robotis.com/service/download.php?no=2021) | [下载 2020](https://www.robotis.com/service/download.php?no=2020) |

官方索引见 [ROBOTIS 安装件 CAD 下载目录](https://en.robotis.com/service/downloadpage.php?ca_id=7030)。本项目保存的原始件、来源与校验值见 [vendor/SOURCES.md](vendor/SOURCES.md)。厂商图纸标为参考图；本文件不从外形尺寸猜测螺孔位置，也不把 STEP 外观当成公差和强度验证。XM430 的独立 X430、FR12-H101K、FR12-S101K CAD 位于其[官方 Drawings 节](https://emanual.robotis.com/docs/en/dxl/x/xm430-w350/#drawings)，不混入本轮 X330 装配。

## 控制和反馈采购理由

三款候选均能报告位置、速度、电流、母线电压和内部温度，并支持电流控制及基于电流的位置控制。位置分辨率不等于绝对精度；内部温度不等于绕组温度；电流经减速器后的足端力需要实测标定，不能直接当测力传感器。

本轮主控制器是 [OpenRB-150](https://emanual.robotis.com/docs/en/parts/controller/openrb-150/)：USB 连接主机、本地 MCU 执行通信超时与状态机，再通过 TTL 总线连接三颗执行器。主机上的现有硬件模拟器不能替代 MCU 固件。本地 watchdog、无效命令不续命、上电禁用、显式使能及故障锁存均须在实际固件和台架上验证；购买 OpenRB 不代表这些功能已经存在。

舵机自带 Bus Watchdog 可作为附加保护，但总线上其他报文可能满足其通信存活条件，不能代替针对有效运动命令的本地超时。机械急停应物理切断执行器电源；USB 控制器和测量系统可继续记录。采购与电源分配见 [PROCUREMENT.md](PROCUREMENT.md)。
