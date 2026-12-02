# Saved grouped Android candidate: attended tablet test

## Current: grouped native arm64 correction — December 2

The third physical trial reached the image's Android shell (`console:/ $`) and
returned to fully verified original TWRP. It did not reach animation/setup/home.
Both extended offline runs with the narrow service context fixes reach KeyMint,
keystore and ART, then reboot because the pinned BPF loader rejects ARM32 system
userspace on ACK6.18.34. The older120-second pass covered bootstrap only. Do not
repeat that consumed image or suppress the loader/version requirement.

1. Prepare matching arm64 Mesa/EGL and an arm64-only Android product. Retain the
   proven kernel/DT, hardware drivers, boot animation, fstab aliases/named system
   lookup, enforcing policy and volatile-data isolation. Carry the exact KeyMint
   and Gatekeeper context fixes together.
2. Build real system/ramdisk outputs. Audit installed app_process64, services,
   vendor lib64 graphics and the native runtime/network loader inside the APEX
   payloads, as well as existing package, image-size and storage exclusions.
3. Qualify both actual-init VM modes with named GPT partition14 and a longer
   bounded window. Require positive later-stage startup and reject any
   BPF-triggered or other shutdown; APEX/post-fs-data alone is insufficient.
   Hardware-specific display acceptance remains a tablet test.
4. Save and verify the grouped boot/system artifacts. Use a fresh nonce-bound
   attended install/boot, observe animation and setup/home, check available USB
   identity and return to verified TWRP. Preserve original boot+system rollback;
   recovery and original userdata are excluded. No extra logging milestone.

The following sections preserve earlier candidate plans and failed experiments;
they are history, not instructions to repeat those images.

The saved boot/system candidate has passed native output audit, both actual
Android-bootstrap VM modes, read-only filesystem/partition geometry checks, and
original-loader packaging with the observed hardware DT unchanged. These are
offline checks; maintained Android setup/home still requires the tablet test.

Candidate boot SHA-256:
`c1296bb101cdf9c78deb8c5416993d3859b7df7cfb5f60d4c137001d64f4a646`.
System SHA-256:
`036e7b77b97eba8c4083e338c1f7d4d4b879b4a269a963f2751c5e75529f7f18`.

Use one fresh nonce-bound case from the selected original TWRP. Preserve original
boot/system rollback independently from the currently installed test-system hash.
Write system first, verify its complete hash, then write and verify boot. Recovery
and original userdata are excluded. The exact owner authorization binds all inputs,
runner/support sources, selector and return configuration. No automatic retry.

Tell the owner “watch now” before the single verified boot request. Observe for
five minutes for the Valethon animation and Android setup/home. Read available ADB
identity, trial binding and SELinux state without making USB capture a separate
qualification gate. Owner-observed screen output is required for UI acceptance.

After the observation window, arm the existing original recovery-return helper
if needed and follow the bounded hard-restart procedure. Return to verified TWRP;
do not add an original-Android round trip unless restoration is requested or
needed. Keep a successful/failing candidate's evidence in issue #333. A failed
screen/boot observation is not an Android-home pass. Do not rebuild this saved
candidate merely to repeat logging proof.

## December 2: platform-name correction after the first-stage failure

The first attended saved candidate looped with `FirstStageMount not available`
and `Attempted to kill init`. It returned to verified original TWRP; the installed
candidate and recovery hashes remained exact. Source tracing at pinned init/core
545d2487 and fs_mgr157112fc identifies failure to read a default fstab, before
first-stage device creation/mount.

The original recovery bootloader reports `androidboot.hardware=mt8163`, while the
candidate and original VM supplied `douglas`. The failed kernel's complete cmdline
was not captured. Changing only that hardware property to mt8163 in a VM using
the same saved images reproduces the photographed fatal exactly.

Retain the Douglas device name, but support the documented MediaTek hardware
lookup too: add an identical `fstab.mt8163` in the ramdisk, an identical vendor
fstab alias, and `init.mt8163.rc` alongside the existing vendor hardware-init RC.
The last alias is required because core init imports `init.${ro.hardware}.rc`;
it must retain the volatile-data and USB actions. The offline saved-image fix
uses hard links for vendor aliases to preserve inode data and SELinux metadata.
Existing files and native binaries are unchanged. No full build is needed.

The corrected saved images pass read-only filesystem checks, both mt8163 VM
modes and the Douglas compatibility VM. A fresh boot package uses mt8163 in its
header/chosen boot arguments, keeps the observed hardware DT otherwise unchanged,
and passes the original loader checks. This corrected candidate is not yet a
physical Android-home pass. Use a fresh nonce-bound attended case; never reboot
the consumed failing case as though it were the correction.

## December 2: named system partition, boot-only correction

The alias-corrected physical trial passed the missing-fstab point, then failed
with `Failed to create devices required for first stage mount`. It returned to
verified TWRP; retained candidate boot/system and original recovery readbacks pass.
The returned partition14 uevent has PARTNAME=system. Android's pinned first-stage
initializer matches partition names before device basenames; raw mmcblk0p14 does
not match system. A read-only GPT partition14 VM reproduces that exact fatal with
raw vda14; changing only to its named platform lookup reaches both init stages,
policy, APEX and post-fs-data. The old unpartitioned-vda model missed this case.

Use `/dev/block/platform/soc/11230000.mmc/by-name/system` for both first-stage
fstab aliases, derived from the compiled MMC0 DT node and pinned device-handler
path construction. Retain the installed alias-corrected system and the same kernel.
Qualify both VM modes using an actual GPT partition14 named system, exact payload
hash, enforcing policy, read-only disk and no network. A named physical fstab
cannot be qualified through the old whole-device mapping.

Prepare a fresh nonce-bound boot package. Use explicit `install-boot-only` mode:
verify current system against the retained candidate before writing boot, bind
maximum_system_writes=0, and read back boot. Full install is rejected for this case.
Preserve the original Lineage boot AND original system as rollback, independently
of the installed test system. Recovery/userdata remain excluded. Observe one
attended boot for five minutes, then return to verified TWRP. This is an offline
fix and test plan; Android setup/home acceptance remains pending.
