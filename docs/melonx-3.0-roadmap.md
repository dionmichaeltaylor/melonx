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
| 5 | GPU-thread binding rewrite: per-slot buffer lookup cache, rebuild only changed vertex buffers, skip texture handle reads that cannot have changed | In progress: Skip Unchanged Buffer Binds (147) skips 30-50k binds/s but uniform cost barely fell; Per-Slot Uniform Rebinds (148) binds only the slots that changed |
| 6 | Own MoltenVK build (1.4.0, -O3, host-allocation buffer fix) packaged as a separate test IPA | Done (146-147): BOTW plays at about 29.2 fps with no MoltenVK errors |
| 7 | Graduate proven toggles to defaults, BOTW and AoC profiles | Planned (last step) |

## 2. Own MoltenVK (after the baseline matches stock on device)

| # | Item | Status |
|---|------|--------|
| 8 | Metal binary archive: compiled pipelines saved and reloaded in later sessions | Reworked again (150): lookups use Metal's blocking call on a helper queue, after three AoC launches with the 149 archive ended right after it loaded. Reworked (149): AoC froze with the 147 archive (it loaded BOTW's shared archive for 18-52 s and blocked compiles). Now one archive per game, loaded in the background, 500 ms lookup limit, additions only while the game is not compiling, off for the session on compiler errors. Earlier (147): an iOS save failure lost the 103 MB archive and demand compiles still stalled |
| 9 | Optimised build settings: full optimisation, internal logging and tracking compiled out | Partly done (147): -O3; LTO breaks the xcframework packaging |
| 10 | Leaner path for frequent buffer (uniform) changes | Planned |
| 11 | Memoryless tile attachments and don't-care stores for transient depth/intermediate images. Logs show 23-37 render passes per frame in BOTW; measure with Fewer GPU Submits (36) first | Research |
| 12 | Newer MoltenVK releases | Testing (150): the Own MoltenVK IPA is now MoltenVK 1.4.2 (new descriptor tracking, argument-buffer, texture-cache and primitive-restart fixes). The host-allocation patch is dropped (1.4.2 has it). Live Resource Checks toggle as the fallback if 1.4.2's stricter descriptor tracking misbehaves |

## 3. Emulator performance

| # | Item | Status |
|---|------|--------|
| 13 | BOTW blocking gen2 GC pauses (25-107 ms, `concurrent=False`): check the memory-load trigger and move them to background GC | Research |
| 14 | Async GPU readback (Lichii: about +17%) | Planned |
| 15 | Reuse per-frame render targets instead of recreating them | Planned |
| 16 | Heat-aware pacing: Sustained Resolution stops rises at Fair, caps the session 2 steps below the level that reached Serious and steps down gradually (no 2.0x to 1.0x drop) | Built in 148, toggle off (`MELONX_SUSTAINED_RESOLUTION`) |
| 17 | Async shaders: skip a draw until its pipeline is ready (brief pop-in instead of a freeze) | Research |
| 18 | Hot-function JIT re-optimisation for guest CPU code. See the JIT notes below: measure call overhead first, then inline small hot functions | Research (large) |
| 31 | Fast Yield: skip guest yields that cannot switch threads. Measured in build 145: BOTW makes no plain yields in gameplay (about 3,400 timed sleeps per second instead), so it has no effect there; check AoC | Built, toggle off (`MELONX_FAST_YIELD`) |
| 32 | Per-Slot Uniform Rebinds: when a draw changes some uniform buffer slots, bind only those; shader changes, compute work and buffer-cache changes still rebind everything | Built in 148, toggle off (`MELONX_PER_SLOT_UNIFORMS`) |
| 33 | Headroom Diagnostics: busy-wait ms per site, memory-tracking faults, audio DSP time, GPU submits and barriers, frame-interval spread, every 5 s | Built in 148, toggle off (`MELONX_HEADROOM_DIAG`) |
| 34 | Sleep While Waiting: GPU query, resource and program waits spin 0.1 ms then sleep in 0.05 ms steps; the vsync loop sleeps instead of spinning its last 2 ms. (The kernel timer already sleeps on iOS) | Built in 148, toggle off (`MELONX_SLEEP_WAITS`) |
| 35 | Background Threads on Efficiency Cores: log writer, shader-cache writer and PPTC writer at utility QoS. Game threads were already user-interactive (Game Thread QoS); compile threads stay put | Built in 148, toggle off (`MELONX_BACKGROUND_QOS`) |
| 36 | Fewer GPU Submits: submit on render-target change after 4 ms instead of 1 ms (BOTW: about 20 command buffers per frame) | Built in 148, toggle off (`MELONX_FEWER_SUBMITS`) |
| 37 | Checked, nothing to build: BC textures are already decoded by the GPU (MeloNX asks Metal; no software-decoding line in the logs); anisotropic filtering is on auto; GC tuning already exists as Larger GC Nursery, Relaxed GC Memory and Low-Latency GC | Done |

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

