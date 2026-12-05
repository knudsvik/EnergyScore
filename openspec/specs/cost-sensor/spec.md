# cost-sensor Specification

## Purpose

Defines the Cost sensor: a running total of what the monitored energy has cost since midnight, calculated from the energy used between updates and the price at the time of each update.

## Requirements

### Requirement: Sensor identity and presentation
The sensor SHALL be named "<instance name> Cost", use the unique ID "<instance unique ID>_cost", and be a total-increasing measurement that resets daily.

#### Scenario: Sensor for an instance named Boiler
- **WHEN** an instance named "Boiler" is set up
- **THEN** a sensor named "Boiler Cost" exists

### Requirement: Incremental cost accumulation
On each update the sensor SHALL compute the energy used since the previous reading and add the energy used multiplied by the current price to its state, rounded to two decimals. Source states SHALL be rounded to two decimals first. The sensor SHALL NOT change the states of the energy or price entities.

#### Scenario: Consumption between two updates
- **WHEN** the energy reading rises by 0.5 kWh and the current price is 2.00
- **THEN** the cost state increases by 1.00

#### Scenario: First reading after startup
- **WHEN** only one reading exists and no previous reading can be restored
- **THEN** the state is not changed

#### Scenario: Source states left untouched
- **WHEN** the sensor reads the energy and price entities
- **THEN** they keep the states they published, with no extra state change recorded for them

### Requirement: Meter reset handling
When the new energy reading is lower than the previous reading, the energy used SHALL be taken as the new reading.

#### Scenario: Energy meter resets to zero
- **WHEN** the previous reading was 12.0 and the new reading is 0.3
- **THEN** the energy used is 0.3

### Requirement: Daily reset
When the previous and new readings fall on different calendar dates, or the state is empty, the state SHALL be set to the cost of the latest increment instead of being added to the earlier total.

#### Scenario: First update after midnight
- **WHEN** the previous reading was at 23:50 and the new reading at 00:05, and the state was 40.00
- **THEN** the state becomes the cost of that increment only

### Requirement: Unit of measurement
The sensor SHALL use the currency part of the price entity's unit when the price unit has the form "<currency>/<unit>" and the unit matches the energy entity's unit, and both source entities are registered. Otherwise it SHALL have no unit and log the reason, and the sensor SHALL keep updating normally.

#### Scenario: EUR per kWh price
- **WHEN** the price unit is `EUR/kWh` and the energy unit is `kWh`
- **THEN** the cost unit is `EUR`

#### Scenario: Mismatched units
- **WHEN** the price unit is `EUR/MWh` and the energy unit is `kWh`
- **THEN** the cost sensor has no unit

#### Scenario: Source entity without a unit
- **WHEN** both entities are registered but the price or energy entity has no unit of measurement
- **THEN** the cost sensor has no unit, the reason is logged, and the sensor still updates and writes its state

### Requirement: Unavailable or invalid sources
When the energy or price entity is unavailable or unknown, the update SHALL be skipped. When a source state is non-numeric, the error SHALL be logged and the state left unchanged.

#### Scenario: Energy entity unknown
- **WHEN** the energy entity's state is `unknown`
- **THEN** the cost state is unchanged

### Requirement: Restore after restart
On startup the sensor SHALL restore its state and last energy reading when the previous update was on the current date, and SHALL start at 0 when it was on another date. It SHALL restore a missing unit from the previous state.

#### Scenario: Restart on the same day
- **WHEN** Home Assistant restarts and the last update was today
- **THEN** the previous cost total and last reading are restored

#### Scenario: Restart on a later day
- **WHEN** the last update was yesterday
- **THEN** the state starts at 0

### Requirement: Attributes
The sensor SHALL expose `last_updated` and `last_updated_energy`, the last energy reading keyed by ISO timestamp.

#### Scenario: Attributes after update
- **WHEN** an update completes
- **THEN** only the latest energy reading is kept in `last_updated_energy`
