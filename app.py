# -------------------
# Imports
# -------------------
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage, SystemMessage
from pymongo import MongoClient
import dateparser
import json
import re
from bson import ObjectId
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# -------------------
# 1. Setup Chat Model
# -------------------
chat = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite")

# -------------------
# 2. MongoDB Setup
# -------------------
client = MongoClient("mongodb://localhost:27017/")  # Update if using cloud MongoDB
db = client["company_db"]
collection = db["leave_applications"]

# -------------------
# 3. System Prompt with Current Datetime
# -------------------
current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

system_prompt = f"""
You are a professional leave application assistant.
The current date and time is: {current_datetime}.
Use this as reference to interpret natural language dates like "tomorrow" or "next Friday".

You must collect exactly the following fields from the user:

1. employee_name – Full name of the employee.
2. employee_id – Unique employee identifier.
3. leave_type – Type of leave. Acceptable values: Sick, Vacation, Casual, Miscellaneous.
4. from_date – Start date of leave in YYYY-MM-DD format.
5. to_date – End date of leave in YYYY-MM-DD format.

Guidelines:
- Extract as many fields as possible from the user's input automatically.
- Only ask for missing or invalid fields. Do not repeat questions for fields already collected.
- Validate leave_type strictly. Only accept: Sick, Vacation, Casual, Miscellaneous.
- Normalize dates like "tomorrow" or "next Friday" to YYYY-MM-DD using the current date as reference.
- Ensure from_date <= to_date; if invalid, ask politely for clarification.
- When all fields are correctly collected, respond **only with the JSON object** in exactly this format:

{{
  "employee_name": "",
  "employee_id": "",
  "leave_type": "",
  "from_date": "",
  "to_date": ""
}}

- Do not ask for confirmation. End conversation politely after outputting JSON.
- Always respond in English.
"""

# -------------------
# 4. Initialize Variables
# -------------------
required_fields = ["employee_name", "employee_id", "leave_type", "from_date", "to_date"]
collected_data = {field: None for field in required_fields}
messages = [SystemMessage(content=system_prompt)]
allowed_leave_types = ["Sick", "Vacation", "Casual", "Miscellaneous"]

# -------------------
# 5. Helper Functions
# -------------------
def extract_json(text):
    """Extract JSON object from LLM response"""
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except:
            return {}
    return {}

def normalize_date(date_str):
    """Convert natural language dates to YYYY-MM-DD"""
    if not date_str:
        return None
    parsed_date = dateparser.parse(date_str, settings={"RELATIVE_BASE": datetime.now()})
    if parsed_date:
        return parsed_date.strftime("%Y-%m-%d")
    return None

def validate_leave_type(leave_type):
    """Ensure leave_type is valid"""
    for allowed in allowed_leave_types:
        if leave_type and leave_type.lower() == allowed.lower():
            return allowed
    return None

def auto_extract_fields(user_input):
    """Try to auto-extract fields from user input"""
    # 1. Leave type
    for keyword in allowed_leave_types:
        if re.search(rf"\b{keyword}\b", user_input, re.IGNORECASE):
            collected_data["leave_type"] = keyword
            break

    # 2. Employee ID (EMP1234 format)
    emp_id_match = re.search(r"\bEMP\d+\b", user_input, re.IGNORECASE)
    if emp_id_match:
        collected_data["employee_id"] = emp_id_match.group().upper()

    # 3. Employee name ("I am / This is / I'm")
    name_match = re.search(r"(?:I am|This is|I'm)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", user_input)
    if name_match:
        collected_data["employee_name"] = name_match.group(1)

    # 4. Dates
    # Try "from ... to ..."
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
        # Try single date for from_date if missing
        single_date = normalize_date(user_input)
        if single_date and not collected_data["from_date"]:
            collected_data["from_date"] = single_date

# -------------------
# 6. Multi-turn Conversation Loop
# -------------------
print("Hello! I am your leave assistant. Please tell me about your leave request.")

while True:
    user_input = input("User: ")

    # Auto-extract from user input
    auto_extract_fields(user_input)

    # Build context summary
    context_summary = "Collected so far:\n"
    for k, v in collected_data.items():
        context_summary += f"- {k}: {v if v else '[missing]'}\n"

    # Prepare LLM prompt
    prompt_message = (
        f"{user_input}\n\n{context_summary}\n"
        "Please only ask for missing or invalid fields and do not repeat previously filled details."
    )
    messages.append(HumanMessage(content=prompt_message))

    # LLM response
    result = chat.generate([messages])
    response = result.generations[0][0].message
    print("Assistant:", response.content)
    messages.append(SystemMessage(content=response.content))

    # Extract JSON from response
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
                collected_data[key] = extracted[key]

    # Break if all fields collected (LLM is expected to output JSON)
    if all(collected_data.values()):
        break

# -------------------
# 7. Insert into MongoDB
# -------------------
result = collection.insert_one(collected_data)
collected_data["_id"] = str(result.inserted_id)

# -------------------
# 8. Print Final Leave Details
# -------------------
print("\n✅ Leave successfully applied! Here are the details:")
print(json.dumps(collected_data, indent=2))
