# home-asistant-MELCloud

[Download beta 2](https://github.com/OMendozaG/home-asistant-MELCloud/releases/download/v1.0.0b2/melcloud.zip) · [Releases](https://github.com/OMendozaG/home-asistant-MELCloud/releases) · [Report an issue](https://github.com/OMendozaG/home-asistant-MELCloud/issues)

MELCloud Live extends the [official Home Assistant integration](https://www.home-assistant.io/integrations/melcloud/)
for Mitsubishi Electric's classic MELCloud service at `app.melcloud.com`.
It supports the same air-to-air and air-to-water units as the official
integration. **MELCloud Home** is a separate service with its own integration.

The dashboard card shows changes immediately and turns amber while waiting
for MELCloud to confirm them. Two timestamps distinguish direct user actions
from changes detected outside Home Assistant.

| Pending command | Confirmed by MELCloud |
| :---: | :---: |
| ![The pending target temperature appears in amber](docs/pending.png) | ![The confirmed target temperature appears in blue in cooling mode](docs/active.png) |

These screenshots use simulated data. We tested the beta with Home Assistant
Core 2026.12.4 and python-melcloud 0.1.3. Physical testing is still pending.

## Installation

Requires Home Assistant Core 2026.12 or later. Back up your configuration
and pause automations that control the unit during the update.

**Keep your existing MELCloud entry.** This custom integration uses the
`melcloud` domain and preserves the official identifiers. Home Assistant
may warn that it overrides the built-in integration. This is expected.

1. In Marketplace, choose **Add from link** and enter
   `https://github.com/OMendozaG/home-asistant-MELCloud`. In HACS, open
   **Custom repositories** and select **Integration** as the type.
2. Open the listing and choose **Install another version → v1.0.0b2**.
   Enable pre-releases if necessary. If only `main` is available, install
   that branch for the latest changes or download the ZIP for the exact beta.
3. Restart Home Assistant and reload your browser. If you have no existing
   entry, go to **Settings → Devices & services → Add integration → MELCloud**
   and sign in with your classic MELCloud account.

**Manual installation.** Extract `melcloud.zip` into
`/config/custom_components/melcloud/`. Check that `manifest.json` sits
directly inside that directory, then restart Home Assistant.

**Restore the built-in integration.** Remove the card from your dashboards.
Uninstall only the custom package or move its directory outside
`custom_components`. Restart Home Assistant. If the dashboard resource
`/melcloud/melcloud-card.js` is still registered, remove it. Keep your
MELCloud entry.

## Add the MELCloud Live card

Edit your dashboard, add **MELCloud Live** and select an entity for your
unit. You can also add a manual card. Replace the example entity ID with
your own.

```yaml
type: custom:melcloud-card
entity: climate.living_room
name: Living room
```

The integration registers the card at startup. If you manage resources in
YAML and the card does not load, add `/melcloud/melcloud-card.js` as a
JavaScript module. Add another card for a zone, a `water_heater` entity,
the control method `select` entity or the flow temperature `number` entity.

### How confirmation works

- The card previews changes to power, mode, temperature, fan speed and
  available vanes immediately. **Pending** appears in amber.
- The integration batches edits for 400 ms and requests a fresh reading
  after sending them. If MELCloud is still processing the change, the
  integration checks again roughly once a minute for up to 150 seconds.
- The active mode color returns when an independent reading matches the
  requested setting and MELCloud reports no pending commands. The physical
  unit may take longer to respond.
- If the request fails or the cloud does not confirm it, the card displays
  **Unconfirmed** and removes the preview. The integration does not resend
  the command automatically. Check the unit before trying again.

Home Assistant's built-in card can also show provisional values. It uses
its own colors. The colors shown above require **MELCloud Live**. The
integration uses Home Assistant's shared HTTP session.

## Manual control timestamps

Each physical unit has two sensors. The card displays both timestamps.
The climate, water heater, number and select entities share these attributes.

| Sensor and attribute key | When the timestamp advances |
| --- | --- |
| **Last manual control** (`last_manual_control`) | A user changes a setting directly in Home Assistant or the integration detects an external change. |
| **Last external manual control** (`last_external_manual_control`) | A setting changes outside this integration, for example on the wall controller or in the manufacturer's app. |

Home Assistant generates each sensor's entity ID from its translated name
when first registered. Existing entity IDs stay unchanged. The attribute
keys above remain in English.

A Home Assistant call counts as manual when it has a user
ID and no parent context. Automations and calls without a user leave both
timestamps unchanged. Only a confirmed difference counts. The first reading
sets a baseline and each timestamp stays unknown until its first change.
Both timestamps survive reloads and restarts.

```jinja
{{ state_attr('climate.living_room', 'last_manual_control') }}
{{ state_attr('climate.living_room', 'last_external_manual_control') }}
```

The integration compares independent readings of power, mode, target
temperature, fan speed and vanes. On air-to-water units it also checks
zones, flow temperature targets and domestic hot water. It ignores measured
temperatures and automatic operating cycles.

The time records when Home Assistant detected the change. Core normally
polls every 15 minutes. A schedule in another app can look like a manual
adjustment. Changes reversed between polls or matching a local command
can go undetected.

Before acting on a change in an automation, check that the entity is
available, `command_pending` is false and `command_error` is empty.
While confirmation is pending, `assumed_state` is true and `pending_fields`
lists the provisional settings. A completed service call alone does not
confirm the change.

## Physical testing checklist

1. On one unit, choose a target temperature within its supported range.
   Make two quick adjustments and test both vane directions if available.
2. When the card shows confirmation, compare the setting with the app and
   the physical unit. Only **Last manual control** should advance. Run an
   automation and check that neither timestamp changes.
3. Change the target temperature with the remote control. After the next
   poll, both timestamps should advance once. Reload the integration and
   check that both timestamps stay the same.

Keep credentials, serial numbers and unredacted logs private.

## Credits and license

Based on [Home Assistant Core 2026.12.4](https://github.com/home-assistant/core/tree/2026.12.4/homeassistant/components/melcloud).
Credit goes to the Home Assistant contributors and @erwindouna, the original
integration maintainer.

[Apache 2.0 license](LICENSE.md) · [Changes and attribution](NOTICE) · [Maintenance and upstream review](docs/maintenance.md)
