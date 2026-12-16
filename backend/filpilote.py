#!/usr/bin/env python
# -*- coding: utf-8 -*-

from cleep.common import CATEGORIES, RENDERERS
from cleep.core import CleepRenderer
from cleep.exception import CommandError
from cleep.profiles.thermostatprofile import ThermostatProfile

__all__ = ["Filpilote"]


class Filpilote(CleepRenderer):
    """
    Filpilote application
    """

    MODULE_AUTHOR = "Cleep"
    MODULE_VERSION = "2.0.0"
    MODULE_DEPS = ["gpios"]
    MODULE_DESCRIPTION = "Control your home heaters using french fil-pilote way"
    MODULE_LONGDESCRIPTION = (
        "Control DIY fil-pilote heater circuits from Cleep.<br>"
        "Create areas (zones), assign two GPIOs per line, and switch between "
        "comfort / eco / anti-frost / stop modes.<br>"
        "Depends on the <b>gpios</b> application. Circuit side uses 220&nbsp;V — "
        "follow the README wiring and safety notes."
    )
    MODULE_TAGS = ["heater", "pilote", "fil", "chauffage"]
    MODULE_CATEGORY = CATEGORIES.HOMEAUTOMATION
    MODULE_COUNTRY = "FR"
    MODULE_URLINFO = "https://github.com/CleepDevice/cleepapp-filpilote"
    MODULE_URLHELP = "https://github.com/CleepDevice/cleepapp-filpilote/wiki"
    MODULE_URLSITE = "https://fr.wikipedia.org/wiki/Chauffage_%C3%A9lectrique#Fil_pilote"
    MODULE_URLBUGS = "https://github.com/CleepDevice/cleepapp-filpilote/issues"

    MODULE_CONFIG_FILE = "filpilote.conf"
    DEFAULT_CONFIG = {}

    RENDERER_TYPE = RENDERERS.HOMEAUTOMATION
    RENDERER_PROFILES = [ThermostatProfile]

    MODE_ANTIFROST = "ANTIFROST"
    MODE_COMFORT = "COMFORT"
    MODE_ECO = "ECO"
    MODE_STOP = "STOP"
    MODES = [MODE_ANTIFROST, MODE_COMFORT, MODE_ECO, MODE_STOP]

    MODE_CONFIGS = {
        "ANTIFROST": {
            "gpio1": True,
            "gpio2": False,
        },
        "COMFORT": {
            "gpio1": False,
            "gpio2": False,
        },
        "ECO": {
            "gpio1": True,
            "gpio2": True,
        },
        "STOP": {
            "gpio1": False,
            "gpio2": True,
        },
    }

    def __init__(self, bootstrap, debug_enabled):
        """
        Constructor

        Args:
            bootstrap (dict): bootstrap objects
            debug_enabled: debug status
        """
        CleepRenderer.__init__(self, bootstrap, debug_enabled)

    def _on_start(self):
        """
        Re-apply stored modes to GPIOs after boot (gpios app is ready).
        """
        for area in self._get_devices().values():
            if not self.__apply_mode(area["mode"], area):
                self.logger.error(
                    'Unable to restore mode "%s" for area "%s" at start',
                    area.get("mode"),
                    area.get("name"),
                )

    def on_render(self, profile_name, profile_values):
        """
        Renderer received profile

        Args:
            profile_name (str): rendered profile name
            profile_values (dict): profile values
        """
        if profile_name == "ThermostatProfile":
            device = self._get_device(profile_values["device_uuid"])
            if not device:
                # device is surely not handled by this application
                return

            if profile_values["mode"] == ThermostatProfile.MODE_STOP:
                mode = self.MODE_STOP
            elif profile_values["mode"] == ThermostatProfile.MODE_ECO:
                mode = self.MODE_ECO
            elif profile_values["mode"] == ThermostatProfile.MODE_ANTIFROST:
                mode = self.MODE_ANTIFROST
            elif profile_values["mode"] in [
                ThermostatProfile.MODE_COMFORT1,
                ThermostatProfile.MODE_COMFORT2,
                ThermostatProfile.MODE_COMFORT3,
            ]:
                mode = self.MODE_COMFORT
            else:
                self.logger.warning(
                    'Unsupported thermostat mode "%s" for device "%s"',
                    profile_values.get("mode"),
                    profile_values.get("device_uuid"),
                )
                return

            self.set_mode(device["uuid"], mode)

    def __get_area_by_name(self, area_name):
        """
        Return specified area

        Args:
            area_name (str): area name

        Returns:
            dict: area if found
            None: if area not found
        """
        devices = self._get_devices()
        found = list(filter(lambda dev: dev["name"] == area_name, devices.values()))
        return found[0] if len(found) == 1 else None

    def add_area(self, area_name, gpio1, gpio2):
        """
        Add area. Typically ground floors heaters are separated from floor heaters, an area controls one fil-pilote line.

        Args:
            area_name (str): name of area
            gpio1 (str): first gpio (GPIOX)
            gpio2 (str): second gpio (GPIOX)

        Returns:
            dict: created area::

            {
                area_name (str): name of area
                gpio1 (str): gpio1
                gpio2 (str): gpio2
                mode (str): area mode (STOP)
                uuid (str): device uuid
            }

        """
        self._check_parameters(
            [
                {
                    "name": "area_name",
                    "value": area_name,
                    "type": str,
                    "validator": lambda val: self.__get_area_by_name(val) is None,
                    "message": "Area name is already in use",
                },
                {
                    "name": "gpio1",
                    "value": gpio1,
                    "type": str,
                    "empty": True,
                    "validator": lambda val: isinstance(val, str) and len(val) > 0,
                    "message": "gpio1 is missing",
                },
                {
                    "name": "gpio2",
                    "value": gpio2,
                    "type": str,
                    "empty": True,
                    "validator": lambda val: isinstance(val, str) and len(val) > 0 and val != gpio1,
                    "message": "gpio2 is missing or identical to gpio1",
                },
            ]
        )

        area = {
            "type": "filpilotearea",
            "name": area_name,
            "mode": self.MODE_STOP,
        }

        # save gpios
        gpio1_data = self.__save_gpio_in_gpios(area_name, gpio1, 1, area)
        area.update({"gpio1": gpio1_data})
        gpio2_data = self.__save_gpio_in_gpios(area_name, gpio2, 2, area)
        area.update({"gpio2": gpio2_data})

        # save area
        added_area = self._add_device(area)
        if added_area is None:
            self.__delete_gpio_in_gpios(gpio1_data, 1)
            self.__delete_gpio_in_gpios(gpio2_data, 2)
            raise CommandError("Unable to save new area")

        # Apply default STOP mode on hardware
        if not self.__apply_mode(self.MODE_STOP, added_area):
            self.logger.error(
                'Area "%s" saved but unable to apply initial STOP mode on GPIOs',
                area_name,
            )

        return added_area

    def delete_area(self, area_uuid):
        """
        Delete specified area

        Args:
            area_uuid (str): area uuid

        Returns:
            bool: True if area deleted successfully
        """
        self._check_parameters(
            [
                {
                    "name": "area_uuid",
                    "value": area_uuid,
                    "type": str,
                    "validator": lambda uuid: self._get_device(uuid) is not None,
                    "message": "Specified area does not exist",
                }
            ]
        )

        area = self._get_device(area_uuid)

        # Delete area first so a failure leaves GPIOs intact (avoids orphaned area refs)
        if not self._delete_device(area["uuid"]):
            raise CommandError("Unable to delete area")

        self.__delete_gpio_in_gpios(area["gpio1"], 1)
        self.__delete_gpio_in_gpios(area["gpio2"], 2)

        return True

    def set_mode(self, area_uuid, mode):
        """
        Set area mode

        Args:
            area_uuid (str): area uuid
            mode (str): new mode

        Returns:
            bool: True if mode set successfully

        Raises:
            CommandError: if mode cannot be applied on GPIOs
        """
        self._check_parameters(
            [
                {
                    "name": "area_uuid",
                    "value": area_uuid,
                    "type": str,
                    "validator": lambda uuid: self._get_device(uuid) is not None,
                    "message": "Specified area does not exist",
                },
                {
                    "name": "mode",
                    "value": mode,
                    "type": str,
                    "validator": lambda val: val in self.MODES,
                    "message": "Specified mode does not exist",
                },
            ]
        )

        area = self._get_device(area_uuid)
        previous_mode = area["mode"]
        if not self._update_device(area["uuid"], {"mode": mode}):
            raise CommandError(f'Unable to set mode {mode} for {area["name"]}')

        if not self.__apply_mode(mode, area):
            self._update_device(area["uuid"], {"mode": previous_mode})
            # Best-effort restore previous GPIO state after a partial apply
            self.__apply_mode(previous_mode, area)
            raise CommandError(f'Unable to apply mode {mode} for {area["name"]}')
        return True

    def __apply_mode(self, mode, area):
        """
        Apply specified mode for area

        Args:
            mode (str): mode to apply (Filpilote.MODE_XXX)
            area (dict): area object

        Returns:
            bool: True if mode applied successfully
        """
        mode_config = self.MODE_CONFIGS[mode]

        gpio_command = "turn_on" if mode_config["gpio1"] else "turn_off"
        gpio_uuid = area["gpio1"]["uuid"]
        resp1 = self.send_command(gpio_command, "gpios", {"device_uuid": gpio_uuid})
        if resp1.error:
            self.logger.error(
                'Error executing "%s" command for gpio1 "%s" from area "%s"',
                gpio_command,
                gpio_uuid,
                area["name"],
            )
            return False

        gpio_command = "turn_on" if mode_config["gpio2"] else "turn_off"
        gpio_uuid = area["gpio2"]["uuid"]
        resp2 = self.send_command(gpio_command, "gpios", {"device_uuid": gpio_uuid})
        if resp2.error:
            self.logger.error(
                'Error executing "%s" command for gpio2 "%s" from area "%s"',
                gpio_command,
                gpio_uuid,
                area["name"],
            )
            return False

        self.logger.info('Mode "%s" applying for area "%s"', mode, area["name"])
        return True

    def __save_gpio_in_gpios(self, area_name, gpio, gpio_index, area):
        """
        Save gpio in gpios app

        Args:
            area_name (str): area name
            gpio (str): gpio (GPIOX)
            gpio_index (number): gpio index (1 or 2)
            area (dict): current area data. Used to delete previous gpio if error occured
        """
        data = {
            "name": f"filpilote_{area_name}_gpio{gpio_index}",
            "gpio": gpio,
            "mode": "output",
            "keep": True,
            "inverted": False,
        }

        resp = self.send_command("add_gpio", "gpios", data)
        if resp.error:
            self.logger.error("Unable to add gpio%s: %s", gpio_index, resp.message)
            if "gpio1" in area:
                self.__delete_gpio_in_gpios(area["gpio1"], 1)
            raise CommandError(resp.message)

        return resp.data

    def __delete_gpio_in_gpios(self, gpio, gpio_index):
        """
        Delete specified gpio in gpios app

        Args:
            gpio (dict): gpio data as returned by gpios app
            gpio_index (number): area gpio index

        Returns:
            bool: True if gpio deleted successfully
        """
        resp = self.send_command("delete_gpio", "gpios", {"device_uuid": gpio["uuid"]})
        if resp.error:
            self.logger.warning('Error deleting gpio%s "%s" on gpios app', gpio_index, gpio["uuid"])
            return False
        return True
