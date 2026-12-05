# Spec Delta

## MODIFIED Requirements

### Requirement: Unavailable or invalid sources
The sensor SHALL skip the update when the Cost, energy or price state is unavailable or unknown, or when the Cost sensor is not registered yet, and SHALL log an error and skip when a state is non-numeric. It SHALL also not change its state when no energy use can yet be computed or no price has been recorded.

#### Scenario: Cost sensor unavailable
- **WHEN** the Cost sensor is `unavailable`
- **THEN** the savings state is unchanged

#### Scenario: Cost sensor not yet registered
- **WHEN** the update runs before the Cost sensor is registered
- **THEN** the update is skipped with a log message, the state is unchanged, and no error is raised