## JIT notes (item 18)

**What runs today.** On iOS with the Host memory modes, MeloNX uses LightningJit, not ARMeilleure (`ArmProcessContextFactory.cs:72`). LightningJit is a single-tier ARM64-to-ARM64 rewriter: it copies most guest instructions unchanged, remaps registers, and rewrites only memory accesses, branches, calls and system instructions. It never recompiles a function, so ARMeilleure's "rejit after 100 calls" tier does not exist on this path.

**Where it is already cheap.**
- Memory access (Host Unsafe, the default): one extra `ADD` per access, with offsets folded in. No bounds check to remove.
- Loops: a 4-instruction interrupt check at each loop end (`WriteSyncPoint`), which is cheap.

**Where the cost is: guest function calls.** Each `BL`/`BLR` between guest functions does the following:
1. The caller stores the guest registers it changed to the context in memory.
2. It spills its host registers.
3. It loads the target from the function table (an inline two-level lookup for indirect calls).
4. It calls the target, then checks that the call returned to the expected address.
5. On return, it reloads its spills and the guest registers it needs next.

The callee also loads its registers from the context in its prologue and stores them back before it returns. A native call is about 2 instructions; here it is roughly 20-60 instructions plus memory traffic, depending on how many registers are live.

**What a second tier could do.**
- Inline small leaf functions: no calls, no loops, at most about 64 instructions, ending in `RET` with `X30` untouched. Set `X30` to the return address, as the guest expects, and turn the `RET` into a branch back. This removes all of the call overhead for getters and math helpers.
- Recompile hot functions in the background and swap the function-table entry, keeping the old code alive for threads still running it.
- Smaller wins: link constant-target calls directly, and skip the context reload for registers the inlined callee does not write.

**Why it is not first.** The BOTW guest CPU profile (Dec 5 logs) shows guest threads well below a full core: MainThread 18-30%, each Worker 13-22%. Their wall time is mostly waiting (`WaitProcessWideKey`). The frame rate is limited by the GPU thread and heat, not by guest code speed. A faster guest mostly means less heat, which still matters because heat roughly doubles GPU-thread costs.

**Plan.**
1. Measure: add a JIT call counter diagnostic (guest calls per second per thread; only emitted when the diagnostic is on). If calls times about 30 instructions comes to under 10% of guest CPU, stop here.
2. Prototype "Inline Small Functions" at first compile, behind a toggle, with no tiering. It is simpler, and JIT Warm Start already pre-translates functions at boot.
3. Add tiering (hit counters and a background recompile) only if inlining everything at first compile costs too much compile time or code memory.

**Yields, corrected:** the old profile's 100-130k `SleepThread` figure was a running total, not a per-second rate. Fast Yield's counters (build 145) show BOTW makes no plain yields during gameplay, only about 3,400 timed sleeps per second, so Fast Yield (item 31) has nothing to skip there.

## Suggested order

1. Compare the Own MoltenVK IPA, 1.4.0 (149) against 1.4.2 (150), toggles off, Headroom Diagnostics on (12). Then the archive on 1.4.2, AoC twice (8).
2. Render-pass restart counter and fix in our MoltenVK build, written against 1.4.2 (11).
3. GC pause investigation (13).
4. TV picture profile and automatic docked mode (19, 20).
5. Async readback and render-target reuse (14, 15).
6. Graduate toggles into 3.0 defaults (7).

Tip from the build 147 logs: Render Thread Spin Wait was on. It keeps the render thread spinning while the iPad is Nominal or Fair, which is heat. Try it off along with Sleep While Waiting.

Everything else lands along the way, each behind its own toggle.
