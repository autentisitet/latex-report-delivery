# latex-delivery-system

[English](README.md) | [简体中文](README_zh.md)

[![CI/CD 状态](https://github.com/autentisitet/latex-delivery-system/actions/workflows/ltx-ci.yml/badge.svg?branch=main)](https://github.com/autentisitet/latex-delivery-system/actions/workflows/ltx-ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Debian%2FUbuntu%20%7C%20Podman-blue)](https://github.com/autentisitet/latex-delivery-system)
[![LaTeX](https://img.shields.io/badge/LaTeX-XeLaTeX-green)](https://tug.org/xetex/)
[![Version](https://img.shields.io/badge/version-1.2.0-blue.svg)](https://github.com/autentisitet/latex-delivery-system)

**面向可复现跨平台 PDF 生产的私有 LaTeX 交付系统。**

系统集成 Windows MiKTeX 与 Debian/Ubuntu TeX Live 环境部署、任务级依赖审计、差异化报告写作 Skills、基于 Podman 的 CI，以及确定性的 XeLaTeX 构建。Windows 使用 MiKTeX 的按需包管理，Bash、Podman 与 CI 则使用统一的 TeX Live 容器工具链。

## 目录

- [前置要求](#zh-prerequisites)
- [快速开始](#zh-quick-start)
- [Podman 容器](#zh-podman)
- [安装参数](#zh-installer)
- [构建模板](#zh-build)
- [Skill 依赖账本](#zh-sdl)
- [换行符策略](#zh-line-endings)
- [CI/CD](#zh-ci)
- [Windows CI 超时说明](#zh-windows-timeout)
- [维护与许可证](#zh-maintenance)

---

## 前置要求 <a id="zh-prerequisites"></a>

Windows PowerShell 默认可能禁止执行本地脚本，可在管理员终端中执行：

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

支持的安装环境：

- Windows：PowerShell、Scoop、MiKTeX。
- Debian、Ubuntu、WSL：Bash、apt、TeX Live。
- Podman：使用 Ubuntu 24.04 镜像和相同的 apt 包列表。

MiKTeX 会在首次编译时下载缺少的 LaTeX 包，因此 Windows 环境需要可用的网络连接。

---

## 快速开始 <a id="zh-quick-start"></a>

### Windows

先安装 Scoop：

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
Invoke-WebRequest https://get.scoop.sh -OutFile install-scoop.ps1
Get-Content .\install-scoop.ps1
.\install-scoop.ps1
```

然后安装 LaTeX 环境：

```powershell
git clone https://github.com/autentisitet/latex-delivery-system.git
cd latex-delivery-system
.\installer.ps1
```

管理员级全局安装：

```powershell
.\installer.ps1 -ScoopGlobal -MpmGlobal
```

### Debian / Ubuntu / WSL

```bash
git clone https://github.com/autentisitet/latex-delivery-system.git
cd latex-delivery-system
chmod +x installer.sh ltx-build.sh
./installer.sh
```

使用清华 TUNA Ubuntu 镜像：

```bash
./installer.sh --mirror
```

镜像配置仅通过临时 apt sources 文件传入，不会覆盖系统原有的软件源。

---

## Podman 容器 <a id="zh-podman"></a>

容器构建时会运行 installer.sh，启动后的环境包含与 CI 相同的 Ubuntu apt/TeX Live 依赖。

### 使用 Compose（推荐）

```bash
podman compose up -d --build
podman compose exec latex bash
```

PDF 始终由容器内的 XeLaTeX 编译。宿主机只把 template 目录挂载到容器的 /workspace/template，用于提供源文件并接收生成的 PDF；构建脚本和 LaTeX 环境都来自镜像。

停止服务：

```bash
podman compose down
```

如果还要删除 Compose 创建的孤立容器：

```bash
podman compose down --remove-orphans
```

```bash
podman compose images
```

确认镜像 ID 后删除：

```bash
podman image rm <image-id>
```

### 不使用 Compose

Linux、macOS 或 WSL：

```bash
podman build -t latex-delivery-system:apt -f Containerfile .
podman run --rm -it --mount type=bind,source="$PWD/template",target=/workspace/template --workdir /workspace latex-delivery-system:apt bash -lc "bash ./ltx-build.sh template/lab-report-template/main.tex --clean"
```

Windows PowerShell：

```powershell
podman build -t latex-delivery-system:apt -f Containerfile .
podman run --rm -it --mount type=bind,source="$($PWD.Path)\template",target=/workspace/template --workdir /workspace latex-delivery-system:apt bash -lc "bash ./ltx-build.sh template/lab-report-template/main.tex --clean"
```

### 清理容器、镜像和构建缓存

使用 podman run 时，--rm 会在容器退出后自动删除容器。若之前启动过未自动删除的容器，可先查看：

```bash
podman ps -a
```

删除指定容器：

```bash
podman rm -f <container-name-or-id>
```

删除这个项目的独立镜像：

```bash
podman image rm latex-delivery-system:apt
```

查看构建缓存占用：

```bash
podman system df
```

清理未使用的构建缓存：

```bash
podman system prune --build
```

确认不再需要未使用的镜像、容器和网络后，再执行更彻底的清理：

```bash
podman system prune
```

---

## 安装参数 <a id="zh-installer"></a>

| 功能 | PowerShell | Bash | 说明 |
| --- | --- | --- | --- |
| 国内镜像 | `-Mirror` | `--mirror` | 使用 TUNA 镜像 |
| Scoop 全局安装 | `-ScoopGlobal` | 不适用 | 将 Scoop 包安装到全局目录，需要管理员权限 |
| MiKTeX 管理员模式 | `-MpmGlobal` | 不适用 | 使用 MiKTeX 管理员包目录，需要管理员权限 |
| 帮助 | `-Help` | `--help` | 显示帮助信息 |

在 GitHub Actions 中不安装 SumatraPDF，避免引入 CI 不需要的桌面应用。

---

## 构建模板 <a id="zh-build"></a>

Windows：

```powershell
.\ltx-build.ps1 -Template ".\template\lab-report-template\main.tex" -Clean
```

Debian、Ubuntu、WSL 或 Podman：

```bash
./ltx-build.sh "./template/lab-report-template/main.tex" --clean
```

`--clean`/`-Clean` 会在编译前清理 `.aux`、`.log`、`.toc`、`.nav` 等临时文件。构建引擎使用 XeLaTeX 并执行两轮编译，以解析目录和交叉引用。

模板会优先使用 Windows 系统字体；在 Debian、Ubuntu 和 Podman 中，会自动回退到 TeX Gyre、Latin Modern 和 Noto CJK 字体，不需要安装 Arial、Times New Roman 等专有字体。

内置模板：

- `template/lab-report-template/main.tex`
- `template/paper-slides-template/main.tex`
- `template/ppt-template/main.tex`

---

## Skill 依赖账本 <a id="zh-sdl"></a>

`scripts/ltx_deps.py` 在编译前扫描根 `.tex`、递归 `\input`/`\include` 文件以及本地 `.sty`/`.cls`，再通过 `kpsewhich` 核验当前机器上的宏包。SDL 是本地审计记录，不是依赖缓存；每次 `ensure` 都重新检查当前环境，旧记录不会让新容器、新 runner 或另一台机器跳过验证。

Linux、macOS 或容器：

```bash
python3 scripts/ltx_deps.py ensure engineering-capstone-report \
  template/lab-report-template/main.tex \
  --task capstone-2026-demo
```

Windows：

```powershell
python .\scripts\ltx_deps.py ensure engineering-capstone-report `
  .\template\lab-report-template\main.tex `
  --task capstone-2026-demo
```

- `--task` 必填，并且应对一个交付任务保持稳定。同一文件夹甚至同一个 `main.tex` 承载不同任务时，使用不同任务 ID。
- 同一 `task + skill + texfile` 会更新原记录，不会重复堆积；不同任务会保留独立记录。
- 缺包时命令返回非零并写入 `missing`。取得用户对系统安装的许可后，以同一任务 ID 加 `--install` 重跑。
- 只有 SDL 命令实际完成的安装才记录 `installed_by_task`；它不能推断用户在其他终端手动安装了什么。
- `python3 scripts/ltx_deps.py status --task capstone-2026-demo` 可查看指定任务记录。
- `/.ltx-deps.json` 和短期锁文件被 Git 忽略，因为其中包含本机解析路径、时间和任务状态，不应在用户或 runner 之间共享。

SDL 测试分三层：函数级单元测试；使用独立进程和假 `kpsewhich` 的 CLI 端到端测试；Linux TeX Live 与 Windows MiKTeX CI 中使用真实 `kpsewhich` 的集成测试。CLI 测试会实际验证同一 `main.tex` 的两个任务独立记账，并在可用宏包发生变化后确认旧 ledger 不会跳过重新检查。

`evals/train_queries.json` 与 `evals/validation_queries.json` 保存固定的 60/40 路由划分：每个 skill 8 条正向 + 8 条负向 query，覆盖 direct、indirect、embedded、boundary 四类。CI 会离线校验数据集 schema、标签覆盖、划分比例和 skill 引用；这不等于真实模型行为已经自动评分。要验证模型是否真的选对 skill 并遵循约束，还需要独立 Codex eval runner 执行这些 prompt 并审阅输出。

Windows 安装器使用 Scoop 官方 Main bucket 中的 `python` manifest，因此命令是 `scoop install python`；该 manifest 同时提供 `python` 和 `python3` shim。Linux 安装器和 Podman 镜像安装 `python3`。

### 路由评测（deepseek-v4-flash，low reasoning）

这是固定 60/40 分割上的一次冷启动快照：48 条 query × 3 次 = 144 个 ephemeral Codex 会话（全量 evals 太贵，约 530 万 tokens，因此刻意跳过迭代调优）。它衡量 skill 入口是否被读取，不代表输出质量；本次未做迭代调优。

**混淆计数**（positive 表示目标 skill 应被读取）：

| 计数 | Train | Validation | 合计 |
| --- | ---: | ---: | ---: |
| Trials | 90 | 54 | 144 |
| TP | 45 | 24 | 69 |
| FN | 0 | 3 | 3 |
| FP | 6 | 2 | 8 |
| TN | 33 | 23 | 56 |
| Inconclusive | 6 | 2 | 8 |

**路由指标**（inconclusive 不进入分母）：

| 指标 | Train | Validation | 合计 |
| --- | ---: | ---: | ---: |
| Precision | 0.8824 | 0.9231 | 0.8961 |
| Recall | 1.0000 | 0.8889 | 0.9583 |
| F1 | 0.9375 | 0.9057 | 0.9262 |
| Accuracy | 0.9286 | 0.9038 | 0.9191 |
| FPR | 0.1538 | 0.0800 | 0.1250 |
| FNR | 0.0000 | 0.1111 | 0.0417 |
| Specificity | 0.8462 | 0.9200 | 0.8750 |
| Inconclusive rate | 0.0667 | 0.0370 | 0.0556 |

**可视化：**

![Routing confusion matrix](assets/evals/routing-confusion.png)

<details>
<summary>怎么读：混淆矩阵</summary>

行是预期（positive = 该 skill 应被读取，negative = 不应被读取），列是观测（loaded = 读到了入口，not loaded = 没读，inconclusive = 基础设施失败拿不到证据）。左上角 TP=69、中排 TN=56 是好格子；左下 FP=8 是负样本误触发、上中 FN=3 是正样本漏读。本次主要问题是 8 个 FP——"不该触发却触发"，应优先修 boundary/embedded 负样本的 description 边界。
</details>

![Per-skill precision and recall](assets/evals/routing-per-skill.png)

<details>
<summary>怎么读：各 skill 的 P/R</summary>

precision 是"触发了就触发对"，recall 是"该触发的都触发到了"。两柱都接近 1 代表该 skill 路由干净。本次 recall 都是 0.96（基本不漏），但 research 和 startup 的 precision 只有 0.85——它们被一些不相关的近邻 query 误触发。修这两个 skill 时优先看 boundary 类负样本。
</details>

![Per-skill missed and false activations](assets/evals/routing-per-skill-errors.png)

<details>
<summary>怎么读：漏报与误触发</summary>

把上面 P/R 拆成两类错误：橙色 FNR = 该读没读（漏报），蓝色 FPR = 不该读却读（误触发）。蓝条越长说明越容易被不相关请求带偏。本次 capstone 干净，research/startup 各有约 0.15 的 FPR，与 per-skill 图里 precision 偏低互证。
</details>

![Per-skill precision, recall, and F1 radar](assets/evals/routing-radar.png)

<details>
<summary>怎么读：雷达图</summary>

三张雷达分别对应 precision / recall / F1，三个 skill 是三条轴，越靠近外圈越好。某条轴明显内收 = 该 skill 在该指标上最弱。本次 precision 雷达上 research/startup 略内收，与前面的结论一致。
</details>

![Train vs validation metric comparison](assets/evals/routing-trend.png)

<details>
<summary>怎么读：train / validation 对比</summary>

四个指标各画 train 和 validation 两个点。两点越接近说明结果越稳——没在 train 上过拟合。本次四个指标都基本重合，快照可信。以后若为了修 FP 去调 description，再看这张图时 gap 变大就要警惕过拟合。
</details>

![Query trigger-rate stability](assets/evals/routing-trigger-rate.png)

<details>
<summary>怎么读：触发率稳定性</summary>

每条 query 跑 3 次，横轴是"这 3 次里目标 skill 被读到的比例"。理想的图是：should-trigger 全部堆在 1.0，should-not-trigger 全部堆在 0。落在中间（如 0.33/0.67）的 query 是跨运行不稳定、值得优先复查的边界样例。
</details>

![Inconclusive trials by reason](assets/evals/routing-inconclusive.png)

<details>
<summary>怎么读：不可判定原因</summary>

这是基础设施噪音，不是路由好坏：timeout/进程失败/output_cap 等导致该次会话拿不到有效证据，所以被剔除出 P/R/F1 的分母。本次共 8 条（4 timeout + 4 其他），占 5.6%，可接受；如果这个比例很高，要先查评测环境而不是改 skill。
</details>

---

## 换行符策略 <a id="zh-line-endings"></a>

`.gitattributes` 负责仓库级换行规范：Git 索引中的文本统一存储为 LF；PowerShell、批处理脚本在 Windows 工作树中使用 CRLF；Shell、Python、YAML、Markdown、LaTeX 和容器配置始终使用 LF。这样 Git 不会把整份文件的 LF/CRLF 转换显示成内容修改，同时真正的文本变更仍会进入 diff。

推荐为当前克隆设置：

```bash
git config --local core.autocrlf false
git config --local core.eol lf
git config --local core.safecrlf true
```

拉取新的 `.gitattributes` 后，如工作树已经混有旧换行符，可在确认当前修改已保存后执行一次：

```bash
git add --renormalize .
git status --short
git diff --cached --check
```

`git add --renormalize .` 会重建索引中的文本表示，不应在有未确认改动时盲目执行。不要使用 `-w` 或全局关闭换行检查来“忽略”差异，因为那也可能隐藏真实空白修改。

---

## CI/CD <a id="zh-ci"></a>

当前 GitHub Actions 会并行检查 Windows/MiKTeX 和 Linux/Podman/TeX Live；两者使用不同的工具链和缓存目录，因此保留为两个独立 job，而不是强行合并成一个包含大量条件分支的 matrix job。只有 Podman 生成的 PDF 被视为最终版本：

1. 工具测试 job 先运行 SDL 单元测试，覆盖任务隔离、并发写入、环境重检和安装来源。
2. Windows job 恢复或安装用户级 Scoop/MiKTeX/Python，使用真实 `kpsewhich` 运行 SDL 双任务测试，并编译三个模板。
3. Linux job 在 Ubuntu runner 上恢复或构建包含 Python 和 SDL 脚本的 Podman apt/TeX Live 镜像。
4. Linux job 检查 Python、XeLaTeX、模板宏包和字体，并在真实 TeX Live 中运行 SDL 双任务测试。
5. 两个平台分别编译三个模板，任意一边失败都会使 CI 失败。
6. Windows PDF 只用于临时验证，runner 结束后丢弃。
7. 仅上传 Podman 生成的 `pdf-assets-apt-podman` PDF 构建产物。
8. 仅上传 Podman 生成的 `pdf-assets-apt-podman` PDF 构建产物；CI 不把生成的 PDF 提交回仓库，也不需要任何带写权限的自动化身份。

这样本地 Podman 与 CI 使用完全相同的 apt 包列表，不依赖 runner 预装的 LaTeX 环境。

缓存键同时计算 Containerfile、installer.sh 和 `scripts/**`，并包含可手动递增的缓存代际标记。修改基础镜像、apt 包列表或缓存代际会自动重建镜像；缓存还提供按 Linux runner 匹配的前缀回退。若缓存归档无法被 Podman 加载，CI 会自动重新构建。只修改模板、README 或构建脚本不会重新下载整个 TeX Live 环境，因为 CI 只把宿主机的 template 目录挂载到容器的 /workspace/template，构建脚本来自镜像。

Podman 镜像缓存只适用于 Linux。Windows CI 使用独立的 Scoop/MiKTeX 环境，并缓存用户级 Scoop、LOCALAPPDATA/MiKTeX 和 APPDATA/MiKTeX。两套缓存不能互相复用。MiKTeX 会预装模板直接使用的顶层宏包，同时保留 JIT 自动安装以处理间接依赖和未来新增依赖。

CI 的运行约束：

- apt 使用无交互模式；MiKTeX 仅在 CI 中禁止用户交互并启用宏包自动安装，本地安装默认不改写这些全局行为（需要时显式加 `-AutoInstall`）。
- Windows CI 跳过 SumatraPDF 和所有桌面组件。
- Linux 模板构建、Windows 安装和 Windows 编译都有独立硬超时。

安全边界：

- 两个构建 job 只有仓库只读权限，checkout 后不保留 Git 凭据。
- 官方 GitHub Actions 固定到已核验的完整 commit SHA。
- PR 可以读取 main 的可信缓存，但不能写入新缓存或推送文件。
- Windows job 会校验固定的 Scoop 安装器提交；apt、Scoop 和 MiKTeX 分别校验各自的包或元数据。
- TUNA 镜像使用 HTTPS。剩余供应链边界是 Ubuntu、Scoop、MiKTeX、GitHub 和 Docker Hub 的上游基础设施。

---

## Windows CI 超时说明 <a id="zh-windows-timeout"></a>

旧版 `installer.ps1` 的 MiKTeX 初始化条件存在问题：Scoop 安装 MiKTeX 后，`initexmf` 已经出现在 PATH 中，脚本因此跳过 `AutoInstall` 和无交互配置。编译遇到缺包时会等待用户确认，而 CI 无法输入，最终只能等到 job 超时。

目前脚本已调整为：

- 仅在 CI 中设置自动安装与禁止用户交互；本地安装默认不修改 MiKTeX 全局行为，需要本地非交互编译时显式加 `-AutoInstall`。
- 安装前刷新 MiKTeX 包数据库（`mpm --update-db`），并显式预装 `xeCJK`，避免 ctex 的间接依赖缺包。
- 检查 Scoop、MiKTeX 原生命令的退出码，失败时立即终止。
- 全局安装时使用全局 Scoop 根目录查找 MiKTeX。
- CI 中跳过不需要的 SumatraPDF。
- 使用全局安装参数但没有管理员权限时立即报错。

---

## 维护与许可证 <a id="zh-maintenance"></a>

清理被 `.gitignore` 忽略的构建文件：

```bash
git clean -fdX
```

此命令会永久删除生成的 PDF 和其他忽略文件，执行前请确认不需要保留这些文件。

- 主要编译器：XeLaTeX
- Windows 发行版：MiKTeX
- Debian/Ubuntu/Podman 发行版：TeX Live
- 版本：1.2.0
- 许可证：[MIT](LICENSE)

[返回顶部](#latex-delivery-system) · [English README](README.md)
