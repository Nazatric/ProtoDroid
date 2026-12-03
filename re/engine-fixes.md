# Built-in engine fixes

This describes the small set of native fixes retained after removing the in-app mod platform. These are ordinary ProtoDroid runtime policies, not user-loadable scripts, overlays, or plugins. They are opt-in and independent of imported game files.

## Runtime policies

- `remove_tick_rate_limit` defaults to `0`. When enabled, it suppresses only the identified branch in generated `part_0089.c`. The generated branch calls `EngineFixRemoveTickRateLimit()`; the native host reads the setting, while the in-process x86 bridge returns `0`. `tools/patch_engine_fixes.py` requires one exact original branch or one already-patched branch and is idempotent. Do not replace it with a guessed address or a broad timing hook.
- `unlock_dev_menu` defaults to `0`. `EngineFixesInitialize()` runs after the engine image is loaded and before `DllMain`. It writes `RAD_RELEASE` only for image size `0x01424000`, RVA `0x00e0f3ac`, exact `RAD_FINAL` bytes, and the expected NUL padding. Any mismatch leaves the image unchanged.
- `vram_report_mb` defaults to `0`. A positive value sets DXVK's `d3d9.maxAvailableMemory` report cap after clamping to 128–16384 MiB. It changes a reported value, not physical memory.

The launcher exposes these at **Settings → Engine fixes**. All three are Off/default unless explicitly selected. Changes apply on the next Play. The removed `fov_offset`, `shadow_map_resolution`, `fix_button_tap_tick_rate`, `prefer_loose_files`, and `dump_textures` policies are not implemented by the current runtime.

## Validation

- `src/native/tests/engine_fix_policy_test.cpp` checks the developer-menu patch's accepted image and rejection conditions under UBSan.
- `tools/test_engine_fixes.py` checks the generated tick-gate patch, its idempotence/fail-closed behavior, and its C/C++/launcher wiring. Pass `--generated-dir build/recomp/native` after applying the patch to verify the actual generated source.
- The Android native Makefile links `engine_fixes.cpp` directly and has no mod loader, hook backend, or scripting runtime dependency.

Host and CI tests do not verify the in-game developer menu or any device-specific performance effect. Do not infer physical memory from `vram_report_mb` or a frame-rate benefit from removing one simulation wait.
