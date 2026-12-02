# Saved grouped Android candidate: attended tablet test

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
