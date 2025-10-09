# -------------------
# api.py
# -------------------
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage, SystemMessage
from pymongo import MongoClient
from datetime import datetime
import dateparser
import json, re, uuid, os
from dotenv import load_dotenv
from bson import ObjectId

load_dotenv()

# -------------------
# 1. App & Model Setup
# -------------------
app = FastAPI(title="Leave Management API", version="1.0")

# -------------------
# 1a. CORS Middleware (allow React frontend)
# -------------------
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

chat = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

client = MongoClient("mongodb://localhost:27017/")
db = client["company_db"]
employees_col = db["employees"]
leave_col = db["leave_applications"]
auth_col = db["credentials"]

# -------------------
# 2. Session Store (Temporary)
# -------------------
sessions = {}

# -------------------
# 3. Helper Functions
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
            "RETURN_AS_TIMEZONE_AWARE": False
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

# ✅ Fixed serialize_mongo to handle all nested ObjectId
def serialize_mongo(document):
    if isinstance(document, list):
        return [serialize_mongo(item) for item in document]
    elif isinstance(document, dict):
        new_doc = {}
        for k, v in document.items():
            if isinstance(v, ObjectId):
                new_doc[k] = str(v)
            else:
                new_doc[k] = serialize_mongo(v)
        return new_doc
    elif isinstance(document, ObjectId):
        return str(document)
    else:
        return document

# -------------------
# 4. Request Models
# -------------------
class LoginRequest(BaseModel):
    username: str
    password: str

class ApplyRequest(BaseModel):
    session_id: str
    user_message: str

class ConfirmRequest(BaseModel):
    session_id: str
    confirm: bool

# -------------------
# 5. System Prompt
# -------------------
def get_system_prompt():
    current_datetime = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    return f"""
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
- Check for dates in everytime, but only if it is provided and update accordingly
- Only ask for missing or invalid fields and if the details are provided again then update those details.
- Validate leave_type (Sick, Vacation, Casual, Miscellaneous).
- Normalize natural language dates to DD-MM-YYYY.
- Ensure from_date <= to_date.
- Do not repeat already collected fields.
- Ask for missing data politely (e.g., 'Please provide leave type').
"""

# -------------------
# 6. Routes
# -------------------

@app.post("/login")
def login(req: LoginRequest):
    # Match only the first name (case-insensitive)
    first_name_regex = f"^{req.username}\\b"
    user_record = auth_col.find_one({"employee_name": {"$regex": first_name_regex, "$options": "i"}})

    if not user_record or user_record["password"] != req.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    emp_record = employees_col.find_one({"employee_name": {"$regex": first_name_regex, "$options": "i"}})
    if not emp_record:
        raise HTTPException(status_code=404, detail="Employee record not found")

    session_id = str(uuid.uuid4())
    sessions[session_id] = {
        "employee": emp_record,
        "messages": [SystemMessage(content=get_system_prompt())],
        "collected_data": {field: None for field in required_fields},
        "employee_details_sent": False,
        "status": "active",
        "final_leave_details": None
    }

    return serialize_mongo({
        "message": "Login successful",
        "session_id": session_id,
        "employee": emp_record
    })


@app.post("/leave/apply")
def leave_apply(req: ApplyRequest):
    if req.session_id not in sessions:
        raise HTTPException(status_code=401, detail="Invalid or expired session")

    session = sessions[req.session_id]
    if session.get("status") == "completed":
        return serialize_mongo({
            "assistant_message": "Your leave has already been applied successfully.",
            "leave_details": session.get("final_leave_details"),
            "awaiting_confirmation": False
        })

    emp_record = session["employee"]
    collected_data = session["collected_data"]

    context_summary = "\n".join([f"- {k}: {v if v else '[missing]'}" for k, v in collected_data.items()])
    prompt_message = f"{req.user_message}\n\nCollected so far:\n{context_summary}\nPlease only ask for missing or invalid fields."
    session["messages"].append(HumanMessage(content=prompt_message))

    result = chat.generate([session["messages"]])
    response = result.generations[0][0].message
    session["messages"].append(SystemMessage(content=response.content))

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

    all_collected = all([collected_data[f] for f in required_fields])
    response_obj = {
        "assistant_message": response.content,
        "collected_data": collected_data
    }

    if not session["employee_details_sent"]:
        response_obj["employee_details"] = {
            "employee_name": emp_record["employee_name"],
            "employee_id": emp_record["employee_id"],
            "user_email": emp_record["user_email"]
        }
        session["employee_details_sent"] = True

    if all_collected:
        response_obj["assistant_message"] = "All details collected. Please confirm your leave details before submission."
        response_obj["leave_details"] = {
            "employee_name": emp_record["employee_name"],
            "employee_id": emp_record["employee_id"],
            "leave_type": collected_data["leave_type"],
            "from_date": collected_data["from_date"],
            "to_date": collected_data["to_date"]
        }
        response_obj["awaiting_confirmation"] = True
    else:
        response_obj["awaiting_confirmation"] = False

    return serialize_mongo(response_obj)

# -------------------
# ✅ Updated leave_confirm Route
# -------------------
@app.post("/leave/confirm")
def leave_confirm(req: ConfirmRequest):
    if req.session_id not in sessions:
        raise HTTPException(status_code=401, detail="Invalid or expired session")

    session = sessions[req.session_id]
    emp_record = session["employee"]
    collected_data = session["collected_data"]

    missing_fields = [f for f in required_fields if not collected_data.get(f)]
    if missing_fields:
        return serialize_mongo({
            "message": "Cannot confirm leave. Missing fields: " + ", ".join(missing_fields)
        })

    if not req.confirm:
        # Reset collected fields for re-entry
        for field in required_fields:
            collected_data[field] = None
        session["final_leave_details"] = None
        session["messages"] = [SystemMessage(content=get_system_prompt())]

        return serialize_mongo({
            "message": "Leave application not confirmed. Please re-enter the leave type, start date, and end date."
        })

    is_valid, days, msg = verify_leave_availability(emp_record, collected_data["from_date"], collected_data["to_date"])
    if not is_valid:
        return serialize_mongo({"message": msg})

    final_json = {
        "employee_name": emp_record["employee_name"],
        "employee_id": emp_record["employee_id"],
        "leave_type": collected_data["leave_type"],
        "from_date": collected_data["from_date"],
        "to_date": collected_data["to_date"],
    }

    leave_col.insert_one(final_json)
    employees_col.update_one(
        {"employee_id": emp_record["employee_id"]},
        {"$inc": {"taken_leaves": days, "available_leaves": -days}}
    )

    # ✅ Keep final leave details for confirmation
    session["final_leave_details"] = final_json

    # ✅ Reset session to allow new leave applications
    session["collected_data"] = {field: None for field in required_fields}
    session["messages"] = [SystemMessage(content=get_system_prompt())]
    session["status"] = "active"

    return serialize_mongo({
        "message": "✅ Leave successfully applied!",
        "leave_details": final_json
    })
