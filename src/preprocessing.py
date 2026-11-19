"""
preprocessing.py - Milestone 2
Scales numeric features, encodes labels, and produces train/val splits.
"""
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split

IN = "data/processed/route_features_labeled.csv"
OUT_DIR = "data/processed"
MODEL_DIR = "models"
os.makedirs(MODEL_DIR, exist_ok=True)

def main():
    print("Loading data for preprocessing...")
    df = pd.read_csv(IN)
    print(f"Loaded shape: {df.shape}")

    # 1. Drop non-numeric identifier columns before scaling
    drop_cols = ["route_id", "route_short_name", "route_long_name", "rough_label"]
    drop_cols = [c for c in drop_cols if c in df.columns]

    y_raw = df["rough_label"].values
    route_ids = df["route_id"].values

    X_df = df.drop(columns=drop_cols)
    X_df = X_df.select_dtypes(include=[np.number])
    X_df = X_df.fillna(X_df.median())

    print(f"Feature matrix shape: {X_df.shape}")

    # 2. Normalize/Scale features (Milestone Requirement)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_df)

    # 3. Encode categorical target variable (Milestone Requirement)
    le = LabelEncoder()
    y = le.fit_transform(y_raw)
    print(f"Label classes: {list(le.classes_)}")

    # Save scaler and encoder for later use
    joblib.dump(scaler, f"{MODEL_DIR}/scaler.pkl")
    joblib.dump(le, f"{MODEL_DIR}/label_encoder.pkl")
    joblib.dump(list(X_df.columns), f"{MODEL_DIR}/feature_columns.pkl")
    print(f"Saved scaler + encoder to {MODEL_DIR}/")

    # 4. Split data into training and validation sets (Milestone Requirement)
    # We use 80% for training and 20% for validation
    X_train, X_val, y_train, y_val = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42
    )
    
    # Save the splits so Milestone 3 can use them
    np.save(f"{OUT_DIR}/X_train.npy", X_train)
    np.save(f"{OUT_DIR}/X_val.npy", X_val)
    np.save(f"{OUT_DIR}/y_train.npy", y_train)
    np.save(f"{OUT_DIR}/y_val.npy", y_val)

    print(f"Train set: {X_train.shape} (Features) | {y_train.shape} (Labels)")
    print(f"Validation set: {X_val.shape} (Features) | {y_val.shape} (Labels)")
    print("\nMilestone 2 Data Processing Complete!")

if __name__ == "__main__":
    main()