"""
Sensor tests for EnergyScore
Neat testing in groups: https://github.com/home-assistant/core/blob/dev/tests/components/group/test_sensor.py
"""

import copy
import datetime
from unittest.mock import PropertyMock, patch
import pytest

from freezegun import freeze_time
from homeassistant.components import sensor
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
import homeassistant.helpers.entity_registry as er
from homeassistant.helpers.entity import get_unit_of_measurement
from homeassistant.setup import async_setup_component
from homeassistant.util import dt
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    mock_restore_cache,
)

from custom_components.energyscore import config_flow
from custom_components.energyscore.const import ENERGY, PRICES, QUALITY
from custom_components.energyscore.sensor import (
    SCAN_INTERVAL,
    normalise_energy,
    normalise_price,
    Cost,
)

from .const import (
    EMPTY_DICT,
    ENERGY_DICT,
    PRICE_DICT,
    SAME_PRICE_DICT,
    VALID_CONFIG,
    VALID_CONFIG_2,
    TEST_PARAMS,
)


@pytest.fixture
def cost_state():
    """Control the value that the Cost sensor reports.

    The Cost entity writes its own state on every update, so a test cannot set
    sensor.<name>_cost directly. Set `cost_state.return_value` instead.
    """
    with patch.object(Cost, "state", new_callable=PropertyMock) as mock:
        mock.return_value = None
        yield mock


async def test_new_config(hass: HomeAssistant, caplog) -> None:
    """Testing a default setup of an energyscore sensor"""
    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()

    entity_reg = er.async_get(hass)

    # EnergyScore
    state = hass.states.get("sensor.my_mock_es_energyscore")
    assert state
    assert state.state == "100"
    assert len(state.attributes) == 10
    assert state.attributes.get("unit_of_measurement") == "%"
    assert state.attributes.get("state_class") == sensor.SensorStateClass.MEASUREMENT
    assert state.attributes.get("energy_entity") == "sensor.energy"
    assert state.attributes.get("price_entity") == "sensor.electricity_price"
    assert state.attributes.get("quality") == 0
    assert state.attributes.get("total_energy") == {}
    assert state.attributes.get("price") == {}
    assert state.attributes.get("last_updated") is None
    assert state.attributes.get("icon") == "mdi:speedometer"
    assert state.attributes.get("friendly_name") == "My Mock ES EnergyScore"
    assert (
        entity_reg.async_get("sensor.my_mock_es_energyscore").unique_id == "Testing123"
    )

    # Cost sensor
    state = hass.states.get("sensor.my_mock_es_cost")
    assert state
    assert state.state == "unknown"  # Init None
    assert len(state.attributes) == 5
    assert state.attributes.get("unit_of_measurement") == None
    assert (
        state.attributes.get("state_class") == sensor.SensorStateClass.TOTAL_INCREASING
    )
    assert state.attributes.get("last_updated_energy") == {}
    assert state.attributes.get("icon") == "mdi:currency-eur"
    assert state.attributes.get("last_updated") is None
    assert state.attributes.get("friendly_name") == "My Mock ES Cost"
    assert (
        "Cannot provide unit of measurement for My Mock ES Cost since the source sensors are not available"
        in caplog.text
    )
    assert entity_reg.async_get("sensor.my_mock_es_cost").unique_id == "Testing123_cost"

    # Potential sensor
    state = hass.states.get("sensor.my_mock_es_potential_savings")
    assert state
    assert state.state == "unknown"
    assert len(state.attributes) == 11
    assert state.attributes.get("unit_of_measurement") == None
    assert state.attributes.get("state_class") == sensor.SensorStateClass.MEASUREMENT
    assert state.attributes.get("icon") == "mdi:piggy-bank"
    assert state.attributes.get("average_cost") == None
    assert state.attributes.get("maximum_cost") == None
    assert state.attributes.get("minimum_cost") == None
    assert state.attributes.get("energy_today") == None
    assert state.attributes.get("last_updated_energy") == {}
    assert state.attributes.get("last_updated") is None
    assert state.attributes.get("price") == {}
    assert state.attributes.get("quality") is None
    assert state.attributes.get("friendly_name") == "My Mock ES Potential Savings"
    assert (
        entity_reg.async_get("sensor.my_mock_es_potential_savings").unique_id
        == "Testing123_potential_savings"
    )


async def test_multiple_config(hass: HomeAssistant) -> None:
    """Tests that multiple yaml configs can be setup"""

    assert await async_setup_component(hass, "sensor", VALID_CONFIG_2)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.my_alternative_es_energyscore")
    assert hass.states.get("sensor.my_alternative_es_cost")
    assert hass.states.get("sensor.my_alternative_es_potential_savings")

    assert hass.states.get("sensor.my_mock_es_energyscore")
    assert hass.states.get("sensor.my_mock_es_cost")
    assert hass.states.get("sensor.my_mock_es_potential_savings")


