#include "engine_fix_policy.h"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

namespace {

void Check(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "engine-fix policy test failed: %s\n", message);
        std::exit(1);
    }
}

void DeveloperMenuPatch() {
    using native::kDeveloperMenuBuildTypeRva;
    using native::kDeveloperMenuSupportedImageSize;
    using native::PatchDeveloperMenuBuildType;
    constexpr char original[] = "RAD_FINAL";
    constexpr char replacement[] = "RAD_RELEASE";

    std::vector<uint8_t> image(kDeveloperMenuSupportedImageSize, 0x5a);
    std::memcpy(image.data() + kDeveloperMenuBuildTypeRva, original, sizeof(original));
    image[kDeveloperMenuBuildTypeRva + sizeof(original)] = 0;
    image[kDeveloperMenuBuildTypeRva + sizeof(original) + 1] = 0;
    Check(PatchDeveloperMenuBuildType(image.data(), image.size()), "supported build-type string was not patched");
    Check(std::memcmp(image.data() + kDeveloperMenuBuildTypeRva, replacement, sizeof(replacement)) == 0,
          "replacement string or terminator is incorrect");
    Check(image[kDeveloperMenuBuildTypeRva + sizeof(replacement)] == 0x5a,
          "patch overwrote adjacent non-padding engine data");

    std::fill(image.begin(), image.end(), 0x5a);
    std::memcpy(image.data() + kDeveloperMenuBuildTypeRva, original, sizeof(original));
    image[kDeveloperMenuBuildTypeRva + sizeof(original)] = 0;
    image[kDeveloperMenuBuildTypeRva + sizeof(original) + 1] = 0;
    Check(!PatchDeveloperMenuBuildType(image.data(), image.size() - 1),
          "unknown engine image size with a matching string was accepted");
    Check(std::memcmp(image.data() + kDeveloperMenuBuildTypeRva, original, sizeof(original)) == 0,
          "image-size refusal modified the engine string");

    image[kDeveloperMenuBuildTypeRva] = 'X';
    Check(!PatchDeveloperMenuBuildType(image.data(), image.size()), "wrong engine signature was accepted");
    Check(image[kDeveloperMenuBuildTypeRva] == 'X', "signature refusal modified the engine image");

    std::fill(image.begin(), image.end(), 0x5a);
    std::memcpy(image.data() + kDeveloperMenuBuildTypeRva, original, sizeof(original));
    image[kDeveloperMenuBuildTypeRva + sizeof(original)] = 1;
    Check(!PatchDeveloperMenuBuildType(image.data(), image.size()), "nonzero adjacent byte was overwritten");
    Check(std::memcmp(image.data() + kDeveloperMenuBuildTypeRva, original, sizeof(original)) == 0,
          "padding refusal modified the original string");

    std::vector<uint8_t> truncated(kDeveloperMenuBuildTypeRva + sizeof(original), 0);
    std::memcpy(truncated.data() + kDeveloperMenuBuildTypeRva, original, sizeof(original));
    Check(!PatchDeveloperMenuBuildType(truncated.data(), truncated.size()), "truncated image was accepted");
    Check(!PatchDeveloperMenuBuildType(nullptr, kDeveloperMenuSupportedImageSize), "null engine image was accepted");
}

}  // namespace

int main() {
    DeveloperMenuPatch();
    std::puts("built-in engine-fix policy tests passed");
    return 0;
}
