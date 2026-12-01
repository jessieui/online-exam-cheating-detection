import os
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score


# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_PATH = os.path.join(
    BASE_DIR,
    "risk_dataset.csv"
)

MODEL_PATH = os.path.join(
    BASE_DIR,
    "risk_models.pkl"
)


# ============================================================
# FEATURES
# ============================================================

FEATURE_COLUMNS = [
    "face_violations",
    "multiple_face",
    "mobile_phone",
    "laptop",
    "tablet",
    "smartwatch",
    "tab_switch",
    "copy_count",
    "paste_count",
    "look_away",
    "audio_violation",
    "total_violations"
]

TARGET_COLUMN = "risk"


# ============================================================
# CHECK DATASET
# ============================================================

if not os.path.exists(DATASET_PATH):

    print("ERROR: risk_dataset.csv not found.")

    print(
        "Place risk_dataset.csv "
        "inside the AI_Online_Exam folder."
    )

    exit()


# ============================================================
# LOAD DATA
# ============================================================

data = pd.read_csv(
    DATASET_PATH
)


print("\n==============================")
print("DATA MINING MODEL TRAINING")
print("==============================")


print("\nDataset:")
print(data)


# ============================================================
# CHECK REQUIRED COLUMNS
# ============================================================

required_columns = (
    FEATURE_COLUMNS +
    [TARGET_COLUMN]
)


missing_columns = [
    column
    for column in required_columns
    if column not in data.columns
]


if missing_columns:

    print("\nERROR: Missing columns:")

    print(
        missing_columns
    )

    exit()


# ============================================================
# CLEAN DATA
# ============================================================

for column in FEATURE_COLUMNS:

    data[column] = pd.to_numeric(
        data[column],
        errors="coerce"
    ).fillna(0)


data[TARGET_COLUMN] = (
    data[TARGET_COLUMN]
    .astype(str)
    .str.strip()
    .str.title()
)


# ============================================================
# CHECK LABELS
# ============================================================

allowed_labels = {
    "Normal",
    "Suspicious"
}


invalid_labels = (
    set(data[TARGET_COLUMN])
    - allowed_labels
)


if invalid_labels:

    print(
        "\nERROR: Invalid risk labels:"
    )

    print(
        invalid_labels
    )

    print(
        "\nOnly these labels are allowed:"
    )

    print("Normal")
    print("Suspicious")

    exit()


if data[TARGET_COLUMN].nunique() != 2:

    print(
        "\nERROR: Dataset must contain:"
    )

    print("Normal")

    print("Suspicious")

    exit()


# ============================================================
# INPUT AND TARGET
# ============================================================

X = data[
    FEATURE_COLUMNS
]

y = data[
    TARGET_COLUMN
]


print("\nFeatures:")

print(
    FEATURE_COLUMNS
)


print("\nClass distribution:")

print(
    y.value_counts()
)


# ============================================================
# TRAIN / TEST SPLIT
# ============================================================

class_counts = y.value_counts()


if class_counts.min() < 2:

    print(
        "\nERROR: Each class needs at least 2 records."
    )

    exit()


X_train, X_test, y_train, y_test = train_test_split(

    X,
    y,

    test_size=0.2,

    random_state=42,

    stratify=y
)


# ============================================================
# DECISION TREE
# ============================================================

decision_tree = DecisionTreeClassifier(

    max_depth=5,

    random_state=42,

    class_weight="balanced"
)


decision_tree.fit(
    X_train,
    y_train
)


dt_prediction = decision_tree.predict(
    X_test
)


dt_accuracy = accuracy_score(
    y_test,
    dt_prediction
)


# ============================================================
# RANDOM FOREST
# ============================================================

random_forest = RandomForestClassifier(

    n_estimators=100,

    random_state=42,

    class_weight="balanced"
)


random_forest.fit(
    X_train,
    y_train
)


rf_prediction = random_forest.predict(
    X_test
)


rf_accuracy = accuracy_score(
    y_test,
    rf_prediction
)


# ============================================================
# LOGISTIC REGRESSION
# ============================================================

logistic_regression = make_pipeline(

    StandardScaler(),

    LogisticRegression(
        max_iter=2000,
        class_weight="balanced"
    )
)


logistic_regression.fit(
    X_train,
    y_train
)


lr_prediction = logistic_regression.predict(
    X_test
)


lr_accuracy = accuracy_score(
    y_test,
    lr_prediction
)


# ============================================================
# DISPLAY ACCURACY
# ============================================================

print("\n==============================")
print("MODEL ACCURACY")
print("==============================")


print(
    "Decision Tree      :",
    round(
        dt_accuracy * 100,
        2
    ),
    "%"
)


print(
    "Random Forest      :",
    round(
        rf_accuracy * 100,
        2
    ),
    "%"
)


print(
    "Logistic Regression:",
    round(
        lr_accuracy * 100,
        2
    ),
    "%"
)


# ============================================================
# SAVE MODELS
# ============================================================

model_bundle = {

    "feature_columns":
        FEATURE_COLUMNS,

    "decision_tree":
        decision_tree,

    "random_forest":
        random_forest,

    "logistic_regression":
        logistic_regression
}


joblib.dump(
    model_bundle,
    MODEL_PATH
)


print("\n==============================")
print("TRAINING COMPLETED")
print("==============================")


print(
    "\nCreated:"
)

print(
    "risk_models.pkl"
)


print(
    "\nModels trained:"
)

print(
    "1. Decision Tree"
)

print(
    "2. Random Forest"
)

print(
    "3. Logistic Regression"
)