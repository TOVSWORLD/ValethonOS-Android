# ValethonOS-Kodi product specification

## User experience

Kodi is the visible Home screen, not an app hidden beneath a second dashboard. Design for the couch: predictable D-pad focus, consistent back/exit and accessible labels. The entire Kodi home is Valethon-branded: use the Valethon wordmark, palette, type, icons, focus treatment and motion throughout. No visible Estuary/default-skin styling on Home. Put streaming app tiles and Crestron-style room-control tiles on the same landing screen, not in two separate launchers or hidden in a Settings menu. Let streaming tiles retain the recognizable service artwork where permitted; use Valethon styling around it. Give room tiles a distinct control/feedback treatment with button state and value where supported. The tablet keeps its touch-first Crestron experience. No vendor recommendations, sponsored tiles, forced feeds or third-party ad surfaces on our Home. Keep useful glanceable information: local time and weather stay visible, with an optional fuller forecast. Style them as Valethon UI, default to the room's configured locality, and fail quietly if weather data is unavailable. Ads inside a native service app are outside scope.

- **Watch:** selected official installed streaming applications (e.g. Netflix, Prime Video, YouTube) launched from Kodi tiles. Apps play and authenticate natively. Confirm per-target availability, launch, actual playback/quality and return navigation. Hide or mark unavailable tiles rather than distributing APKs or misrepresenting support.
- **Library:** Kodi media and the version-pinned Umbrella and Seren add-ons preprovisioned for the private build from upstream. Verify compatibility, original licensing and hashes; prefer a repeatable install profile if redistribution is not cleared. No credentials, provider credentials, debrid or Trakt tokens, device-local data or site-specific secrets in the package. Bring your own account where required; support authorized media sources.
- **Cameras:** launch installed UniFi Protect where supported. Check remote navigation and playback; if unavailable, use a separately qualified local camera/room-control route. Do not expose the Protect console or credentials to the public internet.
- **Room Controls:** launch the appropriate Crestron client where compatible, without claiming that a touch-only Android app is usable by remote. Where it isn't, use a minimal remote-friendly room actions surface against the existing authorized Crestron controller. Keep power, input, AVR volume and automation on the room controller rather than trying to drive everything through Kodi.

Home acceptance: a paired screenshot and remote walkthrough show Valethon identity, both tile families and weather on the landing screen, a coherent state/focus design, and no stock launcher or default Kodi home surfaces. Show fallback states clearly rather than displaying fake control feedback.

## Platform and boot behavior

| Target | Initial OS | Home entry | Still TBD |
|---|---|---|---|
| Main TV box | Stock Android TV/Google TV | Default Home if supported; a minimal Home shim may launch Kodi | Model, OS/build, allowed Home role and app support |
| Projector | Stock Google TV | Same strategy, with projector room profile | Model, OS/build, wake and input behavior |
| Fire TV Cube | Stock Fire OS first | Test Home on Fire if firmware and target picker support Kodi | Generation, model, build, app catalog and actual redirect behavior |
| Fire Cube with ValethonOS | Separate port target | Set the controlled Home entry to Kodi once available | Entire runtime pending port gates |

A shim is only a bootstrap, not a second visible home product. On stock Google TV, prove support with an existing launcher before writing firmware-dependent code. On stock Fire OS, distinguish redirect from replacement. Qualification requires Kodi on power-cycle and return to Kodi via Home from a native app; verify wake/resume separately, including retaining active playback where expected. Record any vendor Home flash or persistent vendor-feed return; a recurring landing on the vendor feed fails the primary experience. Retain a documented admin/settings recovery path. Do not chase older firmware or device modifications merely to prove a Kodi skin. OS reflash, unlock and automated device actions are not part of this project setup.

## Room setup and commissioning

First launch offers a room setup flow, with an administrator-only way to edit it later. A basic local Kodi profile works even if no integrations are configured. Pair and test each device explicitly:

1. Select or create the room and display role; set weather locality, units and time zone. Don't infer a precise location or require GPS.
2. Assign the Kodi instance, TV/projector input and AV behavior, room's Echo device, Crestron controller and approved actions, plus Protect cameras and alert routing. Keep per-room bindings and credentials separate from the reusable build.
3. Enable the native streaming app tiles available in that room; define what happens if an integration or app is absent. Configure notification privacy, quiet hours, chime/spoken options, in-Kodi banners and an easy mute.
4. Run guided checks for app launch and remote Home, room control and state feedback, weather, Echo command routing, a paired test alert, and no cross-room commands/announcements. Mark features unqualified until paired, never silently pick a nearby device. Reassignment must clear or replace prior bindings and preserve Kodi data.

## Voice, room routing and notifications

- Existing Echos do the listening. Test [Encore](https://github.com/nightah/encore) with a private Alexa skill and explicit Echo-to-room configuration; it controls Kodi via local JSON-RPC. Acceptance: pause/resume and named library playback reach the correct room and never affect another room. No Cube microphone, Android Alexa app, custom wake word or Fire OS Alexa dependency. Kodi playback controls do not control Netflix or other native apps.
- Route approved Protect events through room automation. Prototype a doorbell ring as both an [in-Kodi banner](https://www.home-assistant.io/integrations/kodi/) and an [Echo announcement](https://www.home-assistant.io/integrations/alexa_devices/), using [Protect event integration](https://www.home-assistant.io/integrations/unifiprotect/) or the equivalent existing authorized service. Kodi banners are not system-wide overlays over native apps. Confirm the spoken alert reaches the chosen room even with a native app open. Use per-room quiet hours, rate limiting and minimum useful content; no camera event data or audio in project logs by default. Retain a simple mute/disable control.
- Separate playback/control from alerts: loss of Alexa, WAN, Protect or the room controller must not stop local Kodi playback or cause retry loops. Keep Kodi management and devices on the local network; handle any Alexa skill endpoint separately with authentication, not direct WAN access to Kodi.

## Build, updates and evidence

One Kodi add-on skin mini-package or private repository, with a versioned provisioning manifest and per-device/per-room overrides. Pin Kodi major compatibility and upstream add-on/dependency artifacts; record source, licenses, version, hashes and provenance. Provision initial install and test upgrade/rollback without erasing accounts, library or user data. Keep private distribution by default; do not package native streaming clients, credentials, Google services, Crestron firmware or restricted content. Use an independent proposed `valethonos-kodi-vMAJOR.MINOR.PATCH` stream; no release tag until repository release tooling, policy and hardware acceptance are updated and reviewed.

Deliver acceptance per device with date, firmware, Kodi/build versions, revision, logs/screenshots and result. Offline checks validate package structure and manifests, not physical behavior. No green hardware claim without actual playback, Home/boot/wake, room routing, alerts, update and rollback evidence on the named device.
