"""BMI calculation, classification, and input validation.

All measurements use metric units: kilograms and metres.
"""
from __future__ import annotations

from dataclasses import dataclass

MIN_WEIGHT_KG = 1.0
MAX_WEIGHT_KG = 500.0
MIN_HEIGHT_M = 0.5
MAX_HEIGHT_M = 2.8
MAX_NAME_LENGTH = 80


@dataclass(frozen=True)
class BMIResult:
    bmi: float
    category: str


def validate_user_name(name: str) -> str:
    if not isinstance(name, str):
        raise ValueError("Name must be text.")
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("Name is required.")
    if len(cleaned) > MAX_NAME_LENGTH:
        raise ValueError(f"Name must be {MAX_NAME_LENGTH} characters or fewer.")
    # Allow letters, numbers, spaces, apostrophes, hyphens, and dots for real names.
    allowed_extra = {" ", "'", "-", "."}
    for ch in cleaned:
        if not (ch.isalnum() or ch in allowed_extra):
            raise ValueError(
                "Name may contain letters, numbers, spaces, apostrophes, hyphens, and periods only."
            )
    return cleaned


def parse_positive_number(value: str, field_name: str) -> float:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be text.")
    text = value.strip()
    if not text:
        raise ValueError(f"{field_name} is required.")
    try:
        number = float(text)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a number.") from exc
    if not number > 0 or number != number or number in (float("inf"), float("-inf")):
        raise ValueError(f"{field_name} must be greater than zero.")
    return number


def validate_measurements(weight_kg: float, height_m: float) -> tuple[float, float]:
    if weight_kg < MIN_WEIGHT_KG or weight_kg > MAX_WEIGHT_KG:
        raise ValueError(
            f"Weight must be between {MIN_WEIGHT_KG:.0f} and {MAX_WEIGHT_KG:.0f} kg."
        )
    if height_m < MIN_HEIGHT_M or height_m > MAX_HEIGHT_M:
        raise ValueError(
            f"Height must be between {MIN_HEIGHT_M:.1f} and {MAX_HEIGHT_M:.1f} m."
        )
    return weight_kg, height_m


def calculate_bmi(weight_kg: float, height_m: float) -> float:
    """Calculate BMI as weight / height^2, rounded to 2 decimals for display/storage."""
    validate_measurements(weight_kg, height_m)
    bmi = weight_kg / (height_m * height_m)
    return round(bmi, 2)


def classify_bmi(bmi: float) -> str:
    if bmi < 18.5:
        return "Underweight"
    if bmi < 25:
        return "Normal"
    if bmi < 30:
        return "Overweight"
    return "Obese"


def evaluate_bmi(name: str, weight_text: str, height_text: str) -> tuple[str, float, float, BMIResult]:
    """Validate inputs and return normalized values plus BMI result."""
    clean_name = validate_user_name(name)
    weight = parse_positive_number(weight_text, "Weight")
    height = parse_positive_number(height_text, "Height")
    weight, height = validate_measurements(weight, height)
    bmi = calculate_bmi(weight, height)
    return clean_name, weight, height, BMIResult(bmi=bmi, category=classify_bmi(bmi))
