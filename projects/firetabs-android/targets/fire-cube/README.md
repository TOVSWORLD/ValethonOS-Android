# Fire TV Cube target

Status: **proposed; first-generation hardware and installed firmware identified; no device tests run.** This is a sibling hardware target in [ValethonOS for Android](../../README.md), not a new OS product or an extension of the Fire HD 8 release gates. The target is a single, maintained Android TV-capable installation, not a dual-boot requirement. The [Kodi experience](../../../valethonos-kodi/SPEC.md) is a separate product that can also run on stock platforms.

| Device intake | Value |
|---|---|
| Generation | Amazon Fire TV Cube (1st Gen), confirmed on the device’s About screen |
| Installed software | Fire OS 6.7.0.9 (NS6709/5669); Fire TV Home 6560194.1 |
| Storage shown by Fire OS | 4.38 GB available of 12.43 GB at intake |
| Model identifier, codename, SoC/ABI, Android API, kernel/patch level, RAM and partitions | Not verified on this unit |
| Supported boot and stock recovery routes | TBD; no tests run |
| Android platform, maintained kernel, vendor compatibility and update policy | TBD |

Track this target in [Android feature #458](https://github.com/TOVSWORLD/ValethonOS-Android/issues/458) on the [Android delivery board](https://github.com/users/TOVSWORLD/projects/4).

## Reference leads, not a device selection

- [Amazon’s model identifiers](https://developer.amazon.com/docs/device-specs/identify-fire-tv-devices) distinguish the three generations. Do not infer identity from a MAC address.
- [Amazon’s third-generation vendor kernel source](https://github.com/Amazon-OSS-Kernels/android_kernel_amlogic_pop1g_common), [CoreELEC device trees](https://coreelec.org/dtb/) and [CoreELEC release notes](https://github.com/CoreELEC/CoreELEC/releases) provide useful Linux board evidence for later generations. Vendor kernel code and Linux device trees do not demonstrate maintained Android support. No maintained Android port is verified for this target.
- Stock Fire OS plus Kodi is a separate fallback and Kodi test baseline, not a successful ValethonOS port. Record the shipping baseline before deciding whether a replacement is justified. Home on Fire is only a firmware-dependent fallback; it is not required by the port and does not replace the OS.

## Ordered delivery gates

1. **Identify and baseline.** Capture About/build information and verify stock behavior: cold/warm boot, resume, HDMI and CEC, remote input, audio and hardware playback, network connectivity, mainstream streaming app compatibility and actual quality. Redact serials, credentials and network identifiers.
2. **Decide feasibility before building.** Inventory published source and vendor components and pin revisions, licenses and checksums. Establish a supported, authorized install and recovery path for the exact build. Identify a maintained, release-appropriate Android kernel, device tree, Android product configuration, vendor HAL and firmware compatibility. Decide explicitly whether the target is viable, blocked, or only worth running on stock. Do not substitute an older vendor kernel merely to pass a compile.
3. **Qualify real artifacts and recovery.** Reproduce kernel and Android builds on a properly provisioned host; record exact revisions, toolchain, image hashes, install/rollback plan and logs. No automated or owner-device flash from project setup. Confirm separately before any device write, and prove a return-to-stock or previous-good recovery route before claiming release readiness.
4. **Qualify a TV platform, not just boot.** Check display modes, hardware decoding, HDR/Dolby Vision and audio passthrough where present, HDMI-CEC, remote/Bluetooth, Wi-Fi/Ethernet, suspend/wake, hotplug, USB/storage and relevant device ports. Record graphics/media and vendor-service gaps separately from features absent on the hardware. Require secure updates, accurate patch metadata, SELinux enforcing and a sustained playback/idle soak. Verify DRM and app certification per service on the candidate, not just successful APK installation; do not bypass DRM.
5. **Integrate the optional media experience.** Demonstrate Kodi as the visible dashboard and return-to-Kodi from native apps. Validate room control and notifications via external Echo/room automation. The Cube mic array and stock Alexa are not a release gate. If mainstream streaming or recovery cannot be retained, document the tradeoff rather than replacing the stock installation by default.

[Validation record](validation.json): all gates not run. No Android port, firmware, APK or release is shipped by this setup.
