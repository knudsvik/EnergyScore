# Spec Delta

## MODIFIED Requirements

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
