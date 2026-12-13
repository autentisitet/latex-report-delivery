# latex-report-delivery

[English](README.md) | [简体中文](README_zh.md)

[![CI/CD Status](https://github.com/autentisitet/latex-report-delivery/actions/workflows/ltx-ci.yml/badge.svg?branch=main)](https://github.com/autentisitet/latex-report-delivery/actions/workflows/ltx-ci.yml)
[![GitHub release](https://img.shields.io/github/v/release/autentisitet/latex-report-delivery?include_prereleases)](https://github.com/autentisitet/latex-report-delivery/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Debian%2FUbuntu%20%7C%20Podman-blue)](https://github.com/autentisitet/latex-report-delivery)
[![LaTeX](https://img.shields.io/badge/LaTeX-XeLaTeX-green)](https://tug.org/xetex/)
[![Version](https://img.shields.io/badge/version-1.3.0-blue.svg)](https://github.com/autentisitet/latex-report-delivery)

**Reproducible cross-platform LaTeX PDF delivery, with report-writing skills and routing evals.**

The system combines Windows MiKTeX and Debian/Ubuntu TeX Live setup, task-scoped dependency auditing, differentiated report-writing skills, Podman-based CI, and deterministic XeLaTeX builds. It also ships a fixed 60/40 routing eval dataset and a model-backed activation harness for the three report skills.

## 📖 Table of Contents

* [✅ Prerequisite & Notices](#prerequisites)
* [⚖️ Why not Overleaf?](#vs-overleaf)
* [🚀 Quick Start & Deployment](#setup-guide)
* [⚙️ Installer Configuration](#installer-config)
* [🔧 The Enhanced Build Engine](#build-engine)
* [📚 Skill Dependency Ledger](#skill-dependency-ledger)
* [🧹 Maintenance & Troubleshooting](#maintenance)
* [🤖 CI/CD Integration](#cicd)
* [📜 Metadata & License](#metadata)

---

## ✅ Prerequisite & Notices <a id="prerequisites"></a>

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

## ⚖️ Why not Overleaf? <a id="vs-overleaf"></a>

Overleaf (browser and desktop clients) is convenient for quick collaboration, but this repo solves a different job: reproducible, offline, auditable delivery.

| Dimension | This repo | Overleaf |
| --- | --- | --- |
| Compile environment | Local MiKTeX / TeX Live; CI reuses the same Podman image | Managed TeX Live; package/version availability is largely platform-controlled |
| Offline use | Local compile path works without the platform | Browser/desktop clients rely on the platform for sync and compile |
| Reproducibility | Same apt package list locally and in CI | Compile output can vary with the platform's TeX Live version |
| Dependency audit | SDL records and re-verifies packages per task | Package resolution is less transparent to the user |
| Skills / templates | Ships three report-writing skills (capstone / research / funding) plus ready `.tex` templates | General template library, oriented toward collaboration |
| Quotas | Local builds have no platform compile timeout or project cap | Platform limits depend on the plan |
| Git/CI | Native git, PR checks, PDF artifacts | Git integration varies by plan |

This is a high-level comparison for choosing a workflow; exact Overleaf features depend on the
plan. The repo is not a drop-in replacement for Overleaf's real-time multi-user editing, and it
is strongest where reproducibility, offline work, and auditability matter.

---

## 🚀 Quick Start & Deployment <a id="setup-guide"></a>

### 1. Environment Bootstrapping

**Ad-hoc Execution (Standalone)**
Suitable for rapid environment setup without local repository persistence.

* Windows (PowerShell Admin):

```Powershell
# Download the pinned revision, then inspect it before execution.
Invoke-WebRequest https://raw.githubusercontent.com/autentisitet/latex-report-delivery/main/installer.ps1 -OutFile installer.ps1
Get-Content .\installer.ps1
.\installer.ps1

# For users in China (enables the TUNA mirror)
.\installer.ps1 -Mirror
```

* Debian / Ubuntu / WSL (Bash):

```Bash
# Download the pinned revision, then inspect it before execution.
curl --fail --location --output installer.sh \
  https://raw.githubusercontent.com/autentisitet/latex-report-delivery/main/installer.sh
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
git clone https://github.com/autentisitet/latex-report-delivery.git
cd latex-report-delivery
powershell -ExecutionPolicy Bypass -File .\installer.ps1
```

* Debian / Ubuntu / WSL (Bash):

```Bash
git clone https://github.com/autentisitet/latex-report-delivery.git
cd latex-report-delivery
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
podman build -t latex-report-delivery:apt -f Containerfile .
podman run --rm -it --mount type=bind,source="$PWD/template",target=/workspace/template --workdir /workspace latex-report-delivery:apt bash -lc "bash ./ltx-build.sh template/lab-report-template/main.tex --clean"
```

Windows PowerShell:

```powershell
podman build -t latex-report-delivery:apt -f Containerfile .
podman run --rm -it --mount type=bind,source="$($PWD.Path)\template",target=/workspace/template --workdir /workspace latex-report-delivery:apt bash -lc "bash ./ltx-build.sh template/lab-report-template/main.tex --clean"
```

Remove a standalone container or image:

```bash
podman ps -a
podman rm -f <container-name-or-id>
podman image rm latex-report-delivery:apt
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
cd latex-report-delivery
powershell -ExecutionPolicy Bypass -File .\ltx-build.ps1 -Template ".\template\lab-report-template\main.tex" -Clean
```

* Debian / Ubuntu / WSL

```bash
cd latex-report-delivery
chmod +x ltx-build.sh
./ltx-build.sh "./template/lab-report-template/main.tex" --clean
```

---

## ⚙️ Installer Configuration <a id="installer-config"></a>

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

## 🔧 The Enhanced Build Engine <a id="build-engine"></a>

`ltx-build` is an automated state machine that orchestrates the LaTeX compilation lifecycle.

| Template | Engine | Optimization Focus | Core Component |
| --- | --- | --- | --- |
| **Lab Report** | XeLaTeX | Structural Logic | `report-style.sty` (tcolorbox) |
| **PPT Modern** | XeLaTeX | Vector Graphics | TikZ Overlay Headers |
| **Paper Slides** | XeLaTeX | Minimalist Layout | Beamer-based White-space Optimization |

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

## 📚 Skill Dependency Ledger <a id="skill-dependency-ledger"></a>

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

SDL is tested at three levels:

| Level | Method | Coverage |
| --- | --- | --- |
| Unit | function-level | task isolation, concurrent writes, revalidation, install provenance |
| CLI end-to-end | separate process + fake `kpsewhich` | two tasks sharing one `main.tex` stay independent |
| Integration | real `kpsewhich` (Linux TeX Live / Windows MiKTeX CI) | changed packages override a stale ledger |

`evals/train_queries.json` + `evals/validation_queries.json` (fixed 60/40 split):

- **8 positive + 8 negative** queries per skill; categories direct / indirect / embedded / boundary
- CI validates schema, label coverage, split ratio, and skill references offline
- Prevents fixture loss only, not an automated score; real routing/behavior needs a separate Codex eval runner

On Windows, the installer uses the `python` manifest from Scoop's official Main bucket (`scoop install python`); that manifest exports both `python` and `python3` shims. Linux and Podman install `python3` through apt.

### Routing evaluation (deepseek-v4-flash, low reasoning)

This is a single cold-start snapshot over the fixed 60/40 split: 48 queries × 3 runs = 144
ephemeral Codex sessions (full evals are expensive — roughly 5.3M tokens — so an iterative
tuning pass was intentionally skipped). It measures whether a skill entrypoint was read,
not output quality; the run was not iterated or tuned.

**Confusion counts** (positive means the target skill should be read):

| Count | Train | Validation | Combined |
| --- | ---: | ---: | ---: |
| Trials | 90 | 54 | 144 |
| TP | 45 | 24 | 69 |
| FN | 0 | 3 | 3 |
| FP | 6 | 2 | 8 |
| TN | 33 | 23 | 56 |
| Inconclusive | 6 | 2 | 8 |

**Routing rates** (inconclusive trials are excluded from these denominators):

| Metric | Train | Validation | Combined |
| --- | ---: | ---: | ---: |
| Precision | 0.8824 | 0.9231 | 0.8961 |
| Recall | 1.0000 | 0.8889 | 0.9583 |
| F1 | 0.9375 | 0.9057 | 0.9262 |
| Accuracy | 0.9286 | 0.9038 | 0.9191 |
| FPR | 0.1538 | 0.0800 | 0.1250 |
| FNR | 0.0000 | 0.1111 | 0.0417 |
| Specificity | 0.8462 | 0.9200 | 0.8750 |
| Inconclusive rate | 0.0667 | 0.0370 | 0.0556 |

**Visualizations:**

![Routing confusion matrix](assets/evals/routing-confusion.png)

<details>
<summary>How to read: confusion matrix</summary>

Rows are the expectation (positive = the skill should be read, negative = it should not) and columns are the observation (loaded / not loaded / inconclusive). The good cells are TP=69 (top-left) and TN=56 (bottom-middle); FP=8 (bottom-left) are negative cases that wrongly triggered a skill, and FN=3 (top-middle) are positive cases that were missed. The main problem here is the 8 false activations — fix boundary/embedded negative cases in the descriptions first.
</details>

![Per-skill precision and recall](assets/evals/routing-per-skill.png)

<details>
<summary>How to read: per-skill P/R</summary>

Precision means "when it fires, it fires correctly"; recall means "everything that should fire did fire". Both bars near 1.0 is the clean case. Here recall is 0.96 everywhere (hardly misses anything), but research and startup have precision 0.85 — unrelated near-miss queries pulled them in. When tuning those two skills, look at the boundary negatives.
</details>

![Per-skill missed and false activations](assets/evals/routing-per-skill-errors.png)

<details>
<summary>How to read: missed vs false activations</summary>

This splits P/R into two error types: orange FNR = should-have-fired-but-didn't, blue FPR = fired-but-shouldn't. A longer blue bar means the skill gets dragged in by unrelated requests. Capstone is clean; research and startup each show about 0.15 FPR, which is the same signal as their lower precision.
</details>

![Per-skill precision, recall, and F1 radar](assets/evals/routing-radar.png)

<details>
<summary>How to read: radar</summary>

Three radars, one per metric; the three skills are the axes, and closer to the outer ring is better. A spoke that pulls inward marks the weakest skill on that metric. The precision radar shows research/startup pulling slightly inward, matching the findings above.
</details>

![Train vs validation metric comparison](assets/evals/routing-trend.png)

<details>
<summary>How to read: train / validation</summary>

Each metric shows a train point and a validation point. The closer they are, the more stable the result — a large gap would mean overfitting to train. All four metrics nearly overlap here, so this snapshot is trustworthy. Re-check this chart after any description tuning.
</details>

![Query trigger-rate stability](assets/evals/routing-trigger-rate.png)

<details>
<summary>How to read: trigger-rate stability</summary>

Each query ran 3 times; the x-axis is how often the target skill was read across those runs. Ideal: should-trigger queries all at 1.0, should-not-trigger all at 0. Queries landing in the middle (0.33 / 0.67) are unstable across runs and are the best candidates to review.
</details>

![Inconclusive trials by reason](assets/evals/routing-inconclusive.png)

<details>
<summary>How to read: inconclusive</summary>

This is infrastructure noise, not routing quality: timeout / process failure / output cap left those sessions without usable evidence, so they are excluded from the P/R/F1 denominators. Eight trials here (4 timeout + 4 other, 5.6%) is acceptable; a high rate means fix the eval environment, not the skills.
</details>

---

## 🧹 Maintenance & Troubleshooting <a id="maintenance"></a>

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

## 🤖 CI/CD Integration <a id="cicd"></a>

LtxEngine validates the SDL tooling and every template on both Windows/MiKTeX and Linux/Podman/TeX Live. The two jobs run in parallel with platform-specific caches. Only the Podman build is treated as the canonical PDF source.

**Key Infrastructure Features:**

* **SDL verification:** Unit tests cover task isolation, concurrent writes, environment revalidation, and install provenance; both platform jobs also exercise SDL with real `kpsewhich` results.

* **Dual-platform verification:** Every template must compile successfully with Windows MiKTeX and Linux TeX Live.

* **Canonical output:** Only PDFs generated by the Podman/TeX Live job are uploaded as build artifacts. Windows PDFs are temporary verification output and are discarded with the runner.

* **Container isolation:** Builds do not depend on LaTeX packages installed on the runner host.

* **Reusable Podman image cache:** saves the completed apt/TeX Live image after its dependency smoke test; see the cache table below.

* **Non-interactive execution:** apt uses non-interactive mode, MiKTeX disables user interaction and enables automatic package installation only in CI (local installs leave MiKTeX global behavior untouched; opt in locally with `-AutoInstall`), and Windows CI skips SumatraPDF and all desktop GUI components. Linux template builds have an eight-minute limit; Windows setup and compilation steps have independent hard timeouts.

* **Artifact output:** Podman-generated PDFs are uploaded as the `pdf-assets-apt-podman` artifact. CI never commits generated PDFs back to the repository; no automation actor needs write access to `main`.

The two platforms use separate caches that cannot be shared:

| | Linux/Podman | Windows |
| --- | --- | --- |
| Cache key | Containerfile + installer.sh + `scripts/**` + generation marker | installer.ps1 hash + generation marker |
| Content | apt/TeX Live Podman image | user-level Scoop + MiKTeX (Local/Roaming) |
| Invalidated by | base image / apt packages / generation bump | installer.ps1 / generation bump |
| Fallback | per-runner prefix; rebuilds if the archive fails to load | per-runner prefix |

- The first CI run downloads the full TeX Live image; later runs restore the cache.
- Template / README / build-script changes do not re-download TeX Live: CI mounts only `template/` and takes the build script from the image.
- MiKTeX preinstalls the top-level packages the templates use; JIT auto-install covers indirect and future dependencies.

For token safety, both build jobs have read-only repository access and check out code without persisting credentials. Official GitHub Actions are pinned to verified full commit SHAs. Pull requests may restore trusted `main` caches but cannot publish new cache entries or push generated files.

The Windows job fetches only a verified Scoop installer commit and checks its exact SHA before execution. apt validates signed Ubuntu repository metadata, Scoop validates package hashes, and MiKTeX manages package metadata and checksums; the configured TUNA mirror uses HTTPS. The remaining external supply-chain boundary is the upstream Ubuntu, Scoop, MiKTeX, GitHub, and Docker Hub infrastructure; no long-lived repository token is exposed to either build job.

The Podman image cache is Linux-specific. The current Windows job uses a separate Scoop/MiKTeX cache containing the user Scoop root plus LOCALAPPDATA/MiKTeX and APPDATA/MiKTeX; it never restores the Linux image archive. Linux CI also performs a smoke test for the required TeX packages and the Noto, TeX Gyre, and Latin Modern font families before compiling templates.

---

## 📜 Metadata & License <a id="metadata"></a>

* **Author**: [@autentisitet](https://github.com/autentisitet)
* **Compiler**: XeLaTeX (Primary Engine)
* **Distribution**: MiKTeX (Windows) / TeX Live (Debian, Ubuntu, WSL and Podman)
* **Version**: 1.3.0
* **License**: [MIT](LICENSE)
