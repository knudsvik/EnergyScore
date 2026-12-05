# potential-savings-sensor Specification

## Purpose

Defines the Potential Savings sensor: how much less today's energy would have cost had all of it been used in the cheapest hour observed so far today.

## Requirements

### Requirement: Sensor identity and presentation
The sensor SHALL be named "<instance name> Potential Savings", use the unique ID "<instance unique ID>_potential_savings", report a measurement, and use the same unit as the instance's Cost sensor.

#### Scenario: Sensor for an instance named Boiler
- **WHEN** an instance named "Boiler" is set up
- **THEN** a sensor named "Boiler Potential Savings" exists

### Requirement: Daily price and energy tracking
The sensor SHALL record the price under the current clock hour, keep only prices from the current date, and accumulate the energy used today from consecutive readings (a lower reading is treated as a meter reset). Energy today SHALL restart when readings span a date change.

#### Scenario: Prices from yesterday
- **WHEN** a new day begins
- **THEN** prices from the previous date are dropped

### Requirement: Cost scenarios
The sensor SHALL expose `minimum_cost`, `average_cost` and `maximum_cost`: energy used today multiplied by the lowest, mean and highest price recorded today, each rounded to two decimals, plus `energy_today`.

#### Scenario: Two recorded hourly prices
- **WHEN** prices recorded today are 1.0 and 3.0 and energy today is 10
- **THEN** minimum_cost is 10.00, average_cost 20.00 and maximum_cost 30.00

### Requirement: Savings value
The state SHALL be the Cost sensor's current value minus `minimum_cost`, rounded to two decimals, and never below 0. The sensor SHALL NOT change the states of the Cost, energy or price entities.

#### Scenario: Actual cost above the minimum
- **WHEN** cost is 25.00 and minimum_cost is 10.00
- **THEN** the state is 15.00

#### Scenario: Actual cost below the minimum
- **WHEN** cost is 8.00 and minimum_cost is 10.00
- **THEN** the state is 0

#### Scenario: Cost value from a previous day
- **WHEN** the Cost sensor was last updated on an earlier date
- **THEN** its value is treated as 0, and the Cost sensor's own state is left as it is

#### Scenario: Source states left untouched
- **WHEN** the savings sensor updates
- **THEN** the Cost, energy and price entities keep the states they published

#### Scenario: Known issue - minimum limited to observed hours
- **WHEN** only some hours of today have been observed
- **THEN** the minimum price is taken from those hours, not from the whole day's price curve

### Requirement: Quality attribute
The sensor SHALL expose a `quality` attribute equal to the number of hours with a recorded price today divided by the number of hours elapsed today (current hour plus one), rounded to two decimals.

#### Scenario: Price recorded for 12 of 24 hours late in the day
- **WHEN** the clock reads 23:30 and 12 hours have prices
- **THEN** quality is 0.5

### Requirement: Unavailable or invalid sources
The sensor SHALL skip the update when the Cost, energy or price state is unavailable or unknown, or when the Cost sensor is not registered yet, and SHALL log an error and skip when a state is non-numeric. It SHALL also not change its state when no energy use can yet be computed or no price has been recorded.

#### Scenario: Cost sensor unavailable
- **WHEN** the Cost sensor is `unavailable`
- **THEN** the savings state is unchanged

#### Scenario: Cost sensor not yet registered
- **WHEN** the update runs before the Cost sensor is registered
- **THEN** the update is skipped with a log message, the state is unchanged, and no error is raised

### Requirement: Restore after restart
On startup the sensor SHALL restore its state and attributes when the previous update was on the current date, and SHALL start at 0 otherwise. It SHALL restore a missing unit from the previous state.

#### Scenario: Restart on the same day
- **WHEN** Home Assistant restarts and the last update was today
- **THEN** state, prices, energy today and quality are restored

#### Scenario: Restart on a later day
- **WHEN** the last update was on an earlier date
- **THEN** the state starts at 0
