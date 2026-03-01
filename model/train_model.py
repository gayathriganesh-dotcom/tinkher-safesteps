# model/train_model.py
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from sklearn.preprocessing import LabelEncoder
import pickle

df = pd.read_csv("data/road_segment_safety.csv")

# Encode time_of_day
le = LabelEncoder()
df["time_encoded"] = le.fit_transform(df["time_of_day"])  # Day=0, Night=1

FEATURES = [
    "past_crime_count", "streetlight_count", "cctv_count",
    "open_business_count", "distance_to_transport", "time_encoded"
]

X = df[FEATURES]
y = df["safety_label"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)

model = RandomForestClassifier(
    n_estimators=150,
    max_depth=10,
    class_weight="balanced",   # handles imbalanced labels
    random_state=42
)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)
print("Accuracy:", accuracy_score(y_test, y_pred))
print(classification_report(y_test, y_pred))

# Feature importances (XAI)
importances = dict(zip(FEATURES, model.feature_importances_))
print("\nFeature Importances:")
for k, v in sorted(importances.items(), key=lambda x: -x[1]):
    print(f"  {k}: {v:.3f}")

# Save model
with open("model/safety_model.pkl", "wb") as f:
    pickle.dump({"model": model, "features": FEATURES, "le": le}, f)

print("\n✅ Model saved to model/safety_model.pkl")