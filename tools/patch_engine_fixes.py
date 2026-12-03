#!/usr/bin/env python3
"""Apply the narrow, runtime-gated simulation tick-limit fix to generated engine code.

The original x86 branch remains documented in the generated comment. Ordinary Play keeps the original branch;
remove_tick_rate_limit=1 suppresses only the identified 15 ms skip. The patch is exact and idempotent.
"""
from pathlib import Path
import sys

OLD = "    if (rf.cf) { goto L_7c897c5d; }  /* 7c897bf8: jb 0x7c897c5d */"
# The v0.15 Pages/CI fallback contains the previous exact policy helper. Upgrade only that known line.
LEGACY = "    if (rf.cf && !RecompRemoveTickRateLimit()) { goto L_7c897c5d; }  /* 7c897bf8: jb 0x7c897c5d */"
NEW = "    if (rf.cf && !EngineFixRemoveTickRateLimit()) { goto L_7c897c5d; }  /* 7c897bf8: jb 0x7c897c5d */"


def apply(root: Path) -> None:
    target = root / "part_0089.c"
    if not target.is_file():
        raise SystemExit(f"engine-fix patch: missing {target}")
    text = target.read_text()
    old_count = text.count(OLD)
    legacy_count = text.count(LEGACY)
    new_count = text.count(NEW)
    if old_count == 1 and legacy_count == 0 and new_count == 0:
        text = text.replace(OLD, NEW)
        target.write_text(text)
        print(f"engine-fix patch: applied simulation tick-limit policy to {target}")
        return
    if legacy_count == 1 and old_count == 0 and new_count == 0:
        text = text.replace(LEGACY, NEW)
        target.write_text(text)
        print(f"engine-fix patch: upgraded legacy simulation tick-limit policy in {target}")
        return
    if old_count == 0 and legacy_count == 0 and new_count == 1:
        print(f"engine-fix patch: already applied to {target}")
        return
    raise SystemExit(
        "engine-fix patch: expected exactly one known tick gate, "
        f"found original={old_count} legacy={legacy_count} patched={new_count}"
    )


if __name__ == "__main__":
    apply(Path(sys.argv[1] if len(sys.argv) > 1 else "build/recomp/native"))