async def test_unique_id(hass: HomeAssistant, caplog) -> None:
    """Testing a default setup without unique_id"""

    CONFIG = copy.deepcopy(VALID_CONFIG)
    CONFIG["sensor"].pop("unique_id")

    assert await async_setup_component(hass, "sensor", CONFIG)
    await hass.async_block_till_done()

    assert "required key 'unique_id' not provided" in caplog.text


def test_normalisation() -> None:
    """Test the normalisation function"""
    assert normalise_price(PRICE_DICT[0]) == PRICE_DICT[1]
    assert normalise_price(EMPTY_DICT[0]) == EMPTY_DICT[1]
    assert normalise_price(SAME_PRICE_DICT[0]) == SAME_PRICE_DICT[1]
    assert normalise_energy(ENERGY_DICT[0]) == ENERGY_DICT[1]
    assert normalise_energy(EMPTY_DICT[0]) == EMPTY_DICT[1]


# TODO: Test energy_calc functions


async def test_update_energyscore_sensor(hass: HomeAssistant, caplog) -> None:
    """Test the update of energyscore by moving time"""

    initial_datetime = dt.parse_datetime("2022-09-18 21:08:44+01:00")

    STATES = [100, 100, 90]
    QUALITIES = [0, 0.04, 0.08]

    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        for hour in range(0, 3):
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour]["energy"])
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour]["price"]
            )
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            state = hass.states.get("sensor.my_mock_es_energyscore")
            assert state.state == str(STATES[hour])
            assert state.attributes[QUALITY] == QUALITIES[hour]
            if hour == 0:
                assert (
                    "My Mock ES EnergyScore - Not able to calculate energy use in the last 24 hours"
                    in caplog.text
                )
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))

        # Check that old data is purged:
        assert "2022-09-18T13:00:00-0700" in state.attributes.get("total_energy")
        assert "2022-09-18T13:00:00-0700" in state.attributes.get("price")
        frozen_datetime.tick(delta=datetime.timedelta(hours=21))
        hass.states.async_set("sensor.energy", 178.3)
        hass.states.async_set("sensor.electricity_price", 1.32)
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert "2022-09-18T13:00:00-0700" not in state.attributes.get("price")
        # 1 extra hour of energy data is kept to be able to calculate energy usage
        frozen_datetime.tick(delta=datetime.timedelta(hours=1))
        hass.states.async_set("sensor.energy", 190)
        hass.states.async_set("sensor.electricity_price", 1)
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert "2022-09-18T13:00:00-0700" not in state.attributes.get("total_energy")


async def test_update_cost_sensor(hass: HomeAssistant) -> None:
    """Test the update of cost sensor by moving time"""

    initial_datetime = dt.parse_datetime("2022-09-18 21:08:44-07:00")

    # The cost should reset at midnight
    COST = ["unknown", 0.08, 0.23, 0.0, 0.22, 5.64, 7.27, 8.19]

    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        for hour in range(0, 5):
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour]["energy"])
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour]["price"]
            )
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            state = hass.states.get("sensor.my_mock_es_cost")
            assert state.state == str(COST[hour])
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))

        # Testing resetting energy sensors (hour 30 is resetting):
        for hour in [5, 6, 7]:
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour + 24]["energy"])
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour + 24]["price"]
            )
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            state = hass.states.get("sensor.my_mock_es_cost")
            assert state.state == str(COST[hour])
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))


