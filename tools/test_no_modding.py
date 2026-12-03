#!/usr/bin/env python3
"""Guard against accidentally restoring the removed optional mod platform or its dependencies."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def source(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


removed_paths = (
    "modding",
    "third_party/lua-5.4.8",
    "android/assets/licenses/Dobby.txt",
    "android/java/com/protodroid/ModManager.java",
    "android/java/com/protodroid/ModManifest.java",
    "android/java/com/protodroid/ModConfig.java",
    "android/java/com/protodroid/ModConfigActivity.java",
    "android/java/com/protodroid/ModsActivity.java",
    "android/java/com/protodroid/ModsView.java",
    "android/tests/com/protodroid/ModPlatformTest.java",
    "android/patches/dobby-android.patch",
    "src/native/mod_feature_policy.h",
    "src/native/mod_features.cpp",
    "src/native/mod_files.cpp",
    "src/native/mod_hook.cpp",
    "src/native/mod_platform.cpp",
    "src/native/mod_platform.h",
    "src/native/mod_plugins.cpp",
    "src/native/mod_scripts.cpp",
    "src/native/mod_settings.cpp",
    "src/native/mod_settings.h",
    "src/native/mod_symbols.cpp",
    "src/native/mod_symbols.h",
    "src/native/mod_symbols.inc",
    "src/native/mod_textures.cpp",
    "src/native/tests/fake_dobby",
    "src/native/tests/mod_feature_policy_test.cpp",
    "src/native/tests/mod_files_test.cpp",
    "src/native/tests/mod_hook_test.cpp",
    "src/native/tests/mod_platform_test.cpp",
    "src/native/tests/mod_plugin_test.cpp",
    "src/native/tests/mod_script_test.cpp",
    "src/native/tests/mod_texture_test.cpp",
    "tools/generate_engine_symbols.py",
    "tools/patch_native_recomp.py",
    "tools/test_native_mod_platform.py",
    "tools/test_mod_script_runtime.sh",
    "re/native-mod-platform.md",
)
for path in removed_paths:
    assert not (ROOT / path).exists(), f"removed mod-platform path still exists: {path}"

setup = source("android/java/com/protodroid/SetupView.java")
activity = source("android/java/com/protodroid/SetupActivity.java")
manifest = source("android/AndroidManifest.xml")
launcher = source("android/java/com/protodroid/ProtoActivity.java")
for content, label in ((setup, "launcher view"), (activity, "launcher activity"), (manifest, "manifest"),
                       (launcher, "game activity")):
    for marker in ("ACTION_MODS", "onMods", "ModsActivity", "ModManager", "ModPlatform"):
        assert marker not in content, f"{label} still references {marker}"

makefile = source("src/native/Makefile")
build_deps = source("android/build-deps.sh")
workflow = source(".github/workflows/build-apk.yml")
for content, label in ((makefile, "native Makefile"), (build_deps, "Android dependency build"),
                       (workflow, "CI workflow")):
    for marker in ("PROTODROID_DOBBY", "libdobby", "Dobby", "mod_platform.cpp", "mod_files.cpp",
                   "mod_textures.cpp", "mod_hook.cpp", "mod_plugins.cpp", "mod_scripts.cpp",
                   "third_party/lua-5.4.8", "test_native_mod_platform.py", "test_mod_script_runtime.sh"):
        assert marker not in content, f"{label} still references {marker}"

for path in ("src/native/main.cpp", "src/native/d3d9.cpp", "src/native/bink_media.cpp",
             "src/native/kernel32.cpp", "src/native/msvcr80.cpp", "src/native/guest.h",
             "src/native/runtime.cpp", "src/recomp/runtime.h"):
    content = source(path)
    for marker in ("ModPlatform", "ModFeatures", "ModFiles", "ModTextures", "ModHook", "ModPlugins",
                   "ModScripts", "GuestCallArray", "ModFilesResolveReadPath"):
        assert marker not in content, f"{path} still references {marker}"

for path in (".github/ISSUE_TEMPLATE/01-bug-report.yml", ".github/ISSUE_TEMPLATE/04-feature-request.yml"):
    assert "        - Mods\n" not in source(path), f"{path} still offers Mods as a supported issue area"

print("Removed mod-platform UI, runtime hooks, third-party dependencies, and build/tests verified")
