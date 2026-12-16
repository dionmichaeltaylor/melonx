# MeloNX 2.7 → 3.0 roadmap

Target device: iPad Air M2 (8 GB), played on a 4K TV over HDMI with an Xbox controller.
Main games: Breath of the Wild 1.9.0 (01007EF00011E000) and Age of Calamity (01002B00111A2000).

Rules for every item: one logical change per commit, its own toggle (off by default) and a
startup diagnostic line; with all new toggles off the IPA behaves like the base branch. Test on
device with the same scene, all toggles off then all on, relaunching for startup toggles.
"3.0" is the build where the proven toggles become defaults (with BOTW and AoC profiles).

## Status key

- **Done**: in a build.
- **In progress**: being built on the batch branch.
- **Planned**: agreed, not started.
- **Research**: needs a test before we commit to it.

## 1. Core 3.0 goals

| # | Item | Status |
|---|------|--------|
| 1 | Console Home as the main view (controller, sounds, Exit to Library) | Done (141, controller routing fix in 143) |
| 2 | Docked 1080p at a stable 30 fps: Fine Resolution Steps, adaptive resolution | Done (141); AoC holds 1.5x, BOTW limited by the GPU thread |
| 3 | TV Output 1080p (swapchain capped at 1080p on a 4K TV, TV upscales) | Done (143) |
| 4 | Profiling diagnostics switched off once to recover their overhead | Done (143) |
| 5 | GPU-thread binding rewrite: per-slot buffer lookup cache, rebuild only changed vertex buffers, skip texture handle reads that cannot have changed | In progress (finer timers in 143) |
| 6 | Own MoltenVK build: baseline (stock 1.4.0) in an IPA behind an "Own MoltenVK Build" toggle | In progress (CI workflow) |
| 7 | Graduate proven toggles to defaults, BOTW and AoC profiles | Planned (last step) |

## 2. Own MoltenVK (after the baseline matches stock on device)

| # | Item | Status |
|---|------|--------|
| 8 | Metal binary archive: compiled pipelines saved and reloaded in later sessions | Planned |
| 9 | Optimised build settings: full optimisation, internal logging and tracking compiled out | Planned |
| 10 | Leaner path for frequent buffer (uniform) changes | Planned |
| 11 | Memoryless tile attachments for transient depth/intermediate images | Research |
| 12 | Newer MoltenVK releases behind the toggle | Planned |

## 3. Emulator performance

| # | Item | Status |
|---|------|--------|
| 13 | BOTW blocking gen2 GC pauses (25-107 ms, `concurrent=False`): check the memory-load trigger and move them to background GC | Research |
| 14 | Async GPU readback (Lichii: about +17%) | Planned |
| 15 | Reuse per-frame render targets instead of recreating them | Planned |
| 16 | Heat-aware pacing: step resolution down at "Fair" before iOS throttles at "Serious" | Planned |
| 17 | Async shaders: skip a draw until its pipeline is ready (brief pop-in instead of a freeze) | Research |
| 18 | Hot-function JIT re-optimisation for guest CPU code | Research (large) |

## 4. Picture quality on the TV

| # | Item | Status |
|---|------|--------|
| 19 | TV picture profile: 1080p output, FSR or MetalFX, SMAA, anisotropic filtering when on a TV; back when unplugged | Planned |
| 20 | Automatic docked mode on the TV, handheld on the iPad screen | Planned |
| 21 | MetalFX frame interpolation (30 to 60 on the TV); needs motion data games do not provide | Research |

## 5. Console Home and everyday use

| # | Item | Status |
|---|------|--------|
| 22 | Per-game settings from Console Home with the controller | Planned |
| 23 | "Resume last game" as the first tile | Planned |
| 24 | Optimise while charging: prebuild pipelines for recent games while idle on Console Home and charging | Planned |
| 25 | Safe mode after a crash: if a game crashes twice, offer a relaunch with experimental toggles off | Planned |

## 6. Build and testing

| # | Item | Status |
|---|------|--------|
| 26 | Cache the .NET build between CI runs | Planned |
| 27 | Opt-in switch for the paid faster runner (`xcode-27-xlarge`), off by default | Planned |
| 28 | Log comparison page: drop in a toggles-off and a toggles-on log, get fps, frame intervals, GC and GPU-thread numbers side by side | Planned |

## 7. Big swings (research before committing)

| # | Item | Status |
|---|------|--------|
| 29 | Native Metal backend: port the experimental Ryujinx Metal renderer so graphics skip the Vulkan to MoltenVK translation entirely. Very large; the upstream renderer was incomplete | Research (very large) |
| 30 | Backport GPU and CPU fixes from current upstream Ryujinx forks that the pinned MeloNX source does not have | Research |

## Suggested order

1. GPU-thread rewrite (5).
2. MoltenVK baseline (6), then the binary archive (8) and optimised build (9).
3. GC pause investigation (13).
4. TV picture profile and automatic docked mode (19, 20).
5. Async readback and render-target reuse (14, 15).
6. Graduate toggles into 3.0 defaults (7).

Everything else lands along the way, each behind its own toggle.
