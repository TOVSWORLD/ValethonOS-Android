# Douglas engineering product inputs

Staged at `device/valethon/douglas`; paired with the hash-verified generated graphics package at `vendor/valethon/graphics`. Target: `valethon_douglas-trunk_staging-userdebug`. This is a source candidate, not a build graph pass, flashed image or Android runtime qualification.

Current source uses native arm64 userspace and Binder64 with the observed arm64 ACK kernel. The earlier ARM32 candidate reached an Android shell, but extended offline startup showed that the pinned network/BPF loader requires 64-bit system userspace on this kernel. Matching arm64 Mesa/EGL, runtime APEX payloads and first-stage init must pass actual output checks before this source is a new built image. System/vendor/product/system_ext are co-located in the existing p14 system image, as permitted by the pinned build rules; no vendor/super partition is invented. Image size is bounded by captured p14 capacity (1,692,925,952 bytes). The normal build must reject an oversized image; do not trim checks or repartition to force it through.

Builds system and ramdisk inputs only. Boot/recovery/vendor_boot/init_boot/userdata/cache images are disabled. The direct-boot container must use the existing qualified loader path and integrated BinderFS/FUSE/FunctionFS kernel delta, not an emulator boot image. The kernel bootargs must identify `androidboot.hardware=mt8163`, matching the observed bootloader; both Douglas and mt8163 fstab/init aliases are retained; final boot image/initrd size, RAM placement and policy checks remain required.

Platform-owned `valethon-first-home.rc` mounts a 256-MiB volatile tmpfs for `/data`. It has no userdata/cache/metadata fstab entry, encryption setup, formatting or migration path. This keeps the first Android framework attempt separate from adopting the existing installation's data. The platform context owns the unencrypted-state property and queues the standard nonencrypted main/late service classes after data preparation; hardware-name aliases remain as stubs. The RAM allowance is unmeasured and may need tuning with the actual low-RAM Android boot. It is not a persistent installation or storage acceptance result.

SELinux stays enforcing. Library labels use the existing same-process HAL type; no permissive domain, privileged blanket allow rule or version check bypass is included. Actual policy compilation, mapper/composer/graphics ABI pairing, missing boot-required HALs, memory footprint, image fit and first-stage mount behavior must be qualified by the complete build and integrated test. No hardware-backed keystore or release/security compatibility is claimed.

A device VINTF base manifest is included; installed graphics modules provide the captured allocator/mapper/composer fragments. Actual framework/vendor compatibility must pass the full build.

The platform configfs/adbd flow uses the MediaTek MUSB UDC name `musb-hdrc.0.auto`; its actual Android bind/auth behavior must be qualified. FunctionFS is enabled in the integrated kernel fragment because the achieved ACM console does not supply an ADB FunctionFS endpoint. ADB authentication is retained; no private host key is embedded.

No tablet operation is implemented here. A later p14/system write would require a concrete reviewable test plan, verified complete original-system backup, matching rollback artifacts and explicit owner approval. Existing TWRP and original userdata remain outside this source build's write scope.

The engineering KeyMint `.nonsecure` executable uses the existing
`hal_keymint_default_exec` label. Gatekeeper's shared-secret instance maps to
`hal_sharedsecret_service`. No new allow rule or permissive domain is used.
These two corrections clear their targeted failures in both extended offline
runs, which then expose the ARM32 BPF-loader rejection; they are not a tablet UI
pass. The next grouped image carries these fixes with native arm64 userspace.
