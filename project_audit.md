## Project Structure Report

### 1. Engine & Language
- **Engine**: Custom SAGE engine (Westwood Studios) — ported from DirectX 8 + Win32 to modern stack
- **Language**: **C++** (primary), with **CMake** build system
- **Modern Stack**:
  - **Graphics**: DXVK 2.6 (D3D8 → Vulkan translation) — built from `references/fbraz3-dxvk` fork
  - **Windowing/Input**: **SDL3** (v3.4.2) via FetchContent
  - **Audio**: **OpenAL Soft** (v1.24.2) via FetchContent
  - **Video**: **FFmpeg** (vcpkg)
  - **Platform**: SDL3 + libc (no native Win32/Cocoa/X11 in game logic)

### 2. Android App Sources
```
android/
├── app/
│   ├── src/main/
│   │   ├── AndroidManifest.xml          # Permissions, activities, features
│   │   ├── java/
│   │   │   └── com/generalsx/zerohour/  # Kotlin/Java activities
│   │   │       ├── GeneralsZHActivity.kt   # Main game activity (SDLActivity)
│   │   │       ├── SetupActivity.kt        # Launcher/settings
│   │   │       ├── FolderPickerActivity.kt # Game data picker
│   │   │       ├── LogViewerActivity.kt    # Crash log viewer
│   │   │       ├── GeneralsOnlineActivity.kt # Multiplayer login
│   │   │       └── ... (ModManager, ReplayCheck, NetworkDiagnostics)
│   │   ├── java-sdl/                    # Staged from SDL3 source (org.libsdl.app)
│   │   ├── jniLibs/arm64-v8a/           # Native .so libraries (staged at package time)
│   │   ├── assets/
│   │   │   ├── gamedata/                # Runtime assets (fonts, dxvk.conf, DefaultOptions.ini)
│   │   │   └── default_driver/          # Turnip Vulkan driver fallback
│   │   └── res/                         # Resources (strings, layouts, styles)
│   ├── build.gradle                     # AGP config, versionCode/versionName
│   └── debug.keystore                   # Debug signing key
├── build.gradle                         # Root Gradle config
├── settings.gradle
├── gradle.properties
└── patches/                             # Patches applied to SDL3 Java glue
```

### 3. APK Build Process
**Main scripts**: `scripts/build/android/`

| Script | Purpose |
|--------|---------|
| `build-dual-hz.sh` | **Primary entry point** — builds both 30 Hz + 60 Hz engines in two passes, produces `GeneralsXZH-android-local.apk` |
| `build-local-sandboxed.sh` | Sandboxed CI-like build (installs NDK, vcpkg, fetches FetchContent sources, runs CMake + Gradle) |
| `build-android-zh.sh` | Direct build (requires unrestricted GitHub access) |
| `package-android-zh.sh` | Stages `.so` libs, SDL3 Java glue, assets → `gradle assembleDebug` |

**Key flow**:
1. **CMake configure** with preset `android-vulkan` → `build/android-vulkan/`
2. **Build targets**: `z_generals` (Zero Hour), `g_generals` (base game), `dxvk_d3d8_install`, hooks
3. **Strip** all `.so` except `libdxvk_d3d8/d3d9.so` (stripping crashes DXVK draw path)
4. **Package** into `android/app/src/main/jniLibs/arm64-v8a/` + SDL3 Java glue + assets
5. **Gradle** → `app-debug.apk` → copied to repo root as `GeneralsXZH-android-local.apk`

**Dual-Hz**: First pass builds `SAGE_HIGH_FPS_SIM=ON` (60 Hz) → stashes `libmain60.so`/`libgenerals60.so`. Second pass builds 30 Hz, packages all four libs.

### 4. Vulkan / GLES / DXVK Settings

| Component | Location | Key Details |
|-----------|----------|-------------|
| **DXVK (Android)** | `cmake/dx8.cmake` (lines 400–750) | Meson cross-build from `references/fbraz3-dxvk` fork; **30+ patches** applied for Mali/Adreno/ARM64 fixes (Vulkan 1.1 floor, sync2 fallbacks, format fallbacks, memory-order, legacy render pass, null descriptor, etc.) |
| **DXVK (macOS)** | `cmake/dx8.cmake` (lines 100–400) | Meson + MoltenVK; local fork option `SAGE_DXVK_USE_LOCAL_FORK` |
| **DXVK (Linux)** | `cmake/dx8.cmake` (lines 750+) | Pre-built native tarball fetch |
| **Vulkan Feature Toggles** | `Core/Libraries/Source/d3d8gles/` | GLES 3.0 backend (`d3d8gles/`) — optional ANGLE (Vulkan) via `GENERALSX_GLES_ANGLE` |
| **SDL3 Config** | `cmake/sdl3.cmake` | FetchContent SDL3 3.4.2 + SDL3_image 3.4.0; PNG via system libpng |
| **Android Preset** | `CMakePresets.json:292` | `android-vulkan` preset: `SAGE_USE_DX8=OFF`, `SAGE_USE_SDL3=ON`, `SAGE_USE_OPENAL=ON`, `SAGE_DXVK_USE_LOCAL_FORK=ON`, `ANDROID_PLATFORM=android-28`, `ANDROID_STL=c++_shared` |
| **OpenAL** | `cmake/openal.cmake` | FetchContent OpenAL Soft 1.24.2 |
| **Renderer Selection** | `android/app/src/main/AndroidManifest.xml:10-15` | `<uses-feature android:name="android.hardware.vulkan.version" android:required="false" />` + `<uses-feature android:glEsVersion="0x00030000" android:required="true" />` — **GLES 3.0 is default**, Vulkan optional |
| **DXVK Config** | `android/app/src/main/assets/gamedata/dxvk.conf` (staged) | `dxvk.logLevel = none`, `d3d9.samplerAnisotropy = 16`, `dxvk.enableMemoryDefrag = False` |

### Key Files Summary
| Path | Purpose |
|------|---------|
| `cmake/dx8.cmake` | **DXVK build logic for all platforms** (Android/macOS/Linux/Windows) |
| `cmake/sdl3.cmake` | SDL3 + SDL3_image FetchContent config |
| `CMakePresets.json` | All build presets (`android-vulkan`, `linux64-deploy`, `macos-vulkan`, etc.) |
| `scripts/build/android/build-dual-hz.sh` | **Canonical APK build command** |
| `android/app/src/main/AndroidManifest.xml` | Permissions, activities, feature flags (Vulkan optional, GLES required) |
| `Core/GameEngineDevice/Source/SDL3GameEngine.cpp` | Android/Linux/macOS/iOS entry point, touch gesture state machine |
| `Core/GameEngineDevice/Source/SDL3Device/GameClient/TouchInput.cpp` | Touch → game command translation (`pickDrawable`, `screenToTerrain`, `evaluateContextCommand`) |