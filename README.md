# latex-delivery-system

[English](README.md) | [简体中文](README_zh.md)

[![CI/CD Status](https://github.com/autentisitet/latex-delivery-system/actions/workflows/ltx-ci.yml/badge.svg?branch=main)](https://github.com/autentisitet/latex-delivery-system/actions/workflows/ltx-ci.yml)
[![GitHub release](https://img.shields.io/github/v/release/autentisitet/latex-delivery-system?include_prereleases)](https://github.com/autentisitet/latex-delivery-system/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Debian%2FUbuntu%20%7C%20Podman-blue)](https://github.com/autentisitet/latex-delivery-system)
[![LaTeX](https://img.shields.io/badge/LaTeX-XeLaTeX-green)](https://tug.org/xetex/)
[![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)](https://github.com/autentisitet/latex-delivery-system)

**A private LaTeX delivery system for reproducible cross-platform PDF production.**

The system combines Windows MiKTeX and Debian/Ubuntu TeX Live setup, task-scoped dependency auditing, differentiated report-writing skills, Podman-based CI, and deterministic XeLaTeX builds. It uses MiKTeX's dynamic JIT (Just-in-Time) package management for storage-constrained Windows environments and a pinned TeX Live container toolchain for consistent local and CI delivery.

---

## 📑 Table of Contents

* [⚠️ Prerequisite & Notices](#prerequisites)
* [🔍 Architecture & Design Decisions](#architecture-decisions)
* [🛠 Quick Start & Deployment](#setup-guide)
* [🛠 Installer Configuration](#installer-config)
* [🏗 The Enhanced Build Engine](#build-engine)
* [📒 Skill Dependency Ledger](#skill-dependency-ledger)
* [↩️ Line-ending Policy](#line-endings)
* [🎨 Template Gallery](#templates)
* [📖 Technical Reference](#technical-reference)
* [🛠 Maintenance & Troubleshooting](#maintenance)
* [🚀 CI/CD Integration](#cicd)
* [📄 Metadata & License](#metadata)

---

## ⚠️ Prerequisite & Notices <a id="prerequisites"></a>

> [!CAUTION]
> ### Execution Policy
> `Windows PowerShell` restricts script execution by default. To authorize the local toolchain, execute the following in an Admin session once:
>
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

> [!WARNING]
> ### Network Dependency & Mirroring
> The Windows micro-kernel installer utilizes `MiKTeX JIT`. This drastically reduces initial storage footprint (~200MB), but **requires an active internet connection** during the first compilation of any new template to fetch missing `.sty` packages.
>
> * **Users in China**: It is highly recommended to use the `-Mirror` flag during installation to route downloads through the TUNA mirror for optimal speed.

---

## 🔍 Architecture & Design Decisions <a id="architecture-decisions"></a>

* **Focused Toolchain Orchestration** – Windows CI validates the Scoop/MiKTeX path, while Debian/Ubuntu and the canonical PDF build use the apt-based Podman/TeX Live environment.

* **Deterministic Build Pipeline** – Implements an idempotent atomic state machine. The multi-pass compilation logic guarantees that auxiliary data (`TOC`, `TikZ`, `Cross-references`) is correctly synchronized without manual intervention.

* **Self-Healing Pre-flight Audit** – Instead of failing mid-compilation, the engine performs a static analysis of `\usepackage` declarations, cross-referencing them against the local `kpsewhich` database to preemptively flag and resolve missing assets.

* **Non-Intrusive Mirror Injection** - Implements stateless repository routing. Mirror sources are injected via temporary scoped configurations, accelerating downloads without modifying global system software sources.

* **Standardized Engine Interface** – Standardized on `XeLaTeX` to leverage native UTF-8 handling and system-level font mapping (OpenType/TrueType), eliminating "font-not-found" regressions across different OS environments.

* **Deep Workspace Decoupling** – Implements a strict separation between source logic (`.tex`, `.sty`) and transient metadata (`.aux`, `.log`), enforced via industrial-standard `.gitignore` patterns.

* **Container Parity** – Local Podman and GitHub Actions both build from the same Ubuntu `Containerfile`, so they receive the same apt packages.

* **CI/CD Log Optimization** – Implements smart log grouping (`::group::` / `::endgroup::`) with nested hierarchy support. Critical phases (dependency audit, compilation passes, result validation) are automatically foldable in GitHub Actions, dramatically reducing CI log noise while preserving full debugging capability.

**Decision: Single-Engine Architecture**
By standardizing exclusively on XeLaTeX, the suite eliminates "font-not-found" regressions across different operating systems while providing out-of-the-box UTF-8 support for CJK templates.

---

## 🛠 Quick Start & Deployment <a id="setup-guide"></a>

### 1. Environment Bootstrapping

**Ad-hoc Execution (Standalone)**
Suitable for rapid environment setup without local repository persistence.

* Windows (PowerShell Admin):

```Powershell
# Download the pinned revision, then inspect it before execution.
Invoke-WebRequest https://raw.githubusercontent.com/autentisitet/latex-delivery-system/b400837586bdce4edbead3a37d414f98663f31cd/installer.ps1 -OutFile installer.ps1
Get-Content .\installer.ps1
.\installer.ps1

# For users in China (enables the TUNA mirror)
.\installer.ps1 -Mirror
```

* Debian / Ubuntu / WSL (Bash):

```Bash
# Download the pinned revision, then inspect it before execution.
curl --fail --location --output installer.sh \
  https://raw.githubusercontent.com/autentisitet/latex-delivery-system/b400837586bdce4edbead3a37d414f98663f31cd/installer.sh
less installer.sh
bash installer.sh

# For users in China (enables the TUNA mirror)
bash installer.sh --mirror
```

> [!IMPORTANT]
> ### 🌐 Mirror Strategy & System Integrity
> To ensure high-speed downloads in restricted networks without compromising system stability, the suite implements a **Non-Intrusive Mirror Injection** logic. We use **Scoped Injection** instead of permanently overwriting global configurations:

| Environment | Mirror Source | Injection Mechanism | Restoration / Persistence |
| :--- | :--- | :--- | :--- |
| **Ubuntu / WSL** | TUNA (Tsinghua) | Temporary `/tmp/tuna_sources.list` via `-o Dir::Etc::SourceList` | **Atomic**: Temporary config is deleted immediately after execution. |

**Repository Integration (Development)**
Recommended for full access to internal build engines and template structures.

* Windows (PowerShell):

```powershell
git clone https://github.com/autentisitet/latex-delivery-system.git
cd latex-delivery-system
powershell -ExecutionPolicy Bypass -File .\installer.ps1
```

* Debian / Ubuntu / WSL (Bash):

```Bash
git clone https://github.com/autentisitet/latex-delivery-system.git
cd latex-delivery-system
chmod +x installer.sh
./installer.sh
```

* Podman (same apt environment as CI):

```bash
podman compose up -d --build
podman compose exec latex bash
```

The container performs the LaTeX compilation. Only the template directory is bind-mounted, so template edits and generated PDFs stay on the host while XeLaTeX and the build script run inside the image.

Stop the service:

```bash
podman compose down
```

Remove Compose-created orphan containers if necessary:

```bash
podman compose down --remove-orphans
```

List the Compose image:

```bash
podman compose images
```

Remove it by image ID after checking the list:

```bash
podman image rm <image-id>
```

Standalone run on Linux, macOS, or WSL:

```bash
podman build -t latex-delivery-system:apt -f Containerfile .
podman run --rm -it --mount type=bind,source="$PWD/template",target=/workspace/template --workdir /workspace latex-delivery-system:apt bash -lc "bash ./ltx-build.sh template/lab-report-template/main.tex --clean"
```

Windows PowerShell:

```powershell
podman build -t latex-delivery-system:apt -f Containerfile .
podman run --rm -it --mount type=bind,source="$($PWD.Path)\template",target=/workspace/template --workdir /workspace latex-delivery-system:apt bash -lc "bash ./ltx-build.sh template/lab-report-template/main.tex --clean"
```

Remove a standalone container or image:

```bash
podman ps -a
podman rm -f <container-name-or-id>
podman image rm latex-delivery-system:apt
```

Inspect and clean unused build cache:

```bash
podman system df
podman system prune --build
```

Use podman system prune only after confirming that unused images, containers, networks, and cache can be removed.
### 2. Atomic Build Execution

The build engine provides a standardized interface for both PowerShell and Bash.

* Windows

```powershell
cd latex-delivery-system
powershell -ExecutionPolicy Bypass -File .\ltx-build.ps1 -Template ".\template\lab-report-template\main.tex" -Clean
```

* Debian / Ubuntu / WSL

```bash
cd latex-delivery-system
chmod +x ltx-build.sh
./ltx-build.sh "./template/lab-report-template/main.tex" --clean
```

---

## 🛠 Installer Configuration <a id="installer-config"></a>

The `installer` script supports the following parameters for environment customization:

| Parameter | PowerShell | Bash | Description |
| :--- | :--- | :--- | :--- |
| **Mirror** | `-Mirror` | `--mirror` | Use TUNA (Tsinghua University) mirror for faster downloads in China |
| **Global Mode (Scoop)** | `-ScoopGlobal` | N/A | Install packages system-wide (Windows only) |
| **Global Mode (MiKTeX)** | `-MpmGlobal` | N/A | Configure MiKTeX in administrative mode (Windows only) |
| **Help** | `-Help` | `--help` | Display help information |

**Usage Examples:**

```powershell
# Windows: Install with TUNA mirror and global mode
.\installer.ps1 -Mirror -ScoopGlobal -MpmGlobal
```

---

## 🏗 The Enhanced Build Engine <a id="build-engine"></a>

`ltx-build` is an automated state machine that orchestrates the LaTeX compilation lifecycle.

**Logic Parameters:**

| Function | PowerShell (Windows) | Bash (Debian/Ubuntu/WSL) | Description |
| :--- | :--- | :--- | :--- |
| **Entry Point** | `-Template` or `Pos 0` | `$1` | Defines the entry point (Defaults to `main.tex`) |
| **Cleanup** | `-Clean` or `-c` | `-c` or `--clean` | Purges 20+ transient auxiliary extensions before building |
| **-Help** | `-Help` or `-h`or`-?` | `--help` or `-h` | Displays the help documentation |

**Intelligent Workspace Sanitization:**

The --clean flag triggers a deep-clean state machine that purges 25+ types of transient LaTeX debris, ensuring a deterministic "pristine" state for every build. Targeted assets include:

* **Core Metadata:** `.aux,` `.log`, `.out`, `.toc`, `.fls`, `.fdb_latexmk`, `.synctex.gz`

* **Bibliographies:** `.bbl`, `.blg`, `.bcf`, `.run.xml` (BibTeX/Biber support)

* **Interactive Elements:** `.nav`, `.snm`, `.vrb` (Full Beamer support)

* **Indexing & Lists:** `.idx`, `.ind`, `.ilg`, `.lof`, `.lot`, `.maf`, `.mtc*`

* **Dynamic Graphics & Logic:** `.tikz`, `.pgf`, `.pyg` (Minted cache), `.thm`
>
> [!TIP]
> **Why deep clean?** LaTeX auxiliary files can sometimes become "stale" (e.g., after changing section titles or moving files), leading to persistent compilation errors. The --clean flag eliminates these ghost regressions.

---

## 📒 Skill Dependency Ledger <a id="skill-dependency-ledger"></a>

`scripts/ltx_deps.py` scans the root `.tex` file, recursive `\input`/`\include` files, and local `.sty`/`.cls` wrappers before checking the current machine with `kpsewhich`. The SDL file is a local execution audit, not a dependency cache: every `ensure` invocation revalidates the active environment.

Linux, macOS, or a container:

```bash
python3 scripts/ltx_deps.py ensure engineering-capstone-report \
  template/lab-report-template/main.tex \
  --task capstone-2026-demo
```

Windows:

```powershell
python .\scripts\ltx_deps.py ensure engineering-capstone-report `
  .\template\lab-report-template\main.tex `
  --task capstone-2026-demo
```

The task ID is required and must remain stable for one deliverable. Different tasks may safely use the same folder and even the same `main.tex` when they use different task IDs. A repeated `task + skill + texfile` run updates its record, while separate tasks remain independent. Missing packages are recorded and return a nonzero status; after obtaining permission for system changes, rerun with the same task ID and `--install`. Only installations actually performed by SDL are marked `installed_by_task`.

The repository ignores `/.ltx-deps.json` and its short-lived lock because they contain machine paths, timestamps, and task-local state. Inspect records with `python3 scripts/ltx_deps.py status --task capstone-2026-demo`.

SDL is tested at three levels: function-level unit tests; CLI end-to-end tests that launch a separate process with a controlled fake `kpsewhich`; and real `kpsewhich` integration checks in Linux TeX Live and Windows MiKTeX CI. The CLI tests verify separate records for two tasks sharing one `main.tex` and verify that a changed environment overrides an older successful ledger record.

`evals/skill-routing.json` contains direct and boundary cases for the three skills. CI validates the fixture schema, coverage, and referenced skill packages. This protects the evaluation corpus, but it is not an automated score of model behavior; confirming that a model actually routes and responds correctly still requires an independent Codex run or a dedicated eval runner that executes the prompts and reviews the outputs.

On Windows, the installer uses the `python` manifest from Scoop's official Main bucket (`scoop install python`); that manifest exports both `python` and `python3` shims. Linux and Podman install `python3` through apt.

---

## ↩️ Line-ending Policy <a id="line-endings"></a>

`.gitattributes` stores normalized text as LF in the Git index. PowerShell and batch files use CRLF in Windows working trees, while Shell, Python, YAML, Markdown, LaTeX, and container configuration remain LF. This prevents line-ending-only rewrites from appearing as full-file changes without hiding real whitespace edits.

Recommended per-clone settings:

```bash
git config --local core.autocrlf false
git config --local core.eol lf
git config --local core.safecrlf true
```

After pulling the new attributes, an existing mixed checkout can be normalized once, after saving or committing intentional edits:

```bash
git add --renormalize .
git status --short
git diff --cached --check
```

Do not use `-w` or globally disable whitespace checks merely to hide LF/CRLF churn; those approaches can also conceal real changes.

---

## 🎨 Template Gallery <a id="templates"></a>

| Template | Engine | Optimization Focus | Core Component |
| --- | --- | --- | --- |
| **Lab Report** | XeLaTeX | Structural Logic | `report-style.sty` (tcolorbox) |
| **PPT Modern** | XeLaTeX | Vector Graphics | TikZ Overlay Headers |
| **Paper Slides** | XeLaTeX | Minimalist Layout | Beamer-based White-space Optimization |

---

## 📖 Technical Reference: LaTeX Compilers <a id="technical-reference"></a>

This suite prioritizes **XeLaTeX** for modern Unicode (UTF-8) handling and system-level font mapping.

| **Compiler** | **Logical Tier** | **Use Case** |
| --- | --- | --- |
| **XeLaTeX** | **The Modern Standard**. Native support for Unicode (UTF-8) and system fonts (e.g., Arial, Microsoft YaHei). | **Default choice**. Essential for CJK (Chinese/Japanese/Korean) and modern typography. |
| **pdfLaTeX** | **The Legacy Workhorse**. Extremely fast and stable, but limited to older font formats. | Standard English-only submissions with no special font requirements. |
| **LuaLaTeX** | **The Powerhouse**. Includes an embedded Lua engine for ultimate extensibility and complex layouts. | Advanced projects requiring dynamic scripting or extremely complex math. |
| **LaTeX** | **The Heritage Engine**. The original engine that outputs `.dvi` files instead of PDF. | Historical projects only; largely deprecated for modern workflows. |

> **Note**: The build scripts (`ltx-build.ps1`/`ltx-build.sh`) default to **XeLaTeX** to ensure cross-platform font consistency.
> Templates prefer Windows system fonts when available and automatically fall back to TeX Gyre, Latin Modern, or Noto CJK fonts in Debian/Ubuntu and Podman environments.

---

## 🛠 Maintenance & Troubleshooting <a id="maintenance"></a>

### Workspace Hygiene

The suite utilizes a strict `.gitignore` to filter out 20+ types of transient LaTeX debris. To keep your repository pristine:

#### 1. To purge existing tracked debris (Safety First)

If you have already committed auxiliary files, run this to remove them from the Git index without deleting your local files:

```bash
git rm -r --cached .
git add .
git commit -m "chore: apply strict gitignore hygiene"
```

#### 2. To hard-reset your workspace (Physical Cleanup)

To physically delete all files listed in `.gitignore` and restore a "pristine" source state:

```bash
# ⚠️ WARNING: This permanently deletes all ignored files (including generated PDFs)
git clean -fdX
```

> [!TIP]
> Regularly running git clean -fdX is recommended before major CI/CD deployments to ensure no stale auxiliary data interferes with the build engine.

---

## 🚀 CI/CD Integration <a id="cicd"></a>

LtxEngine validates the SDL tooling and every template on both Windows/MiKTeX and Linux/Podman/TeX Live. The two jobs run in parallel with platform-specific caches. Only the Podman build is treated as the canonical PDF source.

**Key Infrastructure Features:**

* **SDL verification:** Unit tests cover task isolation, concurrent writes, environment revalidation, and install provenance; both platform jobs also exercise SDL with real `kpsewhich` results.

* **Dual-platform verification:** Every template must compile successfully with Windows MiKTeX and Linux TeX Live.

* **Canonical output:** Only PDFs generated by the Podman/TeX Live job are uploaded and committed back to the repository. Windows PDFs are temporary verification output and are discarded with the runner.

* **Container isolation:** Builds do not depend on LaTeX packages installed on the runner host.

* **Reusable Podman image cache:** CI saves the completed apt/TeX Live image after its dependency smoke test. The cache key hashes Containerfile, installer.sh, and `scripts/**`, includes a version marker, and provides a platform-specific restore prefix. If the cached archive cannot be loaded, CI rebuilds the image.

* **Non-interactive execution:** apt uses non-interactive mode, MiKTeX disables user interaction and enables automatic package installation, and Windows CI skips SumatraPDF and all desktop GUI components. Linux template builds have an eight-minute limit; Windows setup and compilation steps have independent hard timeouts.

* **Artifact and repository output:** Podman-generated PDFs are uploaded as the `pdf-assets-apt-podman` artifact. After both platform jobs pass, pushes to `main` commit changed Podman PDFs through the dedicated `latex-devenv-pdf-bot` GitHub App; PRs and manually dispatched runs never write to the repository.

The first CI run still downloads and installs the complete TeX Live environment. Later runs load the cached image unless Containerfile, installer.sh, or the cache-generation marker changes. Template and build-script changes do not invalidate the environment cache because CI mounts only the host template directory at /workspace/template; the build script comes from the image. Linux/Podman and Windows/MiKTeX run as separate jobs in parallel because their toolchains and cache layouts are different.

The PDF update commit contains `[skip ci]` to prevent recursive workflow runs. Configure the App ID as the repository variable `PDF_BOT_APP_ID` and its private key as the `PDF_BOT_PRIVATE_KEY` Actions secret. The dedicated GitHub App must have repository-scoped `Contents: Read and write` permission and be the only automation actor allowed to bypass the `main` ruleset.

For token safety, both build jobs have read-only repository access and check out code without persisting credentials. The separate PDF commit job also keeps its default `GITHUB_TOKEN` read-only; it creates a repository-scoped, short-lived GitHub App installation token only for checkout and push, and never executes repository build scripts. Official GitHub Actions are pinned to verified full commit SHAs. Pull requests may restore trusted `main` caches but cannot publish new cache entries or push generated files.

The Windows job fetches only a verified Scoop installer commit and checks its exact SHA before execution. apt validates signed Ubuntu repository metadata, Scoop validates package hashes, and MiKTeX manages package metadata and checksums; the configured TUNA mirror uses HTTPS. The remaining external supply-chain boundary is the upstream Ubuntu, Scoop, MiKTeX, GitHub, and Docker Hub infrastructure; no long-lived repository token is exposed to either build job.

The Podman image cache is Linux-specific. The current Windows job uses a separate Scoop/MiKTeX cache containing the user Scoop root plus LOCALAPPDATA/MiKTeX and APPDATA/MiKTeX; it never restores the Linux image archive. Linux CI also performs a smoke test for the required TeX packages and the Noto, TeX Gyre, and Latin Modern font families before compiling templates.

---

## 📄 Metadata & License <a id="metadata"></a>

* **Author**: [@autentisitet](https://github.com/autentisitet)
* **Compiler**: XeLaTeX (Primary Engine)
* **Distribution**: MiKTeX (Windows) / TeX Live (Debian, Ubuntu, WSL and Podman)
* **Version**: 1.1.0
* **License**: [MIT](LICENSE)
