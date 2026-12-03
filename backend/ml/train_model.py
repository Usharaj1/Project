import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
import joblib

# Load dataset
data = pd.read_csv("backend/ml/vent_data.csv")

# Encode categorical columns (like location, type, time)
label_cols = ['location', 'type', 'event_time']
label_encoders = {}

for col in label_cols:
    le = LabelEncoder()
    data[col] = le.fit_transform(data[col])
    label_encoders[col] = le  # Save encoder if needed later

# Split into features (X) and label (y)
X = data.drop("rating", axis=1)
y = data["rating"]

# Train the model
model = RandomForestRegressor()
model.fit(X, y)

# Save the model
joblib.dump(model, "model.pkl")
print("✅ Model trained and saved as ml/model.pkl")