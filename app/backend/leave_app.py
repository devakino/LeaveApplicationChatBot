# -------------------
# leave_app.py
# -------------------
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage, SystemMessage
from pymongo import MongoClient
import dateparser
import json
import re
from dotenv import load_dotenv
from datetime import datetime
import os

load_dotenv()

# -------------------
# 1. Setup Chat Model
# -------------------
chat = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite")

# -------------------
# 2. MongoDB Setup
# -------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["company_db"]
employees_col = db["employees"]
leave_col = db["leave_applications"]

# -------------------
# 3. Get authenticated employee
# -------------------
authenticated_employee_name = os.environ.get("AUTH_EMPLOYEE_NAME")
if not authenticated_employee_name:
    print("Error: No authenticated employee found. Please login first via auth.py")
    exit()

emp_record = employees_col.find_one({"employee_name": {"$regex": f"^{authenticated_employee_name}$", "$options": "i"}})
if not emp_record:
    print("Error: Employee record not found in employees collection.")
    exit()

print("\n✅ Authenticated Employee Details:")
print(json.dumps({
    "Employee_Name": emp_record["employee_name"],
    "Employee_ID": emp_record["employee_id"],
    "Email": emp_record["user_email"],
    "Total_Leaves": emp_record["total_leaves"],
    "Taken_Leaves": emp_record["taken_leaves"],
    "Available_Leaves": emp_record["available_leaves"]
}, indent=2))
print()

# -------------------
# 4. System Prompt (only leave_type, from_date, to_date)
# -------------------
current_datetime = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
system_prompt = f"""
You are a professional leave application assistant.
The current date and time is: {current_datetime}.
Collect exactly the following fields: leave_type, from_date, to_date.
Use JSON format for all responses, like:

{{
  "leave_type": "",
  "from_date": "",
  "to_date": ""
}}

- Extract details from user input if possible.
- Only ask for missing or invalid fields.
- Validate leave_type (Sick, Vacation, Casual, Miscellaneous), case-insensitive.
- Normalize natural language dates to DD-MM-YYYY.
- Ensure from_date <= to_date.
- Do not repeat already collected fields.
- Ignore irrelevant input and keep the conversation focused on leave application.
"""

# -------------------
# 5. Helper Functions
# -------------------
allowed_leave_types = ["Sick", "Vacation", "Casual", "Miscellaneous"]
required_fields = ["leave_type", "from_date", "to_date"]

def extract_json(text):
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except:
            return {}
    return {}

def normalize_date(date_str):
    if not date_str:
        return None
    parsed_date = dateparser.parse(
        date_str,
        settings={
            "DATE_ORDER": "DMY",
            "PREFER_DAY_OF_MONTH": "first",
            "RELATIVE_BASE": datetime.now(),
            "STRICT_PARSING": False,
            "PARSERS": ["absolute-time", "relative-time", "custom-formats"]
        }
    )
    if parsed_date:
        return parsed_date.strftime("%d-%m-%Y")
    return None

def validate_leave_type(leave_type):
    if not leave_type:
        return None
    for allowed in allowed_leave_types:
        if leave_type.strip().lower() == allowed.lower():
            return allowed
    return None

def auto_extract_fields(user_input, collected_data):
    user_input_lower = user_input.lower()
    for keyword in allowed_leave_types:
        if keyword.lower() in user_input_lower:
            collected_data["leave_type"] = keyword
            break
    date_parts = re.findall(r"from (.*?) to (.*)", user_input, re.IGNORECASE)
    if date_parts:
        from_candidate, to_candidate = date_parts[0]
        from_parsed = normalize_date(from_candidate.strip())
        to_parsed = normalize_date(to_candidate.strip())
        if from_parsed:
            collected_data["from_date"] = from_parsed
        if to_parsed:
            collected_data["to_date"] = to_parsed
    else:
        single_date = normalize_date(user_input)
        if single_date:
            if not collected_data["from_date"]:
                collected_data["from_date"] = single_date
            elif not collected_data["to_date"]:
                collected_data["to_date"] = single_date

