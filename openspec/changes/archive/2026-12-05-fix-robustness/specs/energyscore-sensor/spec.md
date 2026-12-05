# Spec Delta

## MODIFIED Requirements

### Requirement: Hourly sampling
On every update the sensor SHALL read the current energy and price states, round each to two decimals, and store them under the current clock hour. A later sample in the same hour SHALL replace an earlier one. The sensor SHALL NOT change the states of the energy or price entities.

#### Scenario: Several updates in one hour
- **WHEN** the sensor updates at 12:10, 12:20 and 12:50
- **THEN** only the 12:50 energy and price values are kept for the 12:00 hour

#### Scenario: Source states left untouched
- **WHEN** a sample is read
- **THEN** the energy and price entities keep the states they published, with no extra state change recorded for them

#### Scenario: Known issue - sample is end-of-hour
- **WHEN** hourly usage is derived
- **THEN** it is the difference between the last samples of consecutive hours (about :50 to :50), not between exact hour boundaries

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

### Requirement: Insufficient data state
When quality is 0, all stored energy readings are identical, or the total usage in the window is 0, the sensor SHALL report 100. The initial state before any update SHALL also be 100.

#### Scenario: Known issue - no data scores perfect
- **WHEN** the integration has just been set up and has a single sample
- **THEN** the state is 100 and quality is 0

#### Scenario: Zero total usage
- **WHEN** every hour in the window has usage 0, for example a meter that reset to 0 and stayed idle, while the stored readings are not all identical
- **THEN** the state is 100, no error is logged, and the sensor keeps updating normally

### Requirement: Unavailable or invalid sources
When the energy or price entity is unavailable or unknown, the update SHALL be skipped and the state left unchanged. When a source state is non-numeric or the update fails, the error SHALL be logged and the state left unchanged. A failed update SHALL NOT discard the stored prices and energy readings.

#### Scenario: Price entity unavailable
- **WHEN** the price entity's state is `unavailable`
- **THEN** no sample is stored and the previous score is kept

#### Scenario: Non-numeric energy state
- **WHEN** the energy entity reports `abc`
- **THEN** an error is logged and the previous score is kept

#### Scenario: Failure while processing keeps history
- **WHEN** an error occurs after a sample was added, for example a malformed `last_reset` attribute
- **THEN** the error is logged, the previous score is kept, and the stored hourly prices and energy readings are still there for the next update
