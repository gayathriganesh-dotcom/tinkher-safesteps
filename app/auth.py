# app/auth.py
import pandas as pd
import hashlib
import os

def get_users_df():
    path = os.path.join(os.path.dirname(__file__), '..', 'data', 'users.csv')
    return pd.read_csv(path)

def hash_pw(password):
    return hashlib.sha256(password.encode()).hexdigest()

def authenticate(username, password):
    users_df = get_users_df()
    user = users_df[
        (users_df["username"] == username) &
        (users_df["password"] == hash_pw(password))
    ]
    if not user.empty:
        return user.iloc[0].to_dict()
    return None

def get_emergency_contact(user_id):
    users_df = get_users_df()
    user = users_df[users_df["user_id"] == user_id].iloc[0]
    return {
        "name":  user["emergency_name"],
        "email": user["emergency_email"],
        "phone": user["emergency_phone"],
    }

def update_emergency_contact(user_id, name, email, phone):
    """Update emergency contact details and save back to CSV."""
    path = os.path.join(os.path.dirname(__file__), '..', 'data', 'users.csv')
    users_df = pd.read_csv(path)
    users_df.loc[users_df["user_id"] == user_id, "emergency_name"]  = name
    users_df.loc[users_df["user_id"] == user_id, "emergency_email"] = email
    users_df.loc[users_df["user_id"] == user_id, "emergency_phone"] = phone
    users_df.to_csv(path, index=False)
    return True