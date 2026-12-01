# detection/risk_engine.py

VIOLATION_POINTS = {
    "TAB_SWITCH": 10,
    "CTRL_C": 15,
    "CTRL_V": 15,
    "COPY_PASTE": 15,
    "LOOKING_AWAY": 10,
    "NO_FACE": 20,
    "MULTIPLE_FACE": 30,
    "MOBILE_PHONE": 40,
    "PHONE": 40,
    "SMARTWATCH": 30,
    "TABLET": 30,
    "IPAD": 30,
    "LAPTOP": 20,
    "EXTRA_LAPTOP": 35,
    "AUDIO_VIOLATION": 10,
}


def calculate_risk(violations):
    score = 0

    for violation in violations:
        if isinstance(violation, dict):
            violation_type = str(
                violation.get("violation_type", "")
            ).upper()
            severity = str(violation.get("severity", "")).upper()
        else:
            violation_type = str(violation).upper()
            severity = ""

        points = VIOLATION_POINTS.get(violation_type, 0)

        if severity == "HIGH":
            points = max(points, 20)
        elif severity == "MEDIUM":
            points = max(points, 10)

        score += points

    if score >= 70:
        level = "HIGH"
    elif score >= 30:
        level = "MEDIUM"
    else:
        level = "LOW"

    return {
        "score": score,
        "level": level,
        "classification": (
            "Needs Review" if level in ("HIGH", "MEDIUM") else "Normal"
        ),
    }