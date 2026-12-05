# integration-configuration Specification

## Purpose

Defines how EnergyScore instances are created and configured, through the Home Assistant UI or YAML, and which sensors each instance provides.

## Requirements

### Requirement: Sensors per instance
Each configured instance SHALL provide three sensors: EnergyScore, Cost and Potential Savings, all attached to one device.

#### Scenario: Instance created
- **WHEN** an instance is configured
- **THEN** the EnergyScore, Cost and Potential Savings sensors are added

#### Scenario: Known issue - device name varies
- **WHEN** the three sensors register under the shared device
- **THEN** the device is named either "<name>" or "<name> EnergyScore", depending on which sensor registers first

### Requirement: Polling cadence
All sensors SHALL be refreshed every 10 minutes.

#### Scenario: Steady state
- **WHEN** an instance is running
- **THEN** each sensor updates about every 10 minutes

### Requirement: UI setup
The user SHALL be able to add an instance in the UI by providing a name, an energy entity and a price entity, both chosen from the sensor domain. The entry title SHALL be the name.

#### Scenario: Successful setup
- **WHEN** the user submits a name, an energy sensor and a price sensor
- **THEN** a config entry titled with the name is created

### Requirement: Unique ID and duplicates
The instance's unique ID SHALL be derived from the energy and price entity IDs with the `sensor.` prefix removed, in the form `ES_<energy>_<price>`. Setting up the same pair twice SHALL be aborted.

#### Scenario: Same entities configured twice
- **WHEN** the user sets up an instance with an energy and price pair that already exists
- **THEN** the flow aborts as already configured

#### Scenario: Several instances
- **WHEN** the user sets up instances with different energy entities
- **THEN** each gets its own sensors and unique IDs

### Requirement: Default options
A new UI instance SHALL start with an energy threshold of 0 and 24 rolling hours.

#### Scenario: New entry
- **WHEN** an entry is created through the UI
- **THEN** its options are threshold 0 and rolling hours 24

### Requirement: Options flow
The user SHALL be able to change the energy threshold (decimal number) and rolling hours (integer from 2 to 168) after setup. Saving options SHALL reload the entry so the new values apply.

#### Scenario: Change rolling hours
- **WHEN** the user saves rolling hours of 48
- **THEN** the entry reloads and the EnergyScore uses a 48 hour window

#### Scenario: Out-of-range rolling hours
- **WHEN** the user enters 1 or 200 rolling hours
- **THEN** the form rejects the input

### Requirement: YAML setup
Instances SHALL also be configurable as a sensor platform in YAML with required `name`, `energy_entity`, `price_entity` and `unique_id`, and optional `energy_treshold` (default 0) and `rolling_hours` (default 24, range 2 to 168).

#### Scenario: Minimal YAML
- **WHEN** a platform entry has only the four required keys
- **THEN** the three sensors are created with threshold 0 and 24 rolling hours

### Requirement: Entry migration
Version 1 config entries SHALL be migrated to version 2 by adding the default options.

#### Scenario: Old entry loaded
- **WHEN** a version 1 entry is loaded
- **THEN** it becomes version 2 with threshold 0 and rolling hours 24

### Requirement: Unload
Unloading an entry SHALL unload its sensors.

#### Scenario: Entry removed
- **WHEN** the user removes the integration instance
- **THEN** its sensors are unloaded
