
# data_mining.py

from models.user_model import get_db_connection
from detection.risk_engine import calculate_risk


def analyze_attempt(attempt_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Get violations for this exam attempt only.
        cursor.execute(
            """
            SELECT violation_type, severity, confidence
            FROM violations
            WHERE attempt_id = %s
            """,
            (attempt_id,)
        )

        violations = cursor.fetchall()

        # Calculate risk score using the existing risk engine.
        risk = calculate_risk(violations)

        # Initialize all report counters.
        features = {
            "no_face": 0,
            "multiple_face": 0,
            "mobile_phone": 0,
            "laptop": 0,
            "tablet": 0,
            "smartwatch": 0,
            "tab_switch": 0,
            "copy_paste": 0,
            "ctrl_c": 0,
            "ctrl_v": 0,
            "looking_away": 0,
            "audio_violation": 0,
            "total_violations": len(violations),
        }

        # Count every recorded violation.
        for item in violations:
            violation_type = str(
                item.get("violation_type", "")
            ).strip().upper()

            if violation_type == "NO_FACE":
                features["no_face"] += 1

            elif violation_type == "MULTIPLE_FACE":
                features["multiple_face"] += 1

            elif violation_type in ("MOBILE_PHONE", "PHONE"):
                features["mobile_phone"] += 1

            elif violation_type in ("LAPTOP", "EXTRA_LAPTOP"):
                features["laptop"] += 1

            elif violation_type in ("TABLET", "IPAD"):
                features["tablet"] += 1

            elif violation_type == "SMARTWATCH":
                features["smartwatch"] += 1

            elif violation_type == "TAB_SWITCH":
                features["tab_switch"] += 1

            elif violation_type == "CTRL_C":
                features["ctrl_c"] += 1
                features["copy_paste"] += 1

            elif violation_type == "CTRL_V":
                features["ctrl_v"] += 1
                features["copy_paste"] += 1

            elif violation_type == "COPY_PASTE":
                features["copy_paste"] += 1

            elif violation_type in (
                "LOOKING_AWAY",
                "HEAD_LOOKING_AWAY",
                "EYE_LOOKING_AWAY",
            ):
                features["looking_away"] += 1

            elif violation_type == "AUDIO_VIOLATION":
                features["audio_violation"] += 1

        # Classification rule:
        # More than 20 violation records = Suspicious.
        total_violations = len(violations)

        if total_violations > 20:
            classification = "Suspicious"
        else:
            classification = "Normal"

        # Preserve the risk engine's score and risk level.
        risk_level = risk.get("level", "UNKNOWN")
        risk_score = risk.get("score", 0)

        # Return data for the Faculty Reports page.
        return {
            "attempt_id": attempt_id,
            "classification": classification,
            "final_classification": classification,
            "risk_level": risk_level,
            "risk_score": risk_score,
            "total_violations": total_violations,
            "features": features,
            "violations": violations,
            "models": {
                "rule_based": classification,
                "decision_tree": "Not configured",
                "random_forest": "Not configured",
                "logistic_regression": "Not configured",
            },
        }

    except Exception as error:
        print("Data mining error:", error)

        return {
            "attempt_id": attempt_id,
            "classification": "Analysis Error",
            "final_classification": "Analysis Error",
            "risk_level": "UNKNOWN",
            "risk_score": 0,
            "total_violations": 0,
            "features": {},
            "violations": [],
            "models": {},
        }

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()
