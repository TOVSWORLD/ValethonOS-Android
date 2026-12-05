# Ordered delivery roadmap

Launch work only after its inputs are available. Use one active task at a time, ordered dependencies, evidence, explicit blockers and primary PRs, following the existing Android delivery practice.

| Order | Feature area / phase | First tasks and exit gate |
|---|---|---|
| 10 | Device inventory and Home-path proof | Record box/projector identity and Cube build separately. On an authorized one-room pilot, prove cold boot, wake, Home from native app, no vendor feed landing and administrator escape before investing in design. |
| 20 | Kodi dashboard and provisioning | Make the D-pad skin, weather and time, and Watch/Library/Cameras/Room Controls tiles; build an install profile with pinned Umbrella/Seren, optional app detection and no bundled secrets. Validate native app playback and return paths. |
| 30 | Cameras and Crestron | Commission per-room device and alert bindings; validate the Protect TV client and prove remote-safe Crestron actions and state feedback for the supported surface. |
| 40 | Alexa control and notifications | Map existing Echos to rooms, test Kodi pause/resume and named media, and exercise a Protect-triggered banner plus spoken announcement. Verify correct room, quiet hours and the native-app boundary. |
| 50 | Support, update, rollback and release | Add deterministic package/manifest checks and release metadata; verify clean install, upgrade, rollback/settings recovery, native playback and a multi-device soak. Publish only after the exact candidate passes and the owner approves. |

The Cube port is a parallel Android deliverable, not a prerequisite for the main TV box or projector pilot. Tracked evidence starts at [validation.json](validation.json).
