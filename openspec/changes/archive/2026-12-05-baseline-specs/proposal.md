# Proposal

## Why

EnergyScore has no written requirements. Its behavior lives only in `sensor.py`, the README and the tests, so any future change (sub-hourly prices, scoring fixes, new sensors) has no baseline to be diffed against. This change documents the behavior the integration has today, so later changes can express themselves as MODIFIED requirements.

## What Changes

- Add baseline specs describing the **current** behavior of the integration, including known quirks. No code changes and no behavior changes.
- Where current behavior is questionable, the requirement states what the code does and the spec marks it with a "Known issue" note so a follow-up change can modify it.

## Capabilities

### New Capabilities
- `energyscore-sensor`: the rolling-window EnergyScore percentage sensor: hourly bucketing, scoring, energy threshold, rolling hours, counter-reset handling, quality, restore on restart.
- `cost-sensor`: the current-day cost sensor: incremental cost accumulation, daily reset, unit of measurement, restore on restart.
- `potential-savings-sensor`: the current-day potential savings sensor: min/average/max cost attributes, savings relative to the cheapest observed hour, quality, restore on restart.
- `integration-configuration`: how instances are set up and configured: UI config flow, options flow, YAML platform configuration, unique IDs, multiple instances, polling cadence, version migration.

### Modified Capabilities
<!-- None: nothing exists yet. -->

## Impact

- Adds files under `openspec/`, plus the generated OpenSpec slash commands and skills under `.claude/`. No source, test, dependency or release changes.
- Source of truth used: `custom_components/energyscore/*.py`, `README.md`, and `tests/`.
