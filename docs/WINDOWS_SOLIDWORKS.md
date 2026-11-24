# Windows + SOLIDWORKS 开发说明

**PETG 全打印样机：** 优先按 [SL0-P1 打印与装配说明](../hardware/single_leg_v0/PRINTED_PROTOTYPE.md)
取得打印包；其中 STEP 可在 SOLIDWORKS 中编辑，STL 已按建议打印方向落床。
以下原有生成命令对应 SL0-R1；SL0-P1 使用独立的 `build_printed.py` / `check_printed.py`，不覆盖 R1。

本项目的机械开发转向 Windows + SOLIDWORKS。当前交付仍是 **SL0-R1 的 CadQuery 源码、STEP 几何和检查记录**；没有生成原生 `.SLDPRT` / `.SLDASM`，也没有在 SOLIDWORKS 中完成导入验收。Windows 上的 CadQuery 自动检查状态见 [GitHub Actions](https://github.com/SekWaf/fly-re-embodiment/actions)；自动几何检查不能代替 SOLIDWORKS 导入或实物验收。

## 先恢复当前 STEP

使用 Windows 原生 PowerShell，从仓库根目录执行。机械 CAD 有独立环境：`hardware/single_leg_v0/pyproject.toml` 固定 Python 3.12、CadQuery 2.6.1、Matplotlib 3.10.7 和 pytest 8.4.2。不要复制 macOS 的 `.venv` 到 Windows，也不要为安装 CAD 修改神经仿真环境。

先安装 Git，并按 [uv 官方安装说明](https://docs.astral.sh/uv/getting-started/installation/)安装 Windows 版 uv（例如 `winget install --id=astral-sh.uv -e`）。重新打开 PowerShell，确认 `git --version` 与 `uv --version` 可用，然后克隆：

```powershell
git clone https://github.com/SekWaf/fly-re-embodiment.git
cd fly-re-embodiment
```

再运行：

```powershell
# 当前目录必须是仓库根目录。
uv sync --project hardware/single_leg_v0 --frozen
if ($LASTEXITCODE -ne 0) { throw 'CAD dependency sync failed' }

uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/fetch_vendor.py
if ($LASTEXITCODE -ne 0) { throw 'Vendor CAD download or hash verification failed' }

New-Item -ItemType Directory -Force hardware/single_leg_v0/generated | Out-Null

uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/analysis.py
if ($LASTEXITCODE -ne 0) { throw 'Load analysis failed' }

uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/build.py
if ($LASTEXITCODE -ne 0) { throw 'CAD generation failed' }

uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/check_cad.py
if ($LASTEXITCODE -ne 0) { throw 'CAD checks failed' }

uv run --project hardware/single_leg_v0 --frozen python hardware/single_leg_v0/cad/render.py
if ($LASTEXITCODE -ne 0) { throw 'Drawing generation failed' }

uv run --project hardware/single_leg_v0 --frozen pytest hardware/single_leg_v0/tests -q
if ($LASTEXITCODE -ne 0) { throw 'CAD tests failed' }
```

`--frozen` 使用已有锁文件，避免同步时重新解析并改写依赖；它不是跨平台运行成功的保证，见 [uv 锁定与同步说明](https://docs.astral.sh/uv/concepts/projects/sync/)。当前命令依据仓库脚本编写；CI 的 `windows-cad` 作业覆盖 Windows 依赖安装、STEP 导出、几何检查和渲染，最新结果以 Actions 记录为准。如遇 wheel、OpenCascade 或 VTK 加载错误，保留完整报错，不通过升级锁文件掩盖差异。CadQuery 的安装入口见[官方安装文档](https://cadquery.readthedocs.io/en/latest/installation.html)。

原厂 STEP 及包含其几何的总成 STEP/预览不随 Git 分发。`fetch_vendor.py` 从清单中的官方来源下载并核对 SHA256，已存在的文件也会核验。下载或哈希失败时停止，不跳过核验；厂家模型的使用与再分发仍受原权利约束，见 [vendor/SOURCES.md](../hardware/single_leg_v0/vendor/SOURCES.md)。

## 在 SOLIDWORKS 打开与检查

1. 先查看 `hardware/single_leg_v0/generated/SL0-R1_review_drawings.pdf`，再用 **文件 → 打开**选择 STEP。先开 `single_leg_assembly.step` 检查腿，再开 `test_bench_assembly.step` 检查台架；只改一个零件时，优先打开 `parts_manifest.json` 列出的对应自制件 STEP。
2. 在 STEP 导入选项中保留多实体/装配结构，避免为方便显示而合并成一个实体。不同 SOLIDWORKS 版本和 3D Interconnect 设置可能导入为带外部引用的模型、装配或多实体零件；**以实际 FeatureManager 树为准**，核对零件名称、数量、位置及缺失实体。当前 CadQuery 输出包含命名组件与静态摆放，但不保证各版本导入后层级完全相同。
3. 在 **工具 → 选项 → 文档属性 → 单位**选用 **MMGS（毫米、克、秒）**。用“测量”核对底板 **300 × 240 × 8 mm**，并核对腿的主要轴距 **45 / 50 / 65 mm**。单位显示设置不能修复已经发生的几何缩放；若尺寸差 25.4 倍等，回到导入单位处理，不直接对总成随意缩放。
4. 检查实体是否完整、是否存在意外曲面体、坏面或间隙。按当前版本帮助使用 **Import Diagnostics（导入诊断）**。若 3D Interconnect 关联使诊断或编辑入口不可用，保留原导入副本，在独立工作副本中按该版本支持的方法断开关联，或关闭 3D Interconnect 后重新导入再诊断；不要直接破坏唯一参考副本。修复后重新测量关键孔距和尺寸。官方入口：[SOLIDWORKS Import Diagnostics](https://help.solidworks.com/2025/english/SolidWorks/sldworks/c_Import_Diagnostics.htm)。
5. 对整个台架运行干涉检查，并检查运动接口、沉孔、工具入口和线束空间。导入成功只证明能读取几何；现有检查仅覆盖有限姿态，不保证连续运动、装入路径、打印配合或承载。具体装配顺序和未验证尺寸以[单腿 README](../hardware/single_leg_v0/README.md)为准。

建议把原生工作副本放在独立目录，例如 `hardware/single_leg_v0/solidworks/SL0-R1-work/`，不要覆盖 `generated/` 下的原始 STEP。零件文档另存为 `.SLDPRT`，装配文档另存为 `.SLDASM`，同时保存其引用的所有零件并检查重开后引用能解析。若导入结果是多实体零件，它仍是零件文档：不能通过改扩展名把它变成装配；应调整导入方式重新导入，或在明确各实体归属后另建原生装配。

## 怎样修改而不丢失可复现性

STEP 传递当前形状、组件与位置，**本项目导出的 STEP 不包含原始参数化草图/拉伸特征树，也没有 SOLIDWORKS 运动配合（mates）**。保存为原生格式不会自动恢复这些设计意图。可以在导入实体上新增草图、切除等特征，或使用直接编辑；需要参数化长期维护的零件，应逐步建立自己的原生特征。需要运动预览时另建关节配合与角度限位，使用当前轴线及实物标定结果；静态摆放不能代替旋转副，也不能代替运动学或物理验收。

先修改 `SL01` 至 `SL05` 和 `TB01` 自制件。原厂 XC330 总成保留为有来源的安装参考，不能通过改小舵机模型“解决”装配干涉。当前基准为标准塑料 horn + rear idler；N101 金属舵盘的安装外伸尚待测量，不能直接替换并沿用旧接口面。

**当前可复现设计源仍是 `design.json` 和 `cad/build.py`。** 前者控制主要轴距、姿态和载荷假设，后者还显式定义厚度、窗口、孔位及组件摆放；STEP 是它们的输出。现有 `cq.Assembly(...).save(...step)` 和零件 `cq.exporters.export(...)` 用法见[CadQuery 导入导出说明](https://cadquery.readthedocs.io/en/latest/importexport.html)，项目执行版本以锁文件为准。

在 SOLIDWORKS 手改后，记录改动尺寸、基准面、原因与版本，并将等效改动同步回 CadQuery 源码，再运行上述生成、载荷计算和检查，与原生工作副本逐件比对。否则下一次生成会重新输出旧几何。`check_cad.py` 检查的是源码生成结果，**不会检查手改后的 SLDPRT/SLDASM**，也不能把旧的检查收据用于新版原生模型。若以后正式将原生 SOLIDWORKS 文件设为主设计源，应单独更改版本与验证流程，不能让两套来源同时自称唯一正确。

## Windows 台架与 Linux / WSL2 神经计算的边界

- **Windows 原生：** SOLIDWORKS 建模、机械评审，以及后续经驱动和通信验证的本地台架采集与调试。机械 CAD 环境不包含可直接控制实体腿的完整已验证系统。
- **神经仿真：** 已可在 Windows 原生运行（见 [Windows 指南](WINDOWS.md)，2026-11-23 结果与 macOS 参考一致）；Linux 仍用于未来 GPU 环境。WSL2 未测试；CAD 可生成不证明神经闭环已跑通。
- **实体台架：** 本地 MCU 负责看门狗与使能，独立硬件链负责断电急停；上位机或 WSL2 的通信中断不能代替这些保护。跨系统接口、USB 所有权、时钟和延迟必须单独验证，不能默认 WSL2 已能稳定访问舵机。迁移说明不授权通电或运动，不改变当前受限单腿试验与实物验收条件。

## 资料核对状态

编写日期：2026-10-13。仓库的依赖声明、生成脚本、文件名和现有设计边界已作本地核对。
uv Windows 安装方式已核对官方文档；SOLIDWORKS 的
[通用导入选项](https://help.solidworks.com/2026/english/SolidWorks/sldworks/hidd_options_import_general.htm?id=18.1)
和 [3D Interconnect](https://help.solidworks.com/2026/english/SolidWorks/sldworks/c_sw_3d_interconnect.htm?id=18.20)
官方资料列出了 STEP 与多实体/装配导入能力，具体菜单按所装版本核对。
仓库设置了 Windows CAD CI；它运行 CadQuery 生成、实体检查和渲染，不启动 SOLIDWORKS。
首次工作站配置仍需记录 Windows、SOLIDWORKS、uv 版本，并完成实际导入和引用检查。
