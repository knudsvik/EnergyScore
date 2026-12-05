# Proposal

## Why

The baseline specs record several defects as "Known issue" scenarios. They make sensors misbehave on ordinary conditions: one failed update wipes the whole score history, an idle meter breaks the score, a source entity without a unit breaks the Cost sensor, and the sensors rewrite other integrations' states. One of them is reported by users (issue 122) with measurable side effects: duplicate recorder rows and wrong warnings blamed on other integrations.

## What Changes

- **Source states are left alone.** The EnergyScore and Cost sensors read the energy and price states into local numbers and stop overwriting the source entities' states (issue 122).
- **A failed update keeps the history.** If processing a sample fails, the stored prices and energy readings stay usable and the next update continues from them.
- **Zero total usage is insufficient data.** When all usage in the window is 0, the EnergyScore sensor reports like any other insufficient-data case, instead of failing with a division error every update.
- **A source without a unit is handled.** The Cost sensor then has no unit and logs why, instead of failing on every read and update.
- **A missing Cost entity is skipped.** The savings sensor skips the update, with a log line, when the Cost sensor is not registered yet.

Out of scope, kept as known issues: the :50 sampling, sub-hourly prices, the 100 score on no data, the counter-reset edge cases after a discarded reading or a gap, the restored text state, and the negative-price cost state class (issue 120).

## Capabilities

### New Capabilities
<!-- None. -->

### Modified Capabilities
- `energyscore-sensor`: source states are left untouched, a failed update keeps the history, zero total usage counts as insufficient data.
- `cost-sensor`: source states are left untouched, a source without a unit gives no unit instead of an error.
- `potential-savings-sensor`: an unregistered Cost sensor skips the update.

## Impact

- `custom_components/energyscore/sensor.py` only.
- Existing tests are expected to keep passing. New tests are needed for the failed update, zero usage, a unit-less source, and a missing Cost entity.
- No change to entity IDs, unique IDs, attributes or configuration.