async def test_update_savings_sensor(hass: HomeAssistant, cost_state) -> None:
    """Test the update of potential savings sensor by moving time"""

    initial_datetime = dt.parse_datetime("2022-09-18 19:08:44-07:00")

    # Since they are async, can't know which sensor updates first, so hardcoding cost
    # Last reading after midnight to check reseting
    COST = [0, 0.08, 0.23, 0.23, 0.45, 0.18, 5.44, 7.08, 7.99]

    # The savings should reset at midnight (hour 5)
    RESULT = [
        {"avg": None, "max": None, "min": None, "potential": "unknown"},
        {"avg": 0.2, "max": 0.32, "min": 0.08, "potential": 0.0},
        {"avg": 0.39, "max": 0.72, "min": 0.18, "potential": 0.05},
        {"avg": 0.43, "max": 0.72, "min": 0.18, "potential": 0.05},
        {"avg": 0.66, "max": 1.12, "min": 0.28, "potential": 0.17},
        {"avg": 0.18, "max": 0.18, "min": 0.18, "potential": 0.0},
        {"avg": 5.77, "max": 6.12, "min": 5.42, "potential": 0.02},
        {"avg": 10.94, "max": 20.26, "min": 5.9, "potential": 1.18},
        {"avg": 15.37, "max": 27.53, "min": 6.1, "potential": 1.89},
    ]

    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        for hour in range(0, 6):
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour]["energy"])
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour]["price"]
            )
            cost_state.return_value = COST[hour]
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            state = hass.states.get("sensor.my_mock_es_potential_savings")
            assert state.state == str(RESULT[hour]["potential"])
            assert state.attributes.get("average_cost") == RESULT[hour]["avg"]
            assert state.attributes.get("maximum_cost") == RESULT[hour]["max"]
            assert state.attributes.get("minimum_cost") == RESULT[hour]["min"]
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))

        # Testing resetting energy sensors (hour 30 is resetting):
        for hour in [6, 7, 8]:
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour + 23]["energy"])
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour + 23]["price"]
            )
            cost_state.return_value = COST[hour]
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            state = hass.states.get("sensor.my_mock_es_potential_savings")
            assert state.state == str(RESULT[hour]["potential"])
            assert state.attributes.get("average_cost") == RESULT[hour]["avg"]
            assert state.attributes.get("maximum_cost") == RESULT[hour]["max"]
            assert state.attributes.get("minimum_cost") == RESULT[hour]["min"]
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))


async def test_update_savings_sensor_cost_midnight(hass: HomeAssistant, caplog) -> None:
    """Test the update of potential savings when the cost is not updated after midnight"""

    initial_datetime = dt.parse_datetime("2022-09-18 23:18:44-07:00")

    # The cost sensor updates before the savings sensor and is therefore picked up
    # at once. By hand (price 0.4 until 23:48, then 0.1; cost 0.32, 0.72, 0.72, 0.82):
    # 23:38 energy today 1.0 -> 0.72 - 0.4 * 1.0 = 0.32
    # 23:48 no new energy      -> 0.72 - 0.4 * 1.0 = 0.32
    # 23:58 energy today 2.0   -> 0.82 - 0.1 * 2.0 = 0.62
    RESULT = [
        "unknown",  # 23:18 - No energy usage and no cost yet
        "unknown",  # 23:28 - First cost calc, but no energy usage for potential yet
        0.32,  # 23:38 - First time the potential can be calculated
        0.32,  # 23:48
        0.62,  # 23:58
        0,  # 00:08 - Cost from previous day is used in potential - Should be emitted
    ]

    cost_updates = {"skip": False}
    original_cost_update = Cost.async_update

    async def cost_update(self):
        """Let the cost sensor skip its update, as if it had not run yet"""
        if not cost_updates["skip"]:
            await original_cost_update(self)

    with patch.object(Cost, "async_update", cost_update):
        with freeze_time(initial_datetime) as frozen_datetime:
            assert await async_setup_component(hass, "sensor", VALID_CONFIG)
            await hass.async_block_till_done()

            for update in range(0, 6):
                # The cost sensor does not update after midnight
                cost_updates["skip"] = update == 5
                hass.states.async_set("sensor.energy", TEST_PARAMS[update]["energy"])
                if update < 4:
                    price = TEST_PARAMS[0]["price"]
                else:
                    price = TEST_PARAMS[1]["price"]
                hass.states.async_set("sensor.electricity_price", price)
                async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
                await hass.async_block_till_done()

                state = hass.states.get("sensor.my_mock_es_potential_savings")
                assert state.state == str(RESULT[update])
                frozen_datetime.tick(delta=datetime.timedelta(minutes=10))
            assert "My Mock ES Potential Savings - Updated cost to 0" in caplog.text


async def test_unavailable_sources(hass: HomeAssistant, caplog, cost_state) -> None:
    """Testing unavailable or unknown price or energy sensors"""
    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()

    for state in [STATE_UNAVAILABLE, STATE_UNKNOWN]:
        hass.states.async_set("sensor.energy", 24321.4)
        hass.states.async_set("sensor.electricity_price", state)
        cost_state.return_value = 23.2
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        assert f"My Mock ES EnergyScore - Price data is {state}" in caplog.text
        assert f"My Mock ES Cost - Price data is {state}" in caplog.text
        assert f"Potential data cannot be updated, state is {state}" in caplog.text

        hass.states.async_set("sensor.energy", state)
        hass.states.async_set("sensor.electricity_price", 0.42)
        cost_state.return_value = 23.2
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        assert f"My Mock ES EnergyScore - Energy data is {state}" in caplog.text
        assert f"My Mock ES Cost - Energy data is {state}" in caplog.text
        assert f"Potential data cannot be updated, state is {state}" in caplog.text

        hass.states.async_set("sensor.energy", 24321.4)
        hass.states.async_set("sensor.electricity_price", 0.42)
        cost_state.return_value = state
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        assert f"Potential data cannot be updated, state is {state}" in caplog.text


