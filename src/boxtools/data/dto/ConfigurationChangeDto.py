#!/usr/bin/env python3

from pathlib import PurePath

from boxtools.data.dto.PropertyDto import PropertyDto


class ConfigurationChangeDto:
    def __init__(self, configuration_file_path: PurePath):
        self.configuration_file_path = configuration_file_path
        self.properties: list[PropertyDto] = []

    def add_property_change(self, group_name: str, property_name: str, property_value: str):
        self.properties.append(PropertyDto(group_name, property_name, property_value))

    def get_changes(self) -> list[PropertyDto]:
        return self.properties
