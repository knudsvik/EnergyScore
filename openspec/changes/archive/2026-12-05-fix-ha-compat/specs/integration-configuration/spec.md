# Spec Delta

## MODIFIED Requirements

### Requirement: Sensors per instance
Each configured instance SHALL provide three sensors: EnergyScore, Cost and Potential Savings, all attached to one device.

#### Scenario: Instance created
- **WHEN** an instance is configured
- **THEN** the EnergyScore, Cost and Potential Savings sensors are added

#### Scenario: Shared device name
- **WHEN** the three sensors register under the shared device
- **THEN** the device is named after the instance name, whichever sensor registers first