async def test_all_sources_unavailable(hass: HomeAssistant, caplog, cost_state) -> None:
    """Testing if both sources are unavailable or unknown (new caplog)"""
    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()

    for state in [STATE_UNAVAILABLE, STATE_UNKNOWN]:
        hass.states.async_set("sensor.energy", state)
        hass.states.async_set("sensor.electricity_price", state)
        cost_state.return_value = state
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        assert f"My Mock ES EnergyScore - Energy data is {state}" in caplog.text
        assert f"My Mock ES EnergyScore - Price data is {state}" in caplog.text
        assert f"My Mock ES Cost - Energy data is {state}" in caplog.text
        assert f"My Mock ES Cost - Price data is {state}" in caplog.text
        assert f"Potential data cannot be updated, state is {state}" in caplog.text


async def test_no_sources(hass: HomeAssistant, caplog) -> None:
    """Testing to catch no source excpetion"""
    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
    await hass.async_block_till_done()
    assert (
        f"My Mock ES EnergyScore - Could not fetch price and energy data" in caplog.text
    )
    assert f"My Mock ES Cost - Could not fetch price and energy data" in caplog.text


async def test_non_numeric_source_state(hass: HomeAssistant, caplog, cost_state) -> None:
    """Testing to catch non-numeric excpetion"""
    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()
    hass.states.async_set("sensor.energy", 123.4)
    hass.states.async_set("sensor.electricity_price", "text")
    cost_state.return_value = 12.2
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
    await hass.async_block_till_done()
    for i in ["EnergyScore", "Cost", "Potential Savings"]:
        assert f"My Mock ES {i} - Possibly non-numeric source state" in caplog.text


async def test_restore_energyscore(hass: HomeAssistant, caplog) -> None:
    """Testing restoring EnergyScore sensor state and attributes
    Inspired by code in core/tests/helpers/test_restore_state.py
    """
    mock_restore_cache(
        hass,
        [
            State(
                "sensor.my_mock_es_energyscore",
                "38",  # HA restores states as strings
                attributes={
                    "energy_entity": "sensor.restored_energy",
                    "price_entity": "sensor.restored_price",
                    "quality": 0.12,
                    "total_energy": {"2022-09-18T13:00:00-0700": 122.39},
                    "price": {"2022-09-18T13:00:00-0700": 0.99},
                    "icon": "mdi:home-assistant",
                    "friendly_name": "New fancy name",
                    "last_updated": "2020-12-01T20:50:53.131803+01:00",
                },
            )
        ],
    )

    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()
    assert "Restored My Mock ES EnergyScore" in caplog.text

    # Assert restored data
    state = hass.states.get("sensor.my_mock_es_energyscore")
    assert state.state == "38"
    assert state.attributes.get("quality") == 0.12
    assert state.attributes.get("total_energy") == {"2022-09-18T13:00:00-0700": 122.39}
    assert state.attributes.get("price") == {"2022-09-18T13:00:00-0700": 0.99}
    assert state.attributes.get("last_updated") == "2020-12-01T20:50:53.131803+01:00"

    # Following attributes are saved, but not restored, so should still be the default
    assert state.attributes.get("energy_entity") == "sensor.energy"
    assert state.attributes.get("price_entity") == "sensor.electricity_price"
    assert state.attributes.get("friendly_name") == "My Mock ES EnergyScore"
    assert state.attributes.get("icon") == "mdi:speedometer"


@pytest.mark.parametrize("case", ["same day", "another day", "another uom"])
async def test_restore_cost(hass: HomeAssistant, caplog, case) -> None:
    """Testing restoring cost sensor state and attributes"""

    initial_datetime = dt.parse_datetime("2022-09-18 21:08:44+01:00")
    if case == "another day":
        initial_datetime = dt.parse_datetime("2022-09-23 04:23:24+01:00")

    with freeze_time(initial_datetime) as frozen_datetime:
        mock_restore_cache(
            hass,
            [
                State(
                    "sensor.my_mock_es_cost",
                    "2.33",  # HA restores states as strings
                    attributes={
                        "last_updated_energy": {"2022-09-18 11:10:44-07:00": 4.2},
                        "last_updated": "2022-09-18 11:10:44-07:00",
                        "unit_of_measurement": "NOK",
                    },
                )
            ],
        )

        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        # Assert restored data
        state = hass.states.get("sensor.my_mock_es_cost")

        assert state.attributes.get("last_updated") == dt.parse_datetime(
            "2022-09-18 11:10:44-07:00"
        )

        assert get_unit_of_measurement(hass, "sensor.my_mock_es_cost") == "NOK"

        if case == "same day":
            assert "Restored My Mock ES Cost" in caplog.text
            assert state.state == "2.33"
            assert state.attributes.get("last_updated_energy") == {
                "2022-09-18 11:10:44-07:00": 4.2
            }
        elif case == "another day":
            assert "Restored My Mock ES Cost" not in caplog.text
            assert state.state == "0"
        elif case == "another uom":  # UoM is updated even when restoring another UoM
            entity_reg = er.async_get(hass)
            for entity in ["electricity_price", "energy"]:
                entity_reg.async_get_or_create(
                    "sensor", "test", entity, suggested_object_id=entity
                )
            hass.states.async_set(
                "sensor.electricity_price",
                1.22,
                attributes={"unit_of_measurement": "EUR/kWh"},
            )
            hass.states.async_set(
                "sensor.energy", 2.22, attributes={"unit_of_measurement": "kWh"}
            )
            await hass.async_block_till_done()
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            assert get_unit_of_measurement(hass, "sensor.my_mock_es_cost") == "EUR"


