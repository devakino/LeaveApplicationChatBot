# -------------------
# auth.py
# -------------------
from pymongo import MongoClient
from getpass import getpass
import subprocess  # To launch leave application script

# -------------------
# MongoDB Setup
# -------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["company_db"]
auth_col = db["credentials"]  # Collection storing login credentials

# -------------------
# Authentication
# -------------------
print("Welcome! Please login to continue.\n")

username = input("Enter your username (employee_name): ").strip()
password = getpass("Enter your password: ").strip()  # Hides input

# Search for username in authentication collection (case-insensitive)
user_record = auth_col.find_one({"employee_name": {"$regex": f"^{username}$", "$options": "i"}})

if not user_record or user_record["password"] != password:
    print("\n❌ Invalid username or password. Access denied.")
    exit()

print(f"\n✅ Login successful! Welcome, {user_record['employee_name']}.")

# Pass the authenticated employee_name to the leave application script
# Assume your leave application script is named leave_app.py
# We pass the employee_name as an environment variable

import os
os.environ["AUTH_EMPLOYEE_NAME"] = user_record["employee_name"]

# Launch the leave application script
subprocess.run(["python3", "new/leave_app.py"])
