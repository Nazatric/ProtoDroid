#include "engine_fix_policy.h"
#include "engine_fixes.h"

#include "guest.h"

namespace native {

void EngineFixesInitialize() {
    const int enabled = SettingInt("unlock_dev_menu", 0);
    if (enabled == 0) {
        Log("engine fixes: developer-menu patch disabled (unlock_dev_menu=%d)", enabled);
        return;
    }
    const bool valid_engine_range = g_engine_hi > g_engine_lo;
    const uint32_t image_size = valid_engine_range ? g_engine_hi - g_engine_lo : 0;
    if (!valid_engine_range
        || !PatchDeveloperMenuBuildType(Ptr<uint8_t>(g_engine_lo), image_size)) {
        Log("engine fixes: developer-menu patch refused (unlock_dev_menu=%d, image_size=%08x; expected %08x and "
            "RAD_FINAL signature/padding at RVA %08x)", enabled, image_size,
            uint32_t(kDeveloperMenuSupportedImageSize), uint32_t(kDeveloperMenuBuildTypeRva));
        return;
    }
    Log("engine fixes: developer-menu build type changed RAD_FINAL -> RAD_RELEASE at %08x",
        g_engine_lo + uint32_t(kDeveloperMenuBuildTypeRva));
}

}  // namespace native