@pytest.mark.parametrize("case", ["same day", "another day", "another uom"])
async def test_restore_potential(hass: HomeAssistant, caplog, case) -> None:
    """Testing restoring potential sensor state and attributes"""

    initial_datetime = dt.parse_datetime("2022-09-18 21:08:44+01:00")
    if case == "another day":
        initial_datetime = dt.parse_datetime("2022-09-23 04:23:24+01:00")

    # now = dt.now()
    # now_str = now.strftime("%Y-%m-%dT%H:%M:%S%z")
    with freeze_time(initial_datetime) as frozen_datetime:
        mock_restore_cache(
            hass,
            [
                State(
                    "sensor.my_mock_es_potential_savings",
                    "3.33",  # HA restores states as strings
                    attributes={
                        "average_cost": 1.13,
                        "maximum_cost": 5.34,
                        "minimum_cost": 0.23,
                        "energy_today": 13.1,
                        "last_updated_energy": {"2022-09-18T11:10:44-07:00": 4.2},
                        "last_updated": dt.parse_datetime("2022-09-18 11:10:44-07:00"),
                        "price": {"2022-09-18T13:00:00-0700": 0.99},
                        "quality": 0.76,
                        "unit_of_measurement": "NOK",
                    },
                )
            ],
        )

        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()
        assert "Restored My Mock ES Potential Savings" in caplog.text

        # Assert restored data
        state = hass.states.get("sensor.my_mock_es_potential_savings")
        assert state.attributes.get("last_updated") == dt.parse_datetime(
            "2022-09-18 11:10:44-07:00"
        )
        assert (
            get_unit_of_measurement(hass, "sensor.my_mock_es_potential_savings")
            == "NOK"
        )
        if case == "same day":
            assert state.state == "3.33"
            assert state.attributes.get("average_cost") == 1.13
            assert state.attributes.get("maximum_cost") == 5.34
            assert state.attributes.get("minimum_cost") == 0.23
            assert state.attributes.get("energy_today") == 13.1
            assert state.attributes.get("quality") == 0.76

            assert state.attributes.get("last_updated_energy") == {
                "2022-09-18T11:10:44-07:00": 4.2
            }
            assert state.attributes.get("price") == {"2022-09-18T13:00:00-0700": 0.99}
        elif case == "another day":
            assert state.state == "0"
            assert state.attributes.get("average_cost") is None
            assert state.attributes.get("maximum_cost") is None
            assert state.attributes.get("minimum_cost") is None
            assert state.attributes.get("energy_today") is None
            assert state.attributes.get("quality") is None
            assert state.attributes.get("last_updated_energy") == {}
            assert state.attributes.get("price") == {}
        elif case == "another uom":
            entity_reg = er.async_get(hass)
            for entity in ["electricity_price", "energy"]:
                entity_reg.async_get_or_create(
                    "sensor", "test", entity, suggested_object_id=entity
                )
            hass.states.async_set(
                "sensor.electricity_price",
                1.22,
                attributes={"unit_of_measurement": "EUR/kWh"},
            )
            hass.states.async_set(
                "sensor.energy", 2.22, attributes={"unit_of_measurement": "kWh"}
            )
            await hass.async_block_till_done()

            # Update cost (and create EUR UoM)
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()

            # Update potential with new cost UoM
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()

            assert (
                get_unit_of_measurement(hass, "sensor.my_mock_es_potential_savings")
                == "EUR"
            )


