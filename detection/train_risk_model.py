import pandas as pd

from sklearn.model_selection import train_test_split

from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import accuracy_score

import joblib


data = pd.read_csv(
    "risk_dataset.csv"
)


features = [

    "tab_switch",

    "ctrl_c",

    "ctrl_v",

    "multiple_face",

    "phone",

    "tablet",

    "smartwatch",

    "extra_laptop"

]


X = data[features]

y = data["risk"]


X_train, X_test, y_train, y_test = train_test_split(

    X,
    y,
    test_size=0.2,
    random_state=42

)


model = RandomForestClassifier(

    n_estimators=100,

    random_state=42

)


model.fit(
    X_train,
    y_train
)


predictions = model.predict(
    X_test
)


accuracy = accuracy_score(
    y_test,
    predictions
)


print(
    "Model Accuracy:",
    accuracy
)


joblib.dump(
    model,
    "risk_model.pkl"
)


print(
    "Risk model saved."
)