def verify_leave_availability(emp_record, from_date, to_date):
    try:
        dt_from = datetime.strptime(from_date, "%d-%m-%Y")
        dt_to = datetime.strptime(to_date, "%d-%m-%Y")
    except Exception:
        return False, 0, "Invalid date format. Use DD-MM-YYYY."

    leave_days = (dt_to - dt_from).days + 1
    if leave_days <= 0:
        return False, leave_days, "to_date must be same or after from_date."
    if leave_days > emp_record["available_leaves"]:
        return False, leave_days, f"Requested {leave_days} days but only {emp_record['available_leaves']} available."
    return True, leave_days, ""

def reset_dates_only(collected_data):
    collected_data["from_date"] = None
    collected_data["to_date"] = None
    return collected_data

# -------------------
# 6. Conversation Loop
# -------------------
print("Hello! I am your leave assistant. Please tell me about your leave request.")
collected_data = {field: None for field in required_fields}
messages = [SystemMessage(content=system_prompt)]

while True:
    user_input = input("User: ")
    auto_extract_fields(user_input, collected_data)

    # LLM context: only leave_type, from_date, to_date
    context_summary = "Collected so far:\n" + "\n".join([f"- {k}: {v if v else '[missing]'}" for k, v in collected_data.items()])
    prompt_message = f"{user_input}\n\n{context_summary}\nPlease only ask for missing or invalid fields."
    messages.append(HumanMessage(content=prompt_message))

    result = chat.generate([messages])
    response = result.generations[0][0].message
    print("Assistant:", response.content)
    messages.append(SystemMessage(content=response.content))

    extracted = extract_json(response.content)
    for key in required_fields:
        if extracted.get(key):
            if "date" in key:
                parsed = normalize_date(extracted[key])
                if parsed:
                    collected_data[key] = parsed
            elif key == "leave_type":
                valid_type = validate_leave_type(extracted[key])
                if valid_type:
                    collected_data[key] = valid_type
                else:
                    print("Assistant: Please enter a valid leave type.")
            else:
                collected_data[key] = extracted[key]

    # Once all fields are collected
    if all([collected_data["leave_type"], collected_data["from_date"], collected_data["to_date"]]):
        is_valid_leave, leave_days, message = verify_leave_availability(
            emp_record, collected_data["from_date"], collected_data["to_date"]
        )
        if not is_valid_leave:
            print(f"Assistant: {message}")
            collected_data = reset_dates_only(collected_data)
            continue

        # Final JSON: full details at confirmation
        final_json = {
            "employee_name": emp_record["employee_name"],
            "employee_id": emp_record["employee_id"],
            "leave_type": collected_data["leave_type"],
            "from_date": collected_data["from_date"],
            "to_date": collected_data["to_date"]
        }

        print("\nAssistant: Please verify your leave details before submission:")
        print(json.dumps(final_json, indent=2))
        confirm = input("Confirm? (Yes/No): ").strip().lower()
        if confirm == "yes":
            leave_col.insert_one(final_json)
            employees_col.update_one(
                {"employee_id": emp_record["employee_id"]},
                {"$inc": {"taken_leaves": leave_days, "available_leaves": -leave_days}}
            )
            print("\n✅ Leave successfully applied!")
            break
        else:
            print("\nAssistant: Okay, which details would you like to update? You can say things like 'change leave type' or 'update to_date'.")
            user_correction = input("User: ").strip()
            messages.append(HumanMessage(content=f"User wants to update details: {user_correction}\nCurrently collected data: {collected_data}"))

            result = chat.generate([messages])
            response = result.generations[0][0].message
            print("Assistant:", response.content)
            messages.append(SystemMessage(content=response.content))

            extracted = extract_json(response.content)
            for key in required_fields:
                if extracted.get(key):
                    if "date" in key:
                        parsed = normalize_date(extracted[key])
                        if parsed:
                            collected_data[key] = parsed
                    elif key == "leave_type":
                        valid_type = validate_leave_type(extracted[key])
                        if valid_type:
                            collected_data[key] = valid_type
                        else:
                            print("Assistant: Please enter a valid leave type.")
                    else:
                        collected_data[key] = extracted[key]
