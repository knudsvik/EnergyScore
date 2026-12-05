# Proposal

## Why

Current Home Assistant (2026.10) broke parts of the integration and most of its tests. CI had been failing, first on the Python version and then on the tests themselves. Three of the failures were real defects, not test drift: the entry migration crashed, the EnergyScore sensor lost its name in the UI, and the savings sensor overwrote the Cost sensor's published state.

## What Changes

- Migrating a version 1 config entry now uses the supported update call, so the migration works again. The migration behavior in the specs is unchanged.
- All three sensors register the shared device under the instance name. Before, EnergyScore used "<name> EnergyScore" and the other two "<name>", which made current Home Assistant show the EnergyScore sensor as just "<name>".
- The savings sensor works on numeric copies of its sources and no longer replaces the Cost, energy and price entities' states.
- The tests are updated for Home Assistant changes: restore-state priming, validation messages, the config flow result, and setting the cost value through a fixture because the Cost sensor now updates, and writes its own state, before the savings sensor.

No new sensors, options or configuration keys, and no change to entity IDs, unique IDs or attributes.

## Capabilities

### New Capabilities
<!-- None. -->

### Modified Capabilities
- `integration-configuration`: the shared device is named after the instance, whichever sensor registers first.
- `potential-savings-sensor`: the sensor leaves the states of the Cost, energy and price entities untouched. The "overwrites the Cost sensor's visible state" known issue is removed.

## Impact

- `custom_components/energyscore/__init__.py` and `sensor.py` (small fixes).
- `tests/test_sensor.py` and `tests/test_config_flow.py`.
- Delivered in commit `b7cbf12` on pull request 123. This change records it after the fact so the specs and their history agree.