async def test_declining_energy_energyscore(hass, caplog):
    """Testing that energyscore handles energy sensors that declines"""

    initial_datetime = dt.parse_datetime("2021-12-31 22:08:44-08:00")

    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        # Initial setup with three hours to get real score
        for hour in [27, 28, 29]:
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour]["price"]
            )
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour]["energy"])
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert state.state == "62"
        assert state.attributes.get("quality") == 0.08

        # Case state_class measurement
        hass.states.async_set(
            "sensor.energy",
            TEST_PARAMS[30]["energy"],
            attributes={
                "state_class": sensor.SensorStateClass.MEASUREMENT,
            },
        )
        hass.states.async_set("sensor.electricity_price", TEST_PARAMS[30]["price"])
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert state.state == "81"
        assert state.attributes.get("quality") == 0.08
        assert (
            "My Mock ES EnergyScore - The energy entity's state class is measurement. Please change energy entity to a total/total_increasing, or fix the current energy entity state class."
            in caplog.text
        )

        # Case state_class None, replacing data without state class first
        hass.states.async_set("sensor.energy", TEST_PARAMS[30]["energy"])
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert state.state == "81"
        assert (
            "My Mock ES EnergyScore - The energy entity's state class is None. Please change energy entity to a total/total_increasing, or fix the current energy entity state class."
            in caplog.text
        )

        # Case state_class total but no reset
        hass.states.async_set(
            "sensor.energy",
            TEST_PARAMS[30]["energy"],
            attributes={
                "state_class": sensor.SensorStateClass.TOTAL,
            },
        )
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert state.state == "81"
        assert state.attributes.get("quality") == 0.08
        assert (
            "My Mock ES EnergyScore - The energy entity's state class is total, but there is no last_reset attribute to confirm that the sensor is expected to decline the value."
            in caplog.text
        )

        # Case state_class: total_increasing
        hass.states.async_set(
            "sensor.energy",
            TEST_PARAMS[30]["energy"],
            attributes={"state_class": sensor.SensorStateClass.TOTAL_INCREASING},
        )
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert state.state == "32"
        assert state.attributes.get("quality") == 0.12

        # Case state_class: total and last_reset
        hass.states.async_set(
            "sensor.energy",
            TEST_PARAMS[30]["energy"],
            attributes={
                "state_class": sensor.SensorStateClass.TOTAL,
                "last_reset": "2022-01-01 00:00:53-08:00",
            },
        )
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert state.state == "32"
        assert state.attributes.get("quality") == 0.12


async def test_quality_energyscore(hass: HomeAssistant) -> None:
    """Test that the quality attribute is behaving correctly for EnergyScore"""

    initial_datetime = dt.parse_datetime("2022-09-18 21:08:44+01:00")

    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        for hour in range(1, 27):
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour]["energy"])
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour]["price"]
            )
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            state = hass.states.get("sensor.my_mock_es_energyscore")
            if hour >= 25:
                assert state.attributes[QUALITY] == 1
            else:
                assert state.attributes[QUALITY] == round((hour - 1) / 24, 2)
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))

        # Advance 10 minute slots to verify all parts of an hour:
        for part_hour in range(1, 6):
            frozen_datetime.tick(delta=datetime.timedelta(minutes=10))
            hass.states.async_set(
                "sensor.energy", TEST_PARAMS[hour]["energy"] + part_hour
            )
            hass.states.async_set("sensor.electricity_price", part_hour)
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            state = hass.states.get("sensor.my_mock_es_energyscore")
            assert state.attributes[QUALITY] == 1


async def test_quality_potential_savings(hass: HomeAssistant, cost_state) -> None:
    """Test that the quality attribute is behaving correctly for Potential sensor"""

    initial_datetime = dt.parse_datetime("2022-09-18 20:08:44-07:00")

    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        for hour in range(0, 30):
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour]["energy"])
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour]["price"]
            )
            cost_state.return_value = hour
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            state = hass.states.get("sensor.my_mock_es_potential_savings")
            if hour == 0:
                assert state.attributes[QUALITY] == None
            elif 1 <= hour < 4:  # To midnight
                assert state.attributes[QUALITY] == round(
                    (hour + 1) / (dt.now().hour + 1), 2
                )
            else:
                assert state.attributes[QUALITY] == 1
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))


async def test_energy_treshold(hass: HomeAssistant) -> None:
    """Test that the treshold function is working as intended"""

    CONFIG = copy.deepcopy(VALID_CONFIG)
    CONFIG["sensor"]["energy_treshold"] = 0.14

    initial_datetime = dt.parse_datetime("2022-09-18 21:08:44+01:00")
    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", CONFIG)
        await hass.async_block_till_done()

        for hour in range(0, 7):
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour]["energy"])
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour]["price"]
            )
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))

        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert state.state == "71"
        assert state.attributes[QUALITY] == 0.17


rolling_parameters = [(3, 5, 76), (4, 10, 18), (37, 40, 60)]


@pytest.mark.parametrize("rolling_hours, hours, score", rolling_parameters)
async def test_rolling_hours(hass: HomeAssistant, rolling_hours, hours, score) -> None:
    """Test that the rolling hours functiton is working as intended"""

    CONFIG = copy.deepcopy(VALID_CONFIG)
    CONFIG["sensor"]["rolling_hours"] = rolling_hours

    initial_datetime = dt.parse_datetime("2022-09-18 21:08:44+01:00")
    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", CONFIG)
        await hass.async_block_till_done()

        for hour in range(0, hours):
            hass.states.async_set(
                "sensor.energy",
                TEST_PARAMS[hour]["energy"],
                attributes={"state_class": sensor.SensorStateClass.TOTAL_INCREASING},
            )
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour]["price"]
            )
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))

        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert len(state.attributes[PRICES]) == rolling_hours
        assert len(state.attributes[ENERGY]) == rolling_hours + 1
        assert state.state == str(score)


@pytest.mark.parametrize("case", ["default", "low", "high"])
async def test_rolling_hours_default(hass: HomeAssistant, caplog, case) -> None:
    """Test that the default rolling hours is 24"""

    CONFIG = copy.deepcopy(VALID_CONFIG)
    if case == "low":
        CONFIG["sensor"]["rolling_hours"] = 1
    elif case == "high":
        CONFIG["sensor"]["rolling_hours"] = 170

    initial_datetime = dt.parse_datetime("2022-09-18 21:08:44+01:00")
    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", CONFIG)
        await hass.async_block_till_done()

        if case == "low":
            assert (
                "value must be at least 2 for dictionary value 'rolling_hours', got 1"
                in caplog.text
            )
        elif case == "high":
            assert (
                "value must be at most 168 for dictionary value 'rolling_hours', got 170"
                in caplog.text
            )
        elif case == "default":
            # Testing that default rolling hours is 24
            for hour in range(0, 36):
                hass.states.async_set(
                    "sensor.energy",
                    TEST_PARAMS[hour]["energy"],
                    attributes={
                        "state_class": sensor.SensorStateClass.TOTAL_INCREASING
                    },
                )
                hass.states.async_set(
                    "sensor.electricity_price", TEST_PARAMS[hour]["price"]
                )
                async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
                await hass.async_block_till_done()
                frozen_datetime.tick(delta=datetime.timedelta(hours=1))

            state = hass.states.get("sensor.my_mock_es_energyscore")
            assert len(state.attributes[PRICES]) == 24


async def test_negative_potential(hass: HomeAssistant, cost_state) -> None:
    """Tests that potential cannot become negative"""

    initial_datetime = dt.parse_datetime("2022-09-18 21:08:44+01:00")

    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        # Setting up a potential that would give negative potential (since cost = 0)
        hass.states.async_set("sensor.energy", 1.2)
        hass.states.async_set("sensor.electricity_price", 0.5)
        cost_state.return_value = 0
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()

        frozen_datetime.tick(delta=datetime.timedelta(hours=1))
        hass.states.async_set("sensor.energy", 2.8)
        hass.states.async_set("sensor.electricity_price", 1.0)
        cost_state.return_value = 0
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()

        state = hass.states.get("sensor.my_mock_es_potential_savings")
        assert float(state.state) == 0


@pytest.mark.parametrize("uom", ["NOK/kWh", "NOK", "NOK/Wh"])
async def test_uom(hass: HomeAssistant, caplog, uom: str) -> None:
    """Cost sensor picks up unit of measurement from price sensor"""

    entity_reg = er.async_get(hass)

    for entity in ["electricity_price", "energy"]:
        entity_reg.async_get_or_create(
            "sensor", "test", entity, suggested_object_id=entity
        )

    hass.states.async_set(
        "sensor.electricity_price", 1.22, attributes={"unit_of_measurement": uom}
    )
    hass.states.async_set(
        "sensor.energy", 2.22, attributes={"unit_of_measurement": "kWh"}
    )

    await hass.async_block_till_done()
    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()

    # Updating for potential savings to pick up the uom from cost
    async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
    await hass.async_block_till_done()

    state_cost = hass.states.get("sensor.my_mock_es_cost")
    state_save = hass.states.get("sensor.my_mock_es_potential_savings")
    if uom == "NOK/kWh":
        assert state_cost.attributes.get("unit_of_measurement") == "NOK"
        assert state_save.attributes.get("unit_of_measurement") == "NOK"
    elif uom == "NOK":
        assert (
            "Cannot provide unit of measurement for My Mock ES Cost since the units of measurement for price (NOK) and energy (kWh) sensors do not match"
            in caplog.text
        )
        assert state_cost.attributes.get("unit_of_measurement") == None
        assert state_save.attributes.get("unit_of_measurement") == None
    elif uom == "NOK/Wh":
        assert (
            "Cannot provide unit of measurement for My Mock ES Cost since the units of measurement for price (NOK/Wh) and energy (kWh) sensors do not match"
            in caplog.text
        )
        assert state_cost.attributes.get("unit_of_measurement") == None
        assert state_save.attributes.get("unit_of_measurement") == None


async def test_source_states_untouched(hass: HomeAssistant) -> None:
    """The sensors must not change the states of the energy and price entities"""

    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()

    hass.states.async_set("sensor.energy", "2300.887")
    hass.states.async_set("sensor.electricity_price", "0.123")
    async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.energy").state == "2300.887"
    assert hass.states.get("sensor.electricity_price").state == "0.123"


async def test_failed_update_keeps_history(hass: HomeAssistant, caplog) -> None:
    """A failing update must not discard the stored prices and energy readings"""

    initial_datetime = dt.parse_datetime("2022-09-18 19:08:44-07:00")

    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        async def update(hour: int) -> None:
            hass.states.async_set("sensor.energy", TEST_PARAMS[hour]["energy"])
            hass.states.async_set(
                "sensor.electricity_price", TEST_PARAMS[hour]["price"]
            )
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))

        for hour in range(0, 4):
            await update(hour)
        state = hass.states.get("sensor.my_mock_es_energyscore")
        history = set(state.attributes[PRICES])
        assert len(history) == 4

        # Fail while processing the fifth hour
        with patch(
            "custom_components.energyscore.sensor.normalise_price",
            side_effect=RuntimeError("test failure"),
        ):
            await update(4)
        assert "Could not process the updated data" in caplog.text
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert history <= set(state.attributes[PRICES])
        assert history <= set(state.attributes[ENERGY])

        # The next update continues from the stored history
        await update(5)
        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert len(state.attributes[PRICES]) == 6
        assert history <= set(state.attributes[PRICES])


async def test_zero_total_usage(hass: HomeAssistant, caplog) -> None:
    """A meter that reset to zero and stays idle is insufficient data, not an error"""

    initial_datetime = dt.parse_datetime("2022-09-18 19:08:44-07:00")

    with freeze_time(initial_datetime) as frozen_datetime:
        assert await async_setup_component(hass, "sensor", VALID_CONFIG)
        await hass.async_block_till_done()

        for energy in [5.0, 0.0, 0.0]:
            hass.states.async_set(
                "sensor.energy", energy, attributes={"state_class": "total_increasing"}
            )
            hass.states.async_set("sensor.electricity_price", 0.5)
            async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
            await hass.async_block_till_done()
            frozen_datetime.tick(delta=datetime.timedelta(hours=1))

        state = hass.states.get("sensor.my_mock_es_energyscore")
        assert state.state == "100"
        assert "Could not process the updated data" not in caplog.text
        assert "division" not in caplog.text


async def test_uom_source_without_unit(hass: HomeAssistant, caplog) -> None:
    """Cost sensor has no unit, but keeps working, when the sources have no unit"""

    entity_reg = er.async_get(hass)
    for entity in ["electricity_price", "energy"]:
        entity_reg.async_get_or_create(
            "sensor", "test", entity, suggested_object_id=entity
        )

    hass.states.async_set("sensor.electricity_price", 1.22)
    hass.states.async_set("sensor.energy", 2.22)
    await hass.async_block_till_done()
    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()

    async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
    await hass.async_block_till_done()
    hass.states.async_set("sensor.energy", 3.22)
    async_fire_time_changed(hass, dt.now() + 2 * SCAN_INTERVAL)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.my_mock_es_cost")
    assert state.state == "1.22"
    assert state.attributes.get("unit_of_measurement") is None
    assert (
        "Cannot provide unit of measurement for My Mock ES Cost since the units of measurement for price (None) and energy (None) sensors do not match"
        in caplog.text
    )
    assert "NoneType" not in caplog.text


async def test_savings_cost_sensor_not_registered(hass: HomeAssistant, caplog) -> None:
    """Savings skips its update when the cost sensor is not registered yet"""

    assert await async_setup_component(hass, "sensor", VALID_CONFIG)
    await hass.async_block_till_done()

    with patch.object(er.EntityRegistry, "async_get_entity_id", return_value=None):
        hass.states.async_set("sensor.energy", 2.22)
        hass.states.async_set("sensor.electricity_price", 1.22)
        async_fire_time_changed(hass, dt.now() + SCAN_INTERVAL)
        await hass.async_block_till_done()

    assert (
        "My Mock ES Potential Savings - Potential data cannot be updated, the cost sensor is not registered yet"
        in caplog.text
    )
    state = hass.states.get("sensor.my_mock_es_potential_savings")
    assert state.state == "unknown"
    assert not [record for record in caplog.records if record.levelname == "ERROR"]
