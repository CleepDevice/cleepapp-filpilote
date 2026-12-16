#!/usr/bin/env python
# -*- coding: utf-8 -*-
import logging
import unittest
from unittest.mock import Mock, patch

from cleep.exception import (
    CommandError,
    InvalidParameter,
)
from cleep.libs.tests import session

from backend.filpilote import Filpilote


class TestFilpilote(unittest.TestCase):
    GPIO1 = {
        "uuid": "814c9416-cdb7-4a8d-b52c-21bfa87f86f2",
        "name": "gpio1",
        "gpio": "GPIO1",
        "mode": "output",
        "type": "gpio",
        "subtype": "output",
        "pin": 1,
    }
    GPIO2 = {
        "uuid": "814c9416-cdb7-4a8d-b52c-21bfa87f86f4",
        "name": "gpio2",
        "gpio": "GPIO2",
        "mode": "output",
        "type": "gpio",
        "subtype": "output",
        "pin": 2,
    }
    THERMOSTAT_EVENT_ECO = {"device_uuid": "123-456-789", "mode": "eco"}
    THERMOSTAT_EVENT_STOP = {"device_uuid": "123-456-789", "mode": "stop"}
    THERMOSTAT_EVENT_ANTIFROST = {"device_uuid": "123-456-789", "mode": "antifrost"}
    THERMOSTAT_EVENT_COMFORT1 = {"device_uuid": "123-456-789", "mode": "comfort1"}
    THERMOSTAT_EVENT_COMFORT2 = {"device_uuid": "123-456-789", "mode": "comfort2"}
    THERMOSTAT_EVENT_COMFORT3 = {"device_uuid": "123-456-789", "mode": "comfort3"}
    THERMOSTAT_EVENT_UNKNOWN = {"device_uuid": "123-456-789", "mode": "unknown"}

    def setUp(self):
        logging.basicConfig(
            level=logging.FATAL,
            format="%(asctime)s %(name)s:%(lineno)d %(levelname)s : %(message)s",
        )
        self.session = session.TestSession(self)

    def tearDown(self):
        # clean session
        self.session.clean()

    def init(self, start=True, mock_on_start=True):
        self.module = self.session.setup(Filpilote, mock_on_start=mock_on_start)

        add_gpio_mock = self.session.make_mock_command("add_gpio", side_effect=[self.GPIO1, self.GPIO2])
        self.session.add_mock_command(add_gpio_mock)
        delete_gpio_mock = self.session.make_mock_command("delete_gpio")
        self.session.add_mock_command(delete_gpio_mock)
        turn_on_mock = self.session.make_mock_command("turn_on")
        self.session.add_mock_command(turn_on_mock)
        turn_off_mock = self.session.make_mock_command("turn_off")
        self.session.add_mock_command(turn_off_mock)
        get_assigned_gpios_mock = self.session.make_mock_command("get_assigned_gpios", ["GPIO3"])
        self.session.add_mock_command(get_assigned_gpios_mock)

        if start:
            self.session.start_module(self.module)

    def _area_payload(self, name="firstfloor"):
        return {
            "type": "filpilotearea",
            "name": name,
            "mode": Filpilote.MODE_STOP,
            "gpio1": self.GPIO1,
            "gpio2": self.GPIO2,
            "uuid": "area-uuid-1",
        }

    def test_on_start_reapplies_modes(self):
        self.init(start=False, mock_on_start=False)
        area = self._area_payload()
        area["mode"] = Filpilote.MODE_ECO
        self.module._get_devices = Mock(return_value={area["uuid"]: area})
        self.module._Filpilote__apply_mode = Mock(return_value=True)

        self.session.start_module(self.module)

        self.module._Filpilote__apply_mode.assert_called_once_with(Filpilote.MODE_ECO, area)

    def test_on_start_logs_when_apply_fails(self):
        self.init(start=False, mock_on_start=False)
        area = self._area_payload()
        area["mode"] = Filpilote.MODE_ECO
        self.module._get_devices = Mock(return_value={area["uuid"]: area})
        self.module._Filpilote__apply_mode = Mock(return_value=False)
        self.module.logger = Mock()

        self.session.start_module(self.module)

        self.module.logger.error.assert_called()

    def test_on_render_mode_eco(self):
        self.init()
        self.module._get_device = Mock(return_value={"uuid": "123-456-789"})
        self.module.set_mode = Mock()

        self.module.on_render("ThermostatProfile", self.THERMOSTAT_EVENT_ECO)

        self.module.set_mode.assert_called_with("123-456-789", Filpilote.MODE_ECO)

    def test_on_render_mode_stop(self):
        self.init()
        self.module._get_device = Mock(return_value={"uuid": "123-456-789"})
        self.module.set_mode = Mock()

        self.module.on_render("ThermostatProfile", self.THERMOSTAT_EVENT_STOP)

        self.module.set_mode.assert_called_with("123-456-789", Filpilote.MODE_STOP)

    def test_on_render_mode_antifrost(self):
        self.init()
        self.module._get_device = Mock(return_value={"uuid": "123-456-789"})
        self.module.set_mode = Mock()

        self.module.on_render("ThermostatProfile", self.THERMOSTAT_EVENT_ANTIFROST)

        self.module.set_mode.assert_called_with("123-456-789", Filpilote.MODE_ANTIFROST)

    def test_on_render_mode_comfort(self):
        self.init()
        self.module._get_device = Mock(return_value={"uuid": "123-456-789"})
        self.module.set_mode = Mock()

        self.module.on_render("ThermostatProfile", self.THERMOSTAT_EVENT_COMFORT1)
        self.module.set_mode.assert_called_with("123-456-789", Filpilote.MODE_COMFORT)

        self.module.on_render("ThermostatProfile", self.THERMOSTAT_EVENT_COMFORT2)
        self.module.set_mode.assert_called_with("123-456-789", Filpilote.MODE_COMFORT)

        self.module.on_render("ThermostatProfile", self.THERMOSTAT_EVENT_COMFORT3)
        self.module.set_mode.assert_called_with("123-456-789", Filpilote.MODE_COMFORT)

    def test_on_render_unknown_device(self):
        self.init()
        self.module._get_device = Mock(return_value=None)
        self.module.set_mode = Mock()

        self.module.on_render("ThermostatProfile", self.THERMOSTAT_EVENT_ECO)

        self.module.set_mode.assert_not_called()

    def test_on_render_unsupported_mode(self):
        self.init()
        self.module._get_device = Mock(return_value={"uuid": "123-456-789"})
        self.module.set_mode = Mock()
        self.module.logger = Mock()

        self.module.on_render("ThermostatProfile", self.THERMOSTAT_EVENT_UNKNOWN)

        self.module.set_mode.assert_not_called()
        self.module.logger.warning.assert_called()

    def test_on_render_other_profile(self):
        self.init()
        self.module._get_device = Mock()
        self.module.set_mode = Mock()

        self.module.on_render("OtherProfile", self.THERMOSTAT_EVENT_ECO)

        self.module._get_device.assert_not_called()
        self.module.set_mode.assert_not_called()

    def test_add_area(self):
        self.init()
        expected = self._area_payload()
        self.module._add_device = Mock(return_value=expected)

        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")
        logging.debug("Created area: %s", area)

        self.module._add_device.assert_called_once_with(
            {
                "type": "filpilotearea",
                "name": "firstfloor",
                "mode": Filpilote.MODE_STOP,
                "gpio1": self.GPIO1,
                "gpio2": self.GPIO2,
            }
        )
        self.session.assert_command_called_with(
            "add_gpio",
            {
                "name": "filpilote_firstfloor_gpio1",
                "gpio": "GPIO1",
                "mode": "output",
                "keep": True,
                "inverted": False,
            },
        )
        self.session.assert_command_called_with(
            "add_gpio",
            {
                "name": "filpilote_firstfloor_gpio2",
                "gpio": "GPIO2",
                "mode": "output",
                "keep": True,
                "inverted": False,
            },
        )
        # Initial STOP mode applied on hardware
        self.session.assert_command_called_with("turn_off", {"device_uuid": self.GPIO1["uuid"]})
        self.session.assert_command_called_with("turn_on", {"device_uuid": self.GPIO2["uuid"]})
        self.assertDictEqual(area, expected)

    def test_add_area_should_delete_gpio1_gpio2_if_add_device_failed(self):
        self.init()
        self.module._add_device = Mock(return_value=None)

        with self.assertRaises(CommandError) as cm:
            self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        self.assertEqual(cm.exception.message, "Unable to save new area")
        self.session.assert_command_called_with("delete_gpio", {"device_uuid": self.GPIO1["uuid"]})
        self.session.assert_command_called_with("delete_gpio", {"device_uuid": self.GPIO2["uuid"]})

    def test_add_area_should_delete_gpio1_if_gpio2_reservation_failed(self):
        self.init()
        self.session.set_mock_command_response("add_gpio", side_effect=[self.GPIO1, session.CommandFailure("Error GPIO2")])
        self.module._add_device = Mock()

        with self.assertRaises(CommandError) as cm:
            self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        self.assertEqual(cm.exception.message, "Error GPIO2")
        self.session.assert_command_called_with("delete_gpio", {"device_uuid": self.GPIO1["uuid"]})
        self.module._add_device.assert_not_called()

    def test_add_area_name_already_used(self):
        self.init()

        self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        with self.assertRaises(InvalidParameter) as cm:
            self.module.add_area("firstfloor", "GPIO1", "GPIO2")
        self.assertEqual(cm.exception.message, "Area name is already in use")

    def test_add_area_missing_gpio1(self):
        self.init()

        with self.assertRaises(InvalidParameter) as cm:
            self.module.add_area("firstfloor", "", "GPIO2")
        self.assertEqual(cm.exception.message, "gpio1 is missing")

    def test_add_area_missing_gpio2(self):
        self.init()

        with self.assertRaises(InvalidParameter) as cm:
            self.module.add_area("firstfloor", "GPIO1", "")
        self.assertEqual(cm.exception.message, "gpio2 is missing or identical to gpio1")

    def test_add_area_identical_gpios(self):
        self.init()

        with self.assertRaises(InvalidParameter) as cm:
            self.module.add_area("firstfloor", "GPIO1", "GPIO1")
        self.assertEqual(cm.exception.message, "gpio2 is missing or identical to gpio1")

    def test_add_area_logs_when_initial_stop_fails(self):
        self.init()
        expected = self._area_payload()
        self.module._add_device = Mock(return_value=expected)
        self.module._Filpilote__apply_mode = Mock(return_value=False)
        self.module.logger = Mock()

        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        self.assertDictEqual(area, expected)
        self.module.logger.error.assert_called()

    def test_delete_area(self):
        self.init()
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")
        logging.debug("Created area %s", area)

        response = self.module.delete_area(area["uuid"])
        logging.debug("Response: %s", response)

        self.assertTrue(response)
        self.session.assert_command_called_with("delete_gpio", {"device_uuid": self.GPIO1["uuid"]})
        self.session.assert_command_called_with("delete_gpio", {"device_uuid": self.GPIO2["uuid"]})

    def test_delete_area_unknown_area_name(self):
        self.init()

        with self.assertRaises(InvalidParameter) as cm:
            self.module.delete_area("a-uuid")
        self.assertEqual(cm.exception.message, "Specified area does not exist")

    def test_delete_area_should_not_failed_if_gpio_deletion_failed(self):
        self.init()
        self.session.set_mock_command_failed("delete_gpio")
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        response = self.module.delete_area(area["uuid"])
        logging.debug("Response: %s", response)

        self.assertTrue(response)

    def test_delete_area_should_throw_error_if_area_deletion_failed(self):
        self.init()
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")
        self.module._delete_device = Mock(return_value=False)

        with self.assertRaises(CommandError) as cm:
            self.module.delete_area(area["uuid"])
        self.assertEqual(cm.exception.message, "Unable to delete area")
        # GPIOs must stay reserved when area delete fails
        self.session.assert_command_not_called("delete_gpio")

    def test_set_mode_eco(self):
        self.init()
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        response = self.module.set_mode(area["uuid"], self.module.MODE_ECO)

        self.assertTrue(response)
        device = self.module._get_device(area["uuid"])
        self.assertEqual(device["mode"], self.module.MODE_ECO)
        self.session.assert_command_called_with("turn_on", {"device_uuid": self.GPIO1["uuid"]})
        self.session.assert_command_called_with("turn_on", {"device_uuid": self.GPIO2["uuid"]})

    def test_set_mode_antifrost(self):
        self.init()
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        response = self.module.set_mode(area["uuid"], self.module.MODE_ANTIFROST)

        self.assertTrue(response)
        device = self.module._get_device(area["uuid"])
        self.assertEqual(device["mode"], self.module.MODE_ANTIFROST)
        self.session.assert_command_called_with("turn_on", {"device_uuid": self.GPIO1["uuid"]})
        self.session.assert_command_called_with("turn_off", {"device_uuid": self.GPIO2["uuid"]})

    def test_set_mode_comfort(self):
        self.init()
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        response = self.module.set_mode(area["uuid"], self.module.MODE_COMFORT)

        self.assertTrue(response)
        device = self.module._get_device(area["uuid"])
        self.assertEqual(device["mode"], self.module.MODE_COMFORT)
        self.session.assert_command_called_with("turn_off", {"device_uuid": self.GPIO1["uuid"]})
        self.session.assert_command_called_with("turn_off", {"device_uuid": self.GPIO2["uuid"]})

    def test_set_mode_stop(self):
        self.init()
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        response = self.module.set_mode(area["uuid"], self.module.MODE_STOP)

        self.assertTrue(response)
        device = self.module._get_device(area["uuid"])
        self.assertEqual(device["mode"], self.module.MODE_STOP)
        self.session.assert_command_called_with("turn_off", {"device_uuid": self.GPIO1["uuid"]})
        self.session.assert_command_called_with("turn_on", {"device_uuid": self.GPIO2["uuid"]})

    def test_set_mode_invalid_params(self):
        self.init()

        with self.assertRaises(InvalidParameter) as cm:
            self.module.set_mode("an.uuid", self.module.MODE_ECO)
        self.assertEqual(cm.exception.message, "Specified area does not exist")

        self.module._get_device = Mock(return_value={})
        with self.assertRaises(InvalidParameter) as cm:
            self.module.set_mode("an.uuid", "amode")
        self.assertEqual(cm.exception.message, "Specified mode does not exist")

    def test_set_mode_update_device_failed_should_raise_exception(self):
        self.init()
        self.module._update_device = Mock(return_value=False)
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")

        with self.assertRaises(CommandError) as cm:
            self.module.set_mode(area["uuid"], self.module.MODE_ECO)

        self.assertEqual(cm.exception.message, f"Unable to set mode ECO for {area['name']}")

    def test_set_mode_raises_if_gpio1_attribution_failed_and_restore_previous_mode(self):
        self.init()
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")
        previous_mode = area["mode"]
        self.session.set_mock_command_failed("turn_on")

        with self.assertRaises(CommandError) as cm:
            self.module.set_mode(area["uuid"], self.module.MODE_ECO)

        self.assertIn("Unable to apply mode ECO", cm.exception.message)
        device = self.module._get_device(area["uuid"])
        self.assertEqual(device["mode"], previous_mode)

    def test_set_mode_raises_if_gpio2_attribution_failed_and_restore_previous_mode(self):
        self.init()
        area = self.module.add_area("firstfloor", "GPIO1", "GPIO2")
        previous_mode = area["mode"]
        self.session.set_mock_command_response("turn_on", side_effect=["ok", session.CommandFailure("GPIO2 failed")])

        with self.assertRaises(CommandError) as cm:
            self.module.set_mode(area["uuid"], self.module.MODE_ECO)

        self.assertIn("Unable to apply mode ECO", cm.exception.message)
        device = self.module._get_device(area["uuid"])
        self.assertEqual(device["mode"], previous_mode)

    def test_apply_mode_gpio1_error_returns_false(self):
        self.init()
        area = self._area_payload()
        self.session.set_mock_command_failed("turn_off")
        self.module.logger = Mock()

        result = self.module._Filpilote__apply_mode(Filpilote.MODE_STOP, area)

        self.assertFalse(result)
        self.module.logger.error.assert_called()
        self.assertIn("gpio1", self.module.logger.error.call_args[0][0])

    def test_apply_mode_gpio2_error_returns_false(self):
        self.init()
        area = self._area_payload()
        self.session.set_mock_command_response("turn_off", side_effect=["ok"])
        self.session.set_mock_command_failed("turn_on")
        self.module.logger = Mock()

        result = self.module._Filpilote__apply_mode(Filpilote.MODE_STOP, area)

        self.assertFalse(result)
        self.module.logger.error.assert_called()
        self.assertIn("gpio2", self.module.logger.error.call_args[0][0])


# do not remove code below, otherwise tests won't run
if __name__ == "__main__":
    unittest.main()
