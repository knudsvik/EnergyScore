# Spec Delta

## MODIFIED Requirements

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
