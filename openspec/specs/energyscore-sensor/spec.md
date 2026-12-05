# energyscore-sensor Specification

## Purpose

Defines the EnergyScore sensor: a percentage from 0 to 100 describing how well energy use over a rolling window was matched to cheap hours. 100 means all energy was used in the cheapest hour, 0 means all in the most expensive.

## Requirements

### Requirement: Sensor identity and presentation
The sensor SHALL be named "<instance name> EnergyScore", report its state in percent as a measurement, and use the instance's unique ID as its own unique ID.

#### Scenario: Sensor for an instance named Boiler
- **WHEN** an instance named "Boiler" is set up
- **THEN** a sensor named "Boiler EnergyScore" exists with unit `%`

### Requirement: Hourly sampling
On every update the sensor SHALL read the current energy and price states, round each to two decimals, and store them under the current clock hour. A later sample in the same hour SHALL replace an earlier one.

#### Scenario: Several updates in one hour
- **WHEN** the sensor updates at 12:10, 12:20 and 12:50
- **THEN** only the 12:50 energy and price values are kept for the 12:00 hour

#### Scenario: Known issue - sample is end-of-hour
- **WHEN** hourly usage is derived
- **THEN** it is the difference between the last samples of consecutive hours (about :50 to :50), not between exact hour boundaries

#### Scenario: Known issue - source states are overwritten
- **WHEN** a sample is read
- **THEN** the source entities' own state objects are replaced in place with rounded numeric values, which other consumers of those entities can see

### Requirement: Hourly energy usage
Usage for an hour SHALL be the difference between the stored energy readings for that hour and the previous hour. An hour with no stored previous hour SHALL have no usage value.

#### Scenario: Increasing meter
- **WHEN** the stored readings are 10.0 for 11:00 and 12.5 for 12:00
- **THEN** usage for 12:00 is 2.5

#### Scenario: First hour after setup
- **WHEN** only one hour has been stored
- **THEN** no usage value exists for it

### Requirement: Counter resets
When an energy reading is lower than the previous hour's reading, the sensor SHALL accept the lower value only if the source's state class is `total_increasing`, or is `total` with a `last_reset` attribute. In that case the usage for the hour is the new reading itself.

#### Scenario: Utility meter resets
- **WHEN** the source is `total_increasing`, previous reading was 8.0 and the new reading is 0.5
- **THEN** usage for the hour is 0.5

#### Scenario: Declining value without reset support
- **WHEN** the reading declines and the source is not `total_increasing` nor `total` with `last_reset`
- **THEN** a warning is logged and the hour is stored with an empty (None) energy reading, so it has no usage value

#### Scenario: Known issue - decline after a gap is not checked
- **WHEN** the previous hour has no stored reading and the new reading is lower than the last known one
- **THEN** the state class is not checked and the lower value is accepted as is

#### Scenario: Known issue - hour after a discarded reading
- **WHEN** the previous hour's reading was discarded as above
- **THEN** the following hour's usage equals its entire reading, not a difference

### Requirement: Energy threshold
Hours whose usage is below the configured energy threshold SHALL be excluded from the score calculation entirely, including from the energy total used for weighting.

#### Scenario: Standby usage ignored
- **WHEN** the threshold is 0.1 kWh and an hour used 0.05 kWh
- **THEN** that hour does not contribute to the score or to the energy total

### Requirement: Rolling window
The sensor SHALL score only data from the configured number of rolling hours (default 24, minimum 2, maximum 168) and SHALL discard older price and energy data.

#### Scenario: Shorter window
- **WHEN** rolling hours is 6
- **THEN** only the last 6 hours of prices and usage affect the score

### Requirement: Score calculation
Within the window, each hour's price SHALL be scaled so the cheapest hour is 1 and the most expensive is 0 (all 1 if prices are equal). Each hour's usage SHALL be scaled to its share of total usage. The score SHALL be the sum over hours that have both a price and a usage of price scale times usage share, multiplied by 100 and truncated to an integer.

#### Scenario: All energy in the cheapest hour
- **WHEN** all usage falls in the cheapest hour of the window
- **THEN** the score is 100

#### Scenario: All energy in the most expensive hour
- **WHEN** all usage falls in the most expensive hour of the window
- **THEN** the score is 0

#### Scenario: Equal prices
- **WHEN** all prices in the window are equal
- **THEN** the score is 100

#### Scenario: Known issue - zero total usage
- **WHEN** every hour in the window has usage 0 (for example a meter that reset to 0 and stayed idle) but the stored readings are not all identical
- **THEN** the calculation fails with a division error, which is logged each update, and the previous score is kept

### Requirement: Quality attribute
The sensor SHALL expose a `quality` attribute equal to the lesser of the number of hours with a price and the number of hours with a usage, divided by the rolling hours, rounded to two decimals.

#### Scenario: 18 of 24 hours available
- **WHEN** rolling hours is 24 and 18 hours have both price and usage
- **THEN** quality is 0.75

#### Scenario: Threshold lowers quality
- **WHEN** a high energy threshold removes hours from the usage
- **THEN** those hours do not count towards quality, so quality can drop to 0 even though prices exist

#### Scenario: Hours without a usage value
- **WHEN** an hour has no usage value, such as the first hour after setup or an hour after a discarded reading
- **THEN** it does not count towards quality

### Requirement: Insufficient data state
When quality is 0, or all stored energy readings are identical, the sensor SHALL report 100. The initial state before any update SHALL also be 100.

#### Scenario: Known issue - no data scores perfect
- **WHEN** the integration has just been set up and has a single sample
- **THEN** the state is 100 and quality is 0

### Requirement: Unavailable or invalid sources
When the energy or price entity is unavailable or unknown, the update SHALL be skipped and the state left unchanged. When a source state is non-numeric or the update fails, the error SHALL be logged and the state left unchanged.

#### Scenario: Price entity unavailable
- **WHEN** the price entity's state is `unavailable`
- **THEN** no sample is stored and the previous score is kept

#### Scenario: Non-numeric energy state
- **WHEN** the energy entity reports `abc`
- **THEN** an error is logged and the previous score is kept

#### Scenario: Known issue - failure while processing discards history
- **WHEN** an error occurs after a sample was added, for example a malformed `last_reset` attribute or the division error above
- **THEN** the stored hourly prices and energy readings are not written back in a reusable form, and the next update starts with empty history, so the score reads 100 with quality 0 until the window refills

### Requirement: Attributes
The sensor SHALL expose the energy entity ID, the price entity ID, `quality`, the stored hourly energy readings (`total_energy`), the stored hourly prices (`price`) keyed by ISO timestamp, and `last_updated`.

#### Scenario: Attributes after an update
- **WHEN** an update completes successfully
- **THEN** `last_updated` is set and `total_energy` and `price` contain timestamped hourly values

### Requirement: Restore after restart
On startup the sensor SHALL restore its last state, `total_energy`, `price`, `last_updated` and `quality` when a previous state exists and is not unknown or unavailable. Otherwise it SHALL start with the initial state.

#### Scenario: Restart with prior state
- **WHEN** Home Assistant restarts and a valid prior state exists
- **THEN** the score and the stored hourly data are restored

#### Scenario: No prior state
- **WHEN** no prior state exists
- **THEN** the sensor starts at 100 with empty data

#### Scenario: Known issue - restored state is text
- **WHEN** the score is restored
- **THEN** it is restored as the stored text (for example "85") and not as a number, until the first successful update
