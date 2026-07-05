"""Metadata validation against the schema registry."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from rest_framework.exceptions import ValidationError

from apps.core.metadata_schemas import get_schema


def validate_metadata(model_type: str, instrument_type: str, metadata: dict) -> dict:
    """Validate and normalise metadata against the registered schema.

    * Checks required fields are present
    * Validates types, choices, and min/max constraints
    * Applies defaults for missing optional fields
    * Strips unknown keys that are not in the schema

    Returns the cleaned metadata dict.
    Raises ``rest_framework.exceptions.ValidationError`` on problems.
    """
    schema = get_schema(model_type, instrument_type)

    # If there is no schema for this type, accept metadata as-is (free-form).
    if not schema:
        return metadata

    errors = {}
    cleaned = {}

    for field_name, field_def in schema.items():
        value = metadata.get(field_name)
        required = field_def.get("required", False)
        has_default = "default" in field_def

        # --- Missing value handling ---
        if value is None or (isinstance(value, str) and value.strip() == ""):
            if required:
                errors[field_name] = f"This field is required for {instrument_type}."
                continue
            if has_default:
                cleaned[field_name] = field_def["default"]
            # else: omit from cleaned (truly optional, no default)
            continue

        # --- Type coercion + validation ---
        field_type = field_def["type"]
        try:
            value = _coerce_and_validate(field_name, field_type, value, field_def)
        except (ValueError, TypeError, InvalidOperation) as exc:
            errors[field_name] = str(exc)
            continue

        cleaned[field_name] = value

    if errors:
        raise ValidationError({"metadata": errors})

    return cleaned


def _coerce_and_validate(field_name: str, field_type: str, value, field_def: dict):
    """Coerce *value* to the expected type and run constraints."""

    if field_type == "decimal":
        value = _to_decimal(value)
        _check_range(field_name, value, field_def)
        # Store as float-compatible for JSON
        return float(value)

    if field_type == "integer":
        value = _to_int(value)
        _check_range(field_name, value, field_def)
        return value

    if field_type == "string":
        return str(value)

    if field_type == "boolean":
        return _to_bool(value)

    if field_type == "date":
        return _to_date_str(value)

    if field_type == "choice":
        choices = field_def.get("choices", [])
        str_val = str(value)
        if choices and str_val not in choices:
            raise ValueError(
                f"Invalid choice '{str_val}'. Must be one of: {', '.join(choices)}"
            )
        return str_val

    # Unknown field type — accept as-is
    return value


# --- helpers ---

def _to_decimal(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str):
        return Decimal(value)
    raise ValueError(f"Cannot convert {type(value).__name__} to decimal.")


def _to_int(value) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, float):
        if value != int(value):
            raise ValueError("Expected an integer, got a float with decimals.")
        return int(value)
    if isinstance(value, str):
        return int(value)
    raise ValueError(f"Cannot convert {type(value).__name__} to integer.")


def _to_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.lower() in ("true", "1", "yes"):
            return True
        if value.lower() in ("false", "0", "no"):
            return False
    raise ValueError(f"Cannot convert '{value}' to boolean.")


def _to_date_str(value) -> str:
    """Accept ISO date string or date/datetime objects. Return ISO string."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        # Validate it parses
        date.fromisoformat(value)
        return value
    raise ValueError(f"Cannot convert {type(value).__name__} to date.")


def _check_range(field_name: str, value, field_def: dict):
    min_val = field_def.get("min")
    max_val = field_def.get("max")
    if min_val is not None and value < min_val:
        raise ValueError(f"Must be at least {min_val}.")
    if max_val is not None and value > max_val:
        raise ValueError(f"Must be at most {max_val}.")
