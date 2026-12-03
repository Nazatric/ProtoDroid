#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>

namespace native {

// The supported Steam engine is a PE32 image with SizeOfImage 0x01424000. At this RVA it stores RAD_FINAL,
// followed by three NUL bytes. Check both the image size and exact string/padding before writing RAD_RELEASE; unknown
// engine builds remain unchanged even if the image happens to contain a similar string elsewhere.
constexpr size_t kDeveloperMenuSupportedImageSize = 0x01424000;
constexpr size_t kDeveloperMenuBuildTypeRva = 0x00e0f3ac;
inline bool PatchDeveloperMenuBuildType(uint8_t* image, size_t image_size) {
    static constexpr char original[] = "RAD_FINAL";
    static constexpr char replacement[] = "RAD_RELEASE";
    if (!image || image_size != kDeveloperMenuSupportedImageSize || kDeveloperMenuBuildTypeRva > image_size
        || sizeof(replacement) > image_size - kDeveloperMenuBuildTypeRva) {
        return false;
    }
    uint8_t* field = image + kDeveloperMenuBuildTypeRva;
    if (std::memcmp(field, original, sizeof(original)) != 0
        || field[sizeof(original)] != 0 || field[sizeof(original) + 1] != 0) {
        return false;
    }
    std::memcpy(field, replacement, sizeof(replacement));
    return true;
}

}  // namespace native
