import pytest

from core.config_model import ConfigKeyDefinition, validate_catalog_value


def test_validate_int_range():
    d = ConfigKeyDefinition(
        key="max_players",
        section="Session",
        label="Max Players",
        key_type="int",
        default=100,
        ui_control="slider",
        description="",
        min_value=20,
        max_value=200,
    )
    assert validate_catalog_value(d, 120) == 120
    with pytest.raises(ValueError):
        validate_catalog_value(d, 5)


def test_validate_enum():
    d = ConfigKeyDefinition(
        key="database",
        section="Runtime",
        label="Database",
        key_type="enum",
        default="Local",
        ui_control="dropdown",
        description="",
        enum_values=["Local", "Remote"],
    )
    assert validate_catalog_value(d, "Remote") == "Remote"
    with pytest.raises(ValueError):
        validate_catalog_value(d, "Other")

