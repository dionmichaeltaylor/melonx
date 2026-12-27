# Console Home M2 follow-up (isolated review branch)

Based on experimental Build 156 `68b8f606` and pinned upstream `55bfd69b`. The IPA workflow applies `patch_melonx_2_7_diagnostics.py` first and this follow-up second; edits to this fork's root `src` tree are not the IPA build path.

## Scope
- Sole stopped/crashed console shell on the iPad and TV. All original library actions remain through native utility sheets: import/Open Game, reload, folders (global Settings), profiles, firmware/applications, search, per-title info/options, controller layout, update/DLC/mod managers, every original save-directory type, shader clear, and explicit game-file deletion confirmation. Original library layout selectors are removed because they would no longer change anything. Global native settings are retained.
- Selecting a game tile or controller confirm shows a short original animated cartridge entering a stylized console. The selected game's local icon is used, not bundled third-party art; a brief synthetic mechanical/air noise is original, not a game recording or music. Game Options allows an optional authorized local ambience clip (8 MB, 30 seconds maximum) stored privately per title; remove it without touching the original file. No clips are fetched or bundled. Home volume is independently adjustable. Home sound setting remains effective. A skips and B cancels from controller; touchscreen Skip/Cancel is available; Reduced Motion shortens the sequence. Shared launch state prevents per-screen double launch.
- Clear Shader Cache removes only per-title cache/shader, refuses active emulation and ambiguous redirected paths. CPU translation cache, Vulkan snapshots and saves remain untouched. No global storage migration.
- First per-title Options edit starts from current global settings. Legacy saved overrides remain unchanged. The repaired backend-threading picker stores a new explicit choice; default On preserves the previous effective runtime behavior, with Auto/Off opt-in.

## Validation
1. Verify exact pinned upstream; run the original patch script.
2. Run `python3 scripts/patch_melonx_console_home.py --source source` (it aborts on missing/changed generated source anchors).
3. Run `python3 scripts/test_melonx_console_home_patch.py`.
4. Run the existing iOS build and touch regression workflow with exact patch and compiler artifacts. Validate device ARM64, signing/entitlements via user-authorized provisioning. CI success is not a real-device compatibility result.

## iPad/TV acceptance checklist (required)
- Verify clean cold launch and resume, JIT/entitlement/setup/crash recovery, back to Home on exit and TV attach/remove. Only one library launcher is visible.
- Import/add/open a legal local game; external ROM folder and sort via Settings; check profile manager, firmware state and Mii Maker where configured.
- From carousel, All Games grid, and Library Tools, open each game manager including info, per-title settings, controller layout, update/DLC/mods, saves. Verify settings save and native menu/dismiss behavior. Test controller D-pad, A/B, Guide and grid header Game Options, and touch long press. Native manager internals retain existing touch interaction; do not assume every manager is fully controller-operable without device testing.
- Start a title via touch and controller; verify selected icon, one launch, Skip and Cancel, background/HDMI switch during animation, reduced motion, sound disabled, silent mode, no sound after launch. Test both iPad/TV focus and launch while the other display stays active.
- In a synthetic test title, place distinct shader/CPU/save sentinel files; clear shaders with game stopped and confirm only shader child removed. Test path refusal, all-title action, errors and running-game refusal.
- Compare baseline before/after on identical device settings, toggles off except existing defaults; retain current settings and saves. No speculative GPU/CPU cache tuning. Actual gameplay, JIT, controller, HDMI, and audio require physical iPad verification.
