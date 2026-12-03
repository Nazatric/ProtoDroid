#!/usr/bin/env python3
"""Regression checks for the guarded built-in engine fixes and generated tick-gate patch."""
from pathlib import Path
import argparse
import importlib.util
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PATCHER_PATH = ROOT / "tools/patch_engine_fixes.py"
spec = importlib.util.spec_from_file_location("patch_engine_fixes", PATCHER_PATH)
patcher = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(patcher)


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def test_generated_patch() -> None:
    with tempfile.TemporaryDirectory(prefix="engine-fix-patch-test-") as directory:
        root = Path(directory)
        target = root / "part_0089.c"
        target.write_text("before\n" + patcher.OLD + "\nafter\n", encoding="utf-8")
        patcher.apply(root)
        patched = target.read_text(encoding="utf-8")
        check(patched.count(patcher.NEW) == 1 and patcher.OLD not in patched,
              "the exact tick gate was not replaced")
        patcher.apply(root)
        check(target.read_text(encoding="utf-8") == patched, "applying the generated patch twice changed the file")

        # The v0.15 Pages fallback was emitted with the old helper name. Upgrade only its exact gate.
        legacy = "before\n" + patcher.LEGACY + "\nafter\n"
        target.write_text(legacy, encoding="utf-8")
        patcher.apply(root)
        upgraded = target.read_text(encoding="utf-8")
        check(upgraded.count(patcher.NEW) == 1 and patcher.LEGACY not in upgraded,
              "the legacy generated gate was not migrated to the built-in callback")
        patcher.apply(root)
        check(target.read_text(encoding="utf-8") == upgraded, "reapplying the migrated policy changed the file")

        duplicate = patcher.OLD + "\n" + patcher.OLD
        target.write_text(duplicate, encoding="utf-8")
        try:
            patcher.apply(root)
        except SystemExit:
            pass
        else:
            raise AssertionError("ambiguous generated source was accepted")
        check(target.read_text(encoding="utf-8") == duplicate, "failed patch changed ambiguous generated source")

        duplicate_legacy = patcher.LEGACY + "\n" + patcher.LEGACY
        target.write_text(duplicate_legacy, encoding="utf-8")
        try:
            patcher.apply(root)
        except SystemExit:
            pass
        else:
            raise AssertionError("ambiguous legacy generated source was accepted")
        check(target.read_text(encoding="utf-8") == duplicate_legacy,
              "failed legacy patch changed ambiguous generated source")

        target.unlink()
        try:
            patcher.apply(root)
        except SystemExit:
            pass
        else:
            raise AssertionError("missing generated source was accepted")


def test_runtime_wiring() -> None:
    runtime = (ROOT / "src/native/runtime.cpp").read_text(encoding="utf-8")
    runtime_header = (ROOT / "src/recomp/runtime.h").read_text(encoding="utf-8")
    bridge = (ROOT / "src/recomp/bridge_x86.cpp").read_text(encoding="utf-8")
    main = (ROOT / "src/native/main.cpp").read_text(encoding="utf-8")
    makefile = (ROOT / "src/native/Makefile").read_text(encoding="utf-8")
    settings = (ROOT / "android/java/com/protodroid/GameSettings.java").read_text(encoding="utf-8")
    ini = (ROOT / "android/protodroid.ini.example").read_text(encoding="utf-8")

    check('SettingInt("remove_tick_rate_limit", 0)' in runtime,
          "the simulation tick-limit setting must default Off")
    check("return enabled != 0;" in runtime, "the generated tick gate does not follow the saved setting")
    check("int EngineFixRemoveTickRateLimit(void);" in runtime_header,
          "the generated source callback is missing its C-compatible declaration")
    check('EngineFixRemoveTickRateLimit(void) { return 0; }' in bridge,
          "the in-process x86 bridge must preserve the original tick gate")
    load = main.index("const bool loaded = LoadImage")
    fix = main.index("EngineFixesInitialize();", load)
    dll_main = main.index('GuestCall(g_engine.entry', fix)
    check(load < fix < dll_main, "guarded engine patches must run after image load and before DllMain")
    check("engine_fixes.cpp" in makefile, "the built-in engine-fix implementation is not linked")
    check(not any(name in makefile for name in ("mod_", "Dobby", "LUA_SRCS")),
          "the native Makefile still links removed mod-platform dependencies")

    for key in ("remove_tick_rate_limit", "unlock_dev_menu", "vram_report_mb"):
        check(f'"{key}"' in settings, f"launcher is missing the {key} engine-fix setting")
        check(f"#{key} =" in ini, f"example INI is missing the documented {key} setting")
    for removed in ("fov_offset", "shadow_map_resolution", "fix_button_tap_tick_rate",
                    "prefer_loose_files", "dump_textures"):
        check(removed not in settings, f"removed engine/mod policy {removed} remains in the launcher")

    policy = (ROOT / "src/native/engine_fix_policy.h").read_text(encoding="utf-8")
    engine_fixes = (ROOT / "src/native/engine_fixes.cpp").read_text(encoding="utf-8")
    check("0x01424000" in policy and "0x00e0f3ac" in policy,
          "developer-menu patch no longer checks the supported image size and RVA")
    check('"RAD_FINAL"' in policy and '"RAD_RELEASE"' in policy,
          "developer-menu patch signature or replacement changed")
    check('SettingInt("unlock_dev_menu", 0)' in engine_fixes,
          "the developer-menu patch must default Off")
    check("PatchDeveloperMenuBuildType" in engine_fixes,
          "the launcher developer-menu option is not routed through the guarded policy")
    check('SettingInt("vram_report_mb", 0)' in main,
          "the DXVK report cap must default to its engine value")
    check("vram_report_mb < 128 ? 128 : vram_report_mb > 16384 ? 16384 : vram_report_mb" in main,
          "the reported-memory cap is outside its documented safe range")
    check('d3d9.maxAvailableMemory = ' in main and "not a physical VRAM measurement" in main,
          "the VRAM option must alter the DXVK report only")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--generated-dir", type=Path,
                        help="also verify the patched part_0089.c after applying the build-time patch")
    args = parser.parse_args()

    test_generated_patch()
    test_runtime_wiring()
    if args.generated_dir is not None:
        target = args.generated_dir / "part_0089.c"
        check(target.is_file(), f"generated engine source is missing: {target}")
        text = target.read_text(encoding="utf-8")
        check(text.count(patcher.NEW) == 1 and patcher.OLD not in text,
              "generated tick gate is not patched exactly once")
    print("Built-in engine-fix and generated tick-gate policy checks passed")


if __name__ == "__main__":
    main()
