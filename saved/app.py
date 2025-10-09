# # # -------------------
# # # Imports
# # # -------------------
# # from langchain_google_genai import ChatGoogleGenerativeAI
# # from langchain.schema import HumanMessage, SystemMessage
# # from pymongo import MongoClient
# # import dateparser
# # import json
# # import re
# # from bson import ObjectId
# # from dotenv import load_dotenv
# # from datetime import datetime

# # load_dotenv()

# # # -------------------
# # # 1. Setup Chat Model
# # # -------------------
# # chat = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

# # # -------------------
# # # 2. MongoDB Setup
# # # -------------------
# # client = MongoClient("mongodb://localhost:27017/")  # Update if using cloud MongoDB
# # db = client["company_db"]
# # collection = db["leave_applications"]

# # # -------------------
# # # 3. System Prompt with Current Datetime
# # # -------------------
# # current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# # system_prompt = f"""
# # You are a professional leave application assistant.
# # The current date and time is: {current_datetime}.
# # Use this as reference to interpret natural language dates like "tomorrow" or "next Friday".

# # You must collect exactly the following fields from the user:

# # 1. employee_name – Full name of the employee.
# # 2. employee_id – Unique employee identifier.
# # 3. leave_type – Type of leave. Acceptable values: Sick, Vacation, Casual, Miscellaneous.
# # 4. from_date – Start date of leave in YYYY-MM-DD format.
# # 5. to_date – End date of leave in YYYY-MM-DD format.

# # # Guidelines:
# # # - Extract as many fields as possible from the user's input automatically.
# # # - Only ask for missing or invalid fields. Do not repeat questions for fields already collected.
# # # - Validate leave_type strictly. Only accept: Sick, Vacation, Casual, Miscellaneous.
# # # - Normalize dates like "tomorrow" or "next Friday" to YYYY-MM-DD using the current date as reference.
# # # - Ensure from_date <= to_date; if invalid, ask politely for clarification.
# # # - When all fields are correctly collected, respond **only with the JSON object** in exactly this format:

# # # {{
# # #   "employee_name": "",
# # #   "employee_id": "",
# # #   "leave_type": "",
# # #   "from_date": "",
# # #   "to_date": ""
# # # }}

# # # - Do not ask for confirmation. End conversation politely after outputting JSON.
# # # - Always respond in English.
# # # """

# # # # -------------------
# # # # 4. Initialize Variables
# # # # -------------------
# # required_fields = ["employee_name", "employee_id", "leave_type", "from_date", "to_date"]
# # collected_data = {field: None for field in required_fields}
# # messages = [SystemMessage(content=system_prompt)]
# # allowed_leave_types = ["Sick", "Vacation", "Casual", "Miscellaneous"]

# # # -------------------
# # # 5. Helper Functions
# # # -------------------
# # def extract_json(text):
# #     """Extract JSON object from LLM response"""
# #     match = re.search(r'\{.*\}', text, re.DOTALL)
# #     if match:
# #         try:
# #             return json.loads(match.group())
# #         except:
# #             return {}
# #     return {}

# # def normalize_date(date_str):
# #     """Convert natural language dates to YYYY-MM-DD"""
# #     if not date_str:
# #         return None
# #     parsed_date = dateparser.parse(date_str, settings={"RELATIVE_BASE": datetime.now()})
# #     if parsed_date:
# #         return parsed_date.strftime("%Y-%m-%d")
# #     return None

# # def validate_leave_type(leave_type):
# #     """Ensure leave_type is valid"""
# #     for allowed in allowed_leave_types:
# #         if leave_type and leave_type.lower() == allowed.lower():
# #             return allowed
# #     return None

# # def auto_extract_fields(user_input):
# #     """Try to auto-extract fields from user input"""
# #     # 1. Leave type
# #     for keyword in allowed_leave_types:
# #         if re.search(rf"\b{keyword}\b", user_input, re.IGNORECASE):
# #             collected_data["leave_type"] = keyword
# #             break

# #     # 2. Employee ID (EMP1234 format)
# #     emp_id_match = re.search(r"\bEMP\d+\b", user_input, re.IGNORECASE)
# #     if emp_id_match:
# #         collected_data["employee_id"] = emp_id_match.group().upper()

# #     # 3. Employee name ("I am / This is / I'm")
# #     name_match = re.search(r"(?:I am|This is|I'm)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", user_input)
# #     if name_match:
# #         collected_data["employee_name"] = name_match.group(1)

# #     # 4. Dates
# #     # Try "from ... to ..."
# #     date_parts = re.findall(r"from (.*?) to (.*)", user_input, re.IGNORECASE)
# #     if date_parts:
# #         from_candidate, to_candidate = date_parts[0]
# #         from_parsed = normalize_date(from_candidate.strip())
# #         to_parsed = normalize_date(to_candidate.strip())
# #         if from_parsed:
# #             collected_data["from_date"] = from_parsed
# #         if to_parsed:
# #             collected_data["to_date"] = to_parsed
# #     else:
# #         # Try single date for from_date if missing
# #         single_date = normalize_date(user_input)
# #         if single_date and not collected_data["from_date"]:
# #             collected_data["from_date"] = single_date

# # # -------------------
# # # 6. Multi-turn Conversation Loop
# # # -------------------
# # print("Hello! I am your leave assistant. Please tell me about your leave request.")

# # while True:
# #     user_input = input("User: ")

# #     # Auto-extract from user input
# #     auto_extract_fields(user_input)

# #     # Build context summary
# #     context_summary = "Collected so far:\n"
# #     for k, v in collected_data.items():
# #         context_summary += f"- {k}: {v if v else '[missing]'}\n"

# #     # Prepare LLM prompt
# #     prompt_message = (
# #         f"{user_input}\n\n{context_summary}\n"
# #         "Please only ask for missing or invalid fields and do not repeat previously filled details."
# #     )
# #     messages.append(HumanMessage(content=prompt_message))

# #     # LLM response
# #     result = chat.generate([messages])
# #     response = result.generations[0][0].message
# #     print("Assistant:", response.content)
# #     messages.append(SystemMessage(content=response.content))

# #     # Extract JSON from response
# #     extracted = extract_json(response.content)
# #     for key in required_fields:
# #         if extracted.get(key):
# #             if "date" in key:
# #                 parsed = normalize_date(extracted[key])
# #                 if parsed:
# #                     collected_data[key] = parsed
# #             elif key == "leave_type":
# #                 valid_type = validate_leave_type(extracted[key])
# #                 if valid_type:
# #                     collected_data[key] = valid_type
# #             else:
# #                 collected_data[key] = extracted[key]

# #     # Break if all fields collected (LLM is expected to output JSON)
# #     if all(collected_data.values()):
# #         break

# # # -------------------
# # # 7. Insert into MongoDB
# # # -------------------
# # result = collection.insert_one(collected_data)
# # collected_data["_id"] = str(result.inserted_id)

# # # -------------------
# # # 8. Print Final Leave Details
# # # -------------------
# # print("\n Leave successfully applied! Here are the details:")
# # print(json.dumps(collected_data, indent=2))












# # #-------------------------------------------DO NOT TOUCH THE CODE ABOVE---------------------------------------











# # # -------------------
# # # Imports
# # # -------------------
# # from langchain_google_genai import ChatGoogleGenerativeAI
# # from langchain.schema import HumanMessage, SystemMessage
# # from pymongo import MongoClient
# # import dateparser
# # import json
# # import re
# # from dotenv import load_dotenv
# # from datetime import datetime

# # load_dotenv()

# # # -------------------
# # # 1. Setup Chat Model
# # # -------------------
# # chat = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

# # # -------------------
# # # 2. MongoDB Setup
# # # -------------------
# # client = MongoClient("mongodb://localhost:27017/")  # Update if using cloud MongoDB
# # db = client["company_db"]
# # employees_col = db["employees"]
# # leave_col = db["leave_applications"]

# # # -------------------
# # # 3. System Prompt
# # # -------------------
# # current_datetime = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

# # system_prompt = f"""
# # You are a professional leave application assistant.
# # The current date and time is: {current_datetime}.
# # Collect exactly the following fields: employee_name, employee_id, leave_type, from_date, to_date.
# # Use JSON format for all responses, like:

# # {{
# #   "employee_name": "",
# #   "employee_id": "",
# #   "leave_type": "",
# #   "from_date": "",
# #   "to_date": ""
# # }}

# # - Extract details from user input if possible.
# # - Only ask for missing or invalid fields.
# # - Validate leave_type (Sick, Vacation, Casual, Miscellaneous), case-insensitive.
# # - Normalize natural language dates to DD-MM-YYYY.
# # - Ensure from_date <= to_date and dates are not in the past.
# # - Do not repeat already collected fields.
# # - Ignore irrelevant input and keep the conversation focused on leave application.

# # Provide both the normal generated output and also english statements.
# # """

# # # -------------------
# # # 4. Helper Functions
# # # -------------------
# # allowed_leave_types = ["Sick", "Vacation", "Casual", "Miscellaneous"]
# # required_fields = ["employee_name", "employee_id", "leave_type", "from_date", "to_date"]

# # def extract_json(text):
# #     match = re.search(r'\{.*\}', text, re.DOTALL)
# #     if match:
# #         try:
# #             return json.loads(match.group())
# #         except:
# #             return {}
# #     return {}

# # def normalize_date(date_str):
# #     if not date_str:
# #         return None
# #     parsed_date = dateparser.parse(
# #         date_str,
# #         settings={
# #             "DATE_ORDER": "DMY",
# #             "PREFER_DAY_OF_MONTH": "first",
# #             "RELATIVE_BASE": datetime.now()
# #         }
# #     )
# #     if parsed_date:
# #         return parsed_date.strftime("%d-%m-%Y")
# #     return None

# # def validate_leave_type(leave_type):
# #     if not leave_type:
# #         return None
# #     for allowed in allowed_leave_types:
# #         if leave_type.strip().lower() == allowed.lower():
# #             return allowed
# #     return None

# # def normalize_name(name):
# #     return re.sub(r'\s+', ' ', name.strip().lower())

# # def auto_extract_fields(user_input, collected_data):
# #     user_input_lower = user_input.lower()
# #     # Leave type
# #     for keyword in allowed_leave_types:
# #         if keyword.lower() in user_input_lower:
# #             collected_data["leave_type"] = keyword
# #             break
# #     # Employee ID
# #     emp_id_match = re.search(r"\bEMP\d+\b", user_input, re.IGNORECASE)
# #     if emp_id_match:
# #         collected_data["employee_id"] = emp_id_match.group().upper()
# #     # Employee name
# #     name_match = re.search(r"(?:I am|This is|I'm)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", user_input)
# #     if name_match:
# #         collected_data["employee_name"] = name_match.group(1)
# #     # Dates "from ... to ..."
# #     date_parts = re.findall(r"from (.*?) to (.*)", user_input, re.IGNORECASE)
# #     if date_parts:
# #         from_candidate, to_candidate = date_parts[0]
# #         from_parsed = normalize_date(from_candidate.strip())
# #         to_parsed = normalize_date(to_candidate.strip())
# #         if from_parsed:
# #             collected_data["from_date"] = from_parsed
# #         if to_parsed:
# #             collected_data["to_date"] = to_parsed

# # def verify_employee(employee_name, employee_id):
# #     emp = employees_col.find_one({"employee_id": {"$regex": f"^{employee_id}$", "$options": "i"}})
# #     if not emp:
# #         return False, None
# #     db_name = normalize_name(emp.get("employee_name", ""))
# #     user_name = normalize_name(employee_name)
# #     if db_name != user_name:
# #         return False, emp
# #     return True, emp

# # def verify_leave_availability(emp_record, from_date, to_date):
# #     try:
# #         dt_from = datetime.strptime(from_date, "%d-%m-%Y")
# #         dt_to = datetime.strptime(to_date, "%d-%m-%Y")
# #         today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
# #     except Exception:
# #         return False, 0, "Invalid date format. Please provide dates in DD-MM-YYYY."

# #     if dt_from < today or dt_to < today:
# #         return False, 0, "Leave dates cannot be in the past."

# #     leave_days = (dt_to - dt_from).days + 1
# #     if leave_days <= 0:
# #         return False, leave_days, "The to_date must be after or same as from_date."
# #     if leave_days > emp_record["available_leaves"]:
# #         return False, leave_days, f"Leave not available. You requested {leave_days} days but only {emp_record['available_leaves']} are available."
# #     return True, leave_days, ""

# # def reset_conversation():
# #     collected_data = {field: None for field in required_fields}
# #     messages = [SystemMessage(content=system_prompt)]
# #     return collected_data, messages

# # # -------------------
# # # 5. Multi-turn Conversation Loop
# # # -------------------
# # print("Hello! I am your leave assistant. Please tell me about your leave request.")

# # collected_data, messages = reset_conversation()

# # while True:
# #     user_input = input("User: ")
# #     auto_extract_fields(user_input, collected_data)

# #     # Employee verification
# #     if collected_data["employee_name"] and collected_data["employee_id"]:
# #         valid_emp, emp_record = verify_employee(collected_data["employee_name"], collected_data["employee_id"])
# #         # Case 1: ID not found
# #         if emp_record is None:
# #             print("Assistant: Employee ID not found. Restarting the leave application process.")
# #             collected_data, messages = reset_conversation()
# #             continue
# #         # Case 2: ID exists but name mismatch
# #         if not valid_emp:
# #             print("Assistant: Employee name does not match the ID. Restarting the leave application process.")
# #             collected_data, messages = reset_conversation()
# #             continue

# #     # Show context
# #     context_summary = "Collected so far:\n" + "\n".join([f"- {k}: {v if v else '[missing]'}" for k, v in collected_data.items()])
# #     prompt_message = f"{user_input}\n\n{context_summary}\nPlease only ask for missing or invalid fields."
# #     messages.append(HumanMessage(content=prompt_message))

# #     # LLM response
# #     result = chat.generate([messages])
# #     response = result.generations[0][0].message
# #     print("Assistant:", response.content)
# #     messages.append(SystemMessage(content=response.content))

# #     extracted = extract_json(response.content)
# #     for key in required_fields:
# #         if extracted.get(key):
# #             if "date" in key:
# #                 parsed = normalize_date(extracted[key])
# #                 if parsed:
# #                     collected_data[key] = parsed
# #             elif key == "leave_type":
# #                 valid_type = validate_leave_type(extracted[key])
# #                 if valid_type:
# #                     collected_data[key] = valid_type
# #             else:
# #                 collected_data[key] = extracted[key]

# #     # Check if all fields collected
# #     if all(collected_data.values()):
# #         is_valid_leave, leave_days, message = verify_leave_availability(emp_record, collected_data["from_date"], collected_data["to_date"])
# #         if not is_valid_leave:
# #             if "Leave dates cannot be in the past" in message or "Leave not available" in message:
# #                 print(f"Assistant: {message} Restarting the leave application process.")
# #                 collected_data, messages = reset_conversation()
# #                 continue
# #             else:
# #                 print(f"Assistant: {message}")
# #                 collected_data["from_date"] = None
# #                 collected_data["to_date"] = None
# #                 continue

# #         # Final confirmation
# #         print("\nAssistant: Please confirm your leave details:")
# #         print(json.dumps(collected_data, indent=2))
# #         confirm = input("Confirm? (Yes/No): ").strip().lower()
# #         if confirm == "yes":
# #             # Insert leave
# #             result = leave_col.insert_one(collected_data)
# #             collected_data["_id"] = str(result.inserted_id)
# #             # Update employee leave counts
# #             employees_col.update_one(
# #                 {"employee_id": collected_data["employee_id"]},
# #                 {"$inc": {"taken_leaves": leave_days, "available_leaves": -leave_days}}
# #             )
# #             print("\n Leave successfully applied!")
# #             break
# #         else:
# #             # Restart on user saying No
# #             print("Assistant: Okay, restarting the leave application process. Enter anything to continue.....")
# #             collected_data, messages = reset_conversation()









# # # ---------------------------------------DON'T TOUCH THIS CODE ABOVE-------------------------------------------













# # -------------------
# # Imports
# # -------------------
# from langchain_google_genai import ChatGoogleGenerativeAI
# from langchain.schema import HumanMessage, SystemMessage
# from pymongo import MongoClient
# import dateparser
# import json
# import re
# from dotenv import load_dotenv
# from datetime import datetime

# load_dotenv()

# # -------------------
# # 1. Setup Chat Model
# # -------------------
# chat = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite")

# # -------------------
# # 2. MongoDB Setup
# # -------------------
# client = MongoClient("mongodb://localhost:27017/")
# db = client["company_db"]
# employees_col = db["employees"]
# leave_col = db["leave_applications"]

# # -------------------
# # 3. System Prompt
# # -------------------
# current_datetime = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

# system_prompt = f"""
# You are a professional leave application assistant.
# The current date and time is: {current_datetime}.
# Collect exactly the following fields: employee_name, leave_type, from_date, to_date.
# Use JSON format for all responses, like:

# {{
#   "employee_name": "",
#   "employee_id": "",
#   "leave_type": "",
#   "from_date": "",
#   "to_date": ""
# }}

# - Extract details from user input if possible.
# - Only ask for missing or invalid fields.
# - Validate leave_type (Sick, Vacation, Casual, Miscellaneous), case-insensitive.
# - Normalize natural language dates to DD-MM-YYYY.
# - Ensure from_date <= to_date and dates are not in the past.
# - Do not repeat already collected fields.
# - Ignore irrelevant input and keep the conversation focused on leave application.

# Provide both the normal generated output and also english statements.
# """

# # -------------------
# # 4. Helper Functions
# # -------------------
# allowed_leave_types = ["Sick", "Vacation", "Casual", "Miscellaneous"]
# required_fields = ["employee_name", "leave_type", "from_date", "to_date"]

# def extract_json(text):
#     match = re.search(r'\{.*\}', text, re.DOTALL)
#     if match:
#         try:
#             return json.loads(match.group())
#         except:
#             return {}
#     return {}

# def normalize_date(date_str):
#     if not date_str:
#         return None
#     parsed_date = dateparser.parse(
#         date_str,
#         settings={"DATE_ORDER": "DMY", "PREFER_DAY_OF_MONTH": "first", "RELATIVE_BASE": datetime.now()}
#     )
#     if parsed_date:
#         return parsed_date.strftime("%d-%m-%Y")
#     return None

# def validate_leave_type(leave_type):
#     if not leave_type:
#         return None
#     for allowed in allowed_leave_types:
#         if leave_type.strip().lower() == allowed.lower():
#             return allowed
#     return None

# def auto_extract_fields(user_input, collected_data):
#     user_input_lower = user_input.lower()
#     for keyword in allowed_leave_types:
#         if keyword.lower() in user_input_lower:
#             collected_data["leave_type"] = keyword
#             break
#     name_match = re.search(r"(?:I am|This is|I'm|My name is)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", user_input)
#     if name_match:
#         collected_data["employee_name"] = name_match.group(1)
#     date_parts = re.findall(r"from (.*?) to (.*)", user_input, re.IGNORECASE)
#     if date_parts:
#         from_candidate, to_candidate = date_parts[0]
#         from_parsed = normalize_date(from_candidate.strip())
#         to_parsed = normalize_date(to_candidate.strip())
#         if from_parsed:
#             collected_data["from_date"] = from_parsed
#         if to_parsed:
#             collected_data["to_date"] = to_parsed

# def verify_employee(employee_name, employee_id=None):
#     # Search for all matches with the name
#     matches = list(employees_col.find({"employee_name": {"$regex": f"{employee_name}", "$options": "i"}}))
    
#     if len(matches) == 0:
#         return False, None
#     elif len(matches) == 1:
#         return True, matches[0]
#     else:
#         # Multiple employees found
#         if employee_id:
#             # User provided employee_id to disambiguate
#             for emp in matches:
#                 if emp["employee_id"].lower() == employee_id.lower():
#                     return True, emp
#             return False, None  # Invalid employee_id
#         else:
#             # Ask user to provide employee_id
#             print("Assistant: Multiple employees found with this name. Please provide your employee ID to continue.")
#             emp_id_input = input("Enter your Employee ID: ").strip()
#             return verify_employee(employee_name, employee_id=emp_id_input)

# def verify_leave_availability(emp_record, from_date, to_date):
#     try:
#         dt_from = datetime.strptime(from_date, "%d-%m-%Y")
#         dt_to = datetime.strptime(to_date, "%d-%m-%Y")
#         today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
#     except Exception:
#         return False, 0, "Invalid date format. Use DD-MM-YYYY."

#     if dt_from < today or dt_to < today:
#         return False, 0, "Leave dates cannot be in the past."
#     leave_days = (dt_to - dt_from).days + 1
#     if leave_days <= 0:
#         return False, leave_days, "to_date must be same or after from_date."
#     if leave_days > emp_record["available_leaves"]:
#         return False, leave_days, f"Requested {leave_days} days but only {emp_record['available_leaves']} available."
#     return True, leave_days, ""

# def reset_conversation():
#     collected_data = {field: None for field in required_fields}
#     messages = [SystemMessage(content=system_prompt)]
#     return collected_data, messages

# # -------------------
# # 5. Conversation Loop
# # -------------------
# print("Hello! I am your leave assistant. Please tell me about your leave request.")

# collected_data, messages = reset_conversation()
# emp_record = None

# while True:
#     user_input = input("User: ")
#     auto_extract_fields(user_input, collected_data)

#     # Employee verification
#     if collected_data["employee_name"] and not emp_record:
#         valid_emp, emp_record = verify_employee(collected_data["employee_name"])
#         if not valid_emp:
#             print("Assistant: Employee not found or invalid ID. Please enter a valid employee name.")
#             collected_data["employee_name"] = None
#             continue
#         collected_data["employee_id"] = emp_record["employee_id"]

#     # Show context
#     context_summary = "Collected so far:\n" + "\n".join([f"- {k}: {v if v else '[missing]'}" for k, v in collected_data.items()])
#     prompt_message = f"{user_input}\n\n{context_summary}\nPlease only ask for missing or invalid fields."
#     messages.append(HumanMessage(content=prompt_message))

#     # LLM response
#     result = chat.generate([messages])
#     response = result.generations[0][0].message
#     print("Assistant:", response.content)
#     messages.append(SystemMessage(content=response.content))

#     extracted = extract_json(response.content)
#     for key in required_fields:
#         if extracted.get(key):
#             if "date" in key:
#                 parsed = normalize_date(extracted[key])
#                 if parsed:
#                     collected_data[key] = parsed
#             elif key == "leave_type":
#                 valid_type = validate_leave_type(extracted[key])
#                 if valid_type:
#                     collected_data[key] = valid_type
#             elif key != "employee_id":  # employee_id is auto/fetched
#                 collected_data[key] = extracted[key]

#     # Check if all fields collected
#     if all([collected_data["employee_name"], collected_data["leave_type"], collected_data["from_date"], collected_data["to_date"]]):
#         if not emp_record:
#             print("Assistant: Employee record not found. Please enter a valid employee name.")
#             collected_data["employee_name"] = None
#             continue

#         is_valid_leave, leave_days, message = verify_leave_availability(emp_record, collected_data["from_date"], collected_data["to_date"])
#         if not is_valid_leave:
#             print(f"Assistant: {message}")
#             collected_data["from_date"] = None
#             collected_data["to_date"] = None
#             continue

#         # Final verification before updating database
#         final_json = {
#             "employee_name": collected_data["employee_name"],
#             "employee_id": collected_data["employee_id"],
#             "leave_type": collected_data["leave_type"],
#             "from_date": collected_data["from_date"],
#             "to_date": collected_data["to_date"]
#         }

#         print("\nAssistant: Please verify your leave details before submission:")
#         print(json.dumps(final_json, indent=2))
#         confirm = input("Confirm? (Yes/No): ").strip().lower()
#         if confirm == "yes":
#             leave_col.insert_one(final_json)
#             employees_col.update_one(
#                 {"employee_id": collected_data["employee_id"]},
#                 {"$inc": {"taken_leaves": leave_days, "available_leaves": -leave_days}}
#             )
#             print("\n Leave successfully applied!")
#             break
#         else:
#             print("Assistant: Okay, please provide the updated details.")
#             collected_data, messages = reset_conversation()
#             emp_record = None










# # ---------------------------------------------DON'T TOUCH THE CODE ABOVE-------------------------------------












# # -------------------
# # Imports
# # -------------------
# from langchain_google_genai import ChatGoogleGenerativeAI
# from langchain.schema import HumanMessage, SystemMessage
# from pymongo import MongoClient
# import dateparser
# import json
# import re
# from dotenv import load_dotenv
# from datetime import datetime

# load_dotenv()

# # -------------------
# # 1. Setup Chat Model
# # -------------------
# chat = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite")

# # -------------------
# # 2. MongoDB Setup
# # -------------------
# client = MongoClient("mongodb://localhost:27017/")
# db = client["company_db"]
# employees_col = db["employees"]
# leave_col = db["leave_applications"]

# # -------------------
# # 3. System Prompt
# # -------------------
# current_datetime = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
# system_prompt = f"""
# You are a professional leave application assistant.
# The current date and time is: {current_datetime}.
# Collect exactly the following fields: employee_name, leave_type, from_date, to_date.
# Use JSON format for all responses, like:

# {{
#   "employee_name": "",
#   "employee_id": "",
#   "leave_type": "",
#   "from_date": "",
#   "to_date": ""
# }}

# - Extract details from user input if possible.
# - Only ask for missing or invalid fields.
# - Validate leave_type (Sick, Vacation, Casual, Miscellaneous), case-insensitive.
# - Normalize natural language dates to DD-MM-YYYY.
# - Ensure from_date <= to_date and dates are not in the past.
# - Do not repeat already collected fields.
# - Ignore irrelevant input and keep the conversation focused on leave application.

# Provide both the normal generated output and also English statements.
# """

# # -------------------
# # 4. Helper Functions
# # -------------------
# allowed_leave_types = ["Sick", "Vacation", "Casual", "Miscellaneous"]
# required_fields = ["employee_name", "leave_type", "from_date", "to_date"]

# def extract_json(text):
#     match = re.search(r'\{.*\}', text, re.DOTALL)
#     if match:
#         try:
#             return json.loads(match.group())
#         except:
#             return {}
#     return {}

# def normalize_date(date_str):
#     if not date_str:
#         return None
#     parsed_date = dateparser.parse(
#         date_str,
#         settings={"DATE_ORDER": "DMY", "PREFER_DAY_OF_MONTH": "first", "RELATIVE_BASE": datetime.now()}
#     )
#     if parsed_date:
#         return parsed_date.strftime("%d-%m-%Y")
#     return None

# def validate_leave_type(leave_type):
#     if not leave_type:
#         return None
#     for allowed in allowed_leave_types:
#         if leave_type.strip().lower() == allowed.lower():
#             return allowed
#     return None

# def auto_extract_fields(user_input, collected_data):
#     user_input_lower = user_input.lower()
#     for keyword in allowed_leave_types:
#         if keyword.lower() in user_input_lower:
#             collected_data["leave_type"] = keyword
#             break
#     name_match = re.search(r"(?:I am|This is|I'm|My name is)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", user_input)
#     if name_match:
#         collected_data["employee_name"] = name_match.group(1)
#     date_parts = re.findall(r"from (.*?) to (.*)", user_input, re.IGNORECASE)
#     if date_parts:
#         from_candidate, to_candidate = date_parts[0]
#         from_parsed = normalize_date(from_candidate.strip())
#         to_parsed = normalize_date(to_candidate.strip())
#         if from_parsed:
#             collected_data["from_date"] = from_parsed
#         if to_parsed:
#             collected_data["to_date"] = to_parsed

# def verify_employee(employee_name, employee_id=None):
#     matches = list(employees_col.find({"employee_name": {"$regex": f"{employee_name}", "$options": "i"}}))
    
#     if len(matches) == 0:
#         return False, None
#     elif len(matches) == 1:
#         return True, matches[0]
#     else:
#         if employee_id:
#             for emp in matches:
#                 if emp["employee_id"].lower() == employee_id.lower():
#                     return True, emp
#             return False, None
#         else:
#             print("Assistant: Multiple employees found with this name. Please provide your employee ID to continue.")
#             emp_id_input = input("Enter your Employee ID: ").strip()
#             return verify_employee(employee_name, employee_id=emp_id_input)

# def verify_leave_availability(emp_record, from_date, to_date):
#     try:
#         dt_from = datetime.strptime(from_date, "%d-%m-%Y")
#         dt_to = datetime.strptime(to_date, "%d-%m-%Y")
#         today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
#     except Exception:
#         return False, 0, "Invalid date format. Use DD-MM-YYYY."

#     # if dt_from < today or dt_to < today:
#     #     return False, 0, "Leave dates cannot be in the past."
#     leave_days = (dt_to - dt_from).days + 1
#     if leave_days <= 0:
#         return False, leave_days, "to_date must be same or after from_date."
#     if leave_days > emp_record["available_leaves"]:
#         return False, leave_days, f"Requested {leave_days} days but only {emp_record['available_leaves']} available."
#     return True, leave_days, ""

# def reset_conversation():
#     collected_data = {field: None for field in required_fields}
#     messages = [SystemMessage(content=system_prompt)]
#     return collected_data, messages

# # -------------------
# # 5. Conversation Loop
# # -------------------
# print("Hello! I am your leave assistant. Please tell me about your leave request.")

# collected_data, messages = reset_conversation()
# emp_record = None

# while True:
#     user_input = input("User: ")
#     auto_extract_fields(user_input, collected_data)

#     # Employee verification
#     if collected_data["employee_name"] and not emp_record:
#         valid_emp, emp_record = verify_employee(collected_data["employee_name"])
#         if not valid_emp:
#             print("Assistant: Employee not found or invalid ID. Please enter a valid employee name.")
#             collected_data["employee_name"] = None
#             continue
#         collected_data["employee_id"] = emp_record["employee_id"]

#     # Check if employee has any leaves left
#     if emp_record:
#         if emp_record["available_leaves"] <= 0:
#             print("Assistant: You have 0 available leaves. Please contact the authority for further assistance.")
#             collected_data, messages = reset_conversation()
#             emp_record = None
#             continue

#     # Show context
#     context_summary = "Collected so far:\n" + "\n".join([f"- {k}: {v if v else '[missing]'}" for k, v in collected_data.items()])
#     prompt_message = f"{user_input}\n\n{context_summary}\nPlease only ask for missing or invalid fields."
#     messages.append(HumanMessage(content=prompt_message))

#     # LLM response
#     result = chat.generate([messages])
#     response = result.generations[0][0].message
#     print("Assistant:", response.content)
#     messages.append(SystemMessage(content=response.content))

#     extracted = extract_json(response.content)
#     for key in required_fields:
#         if extracted.get(key):
#             if "date" in key:
#                 parsed = normalize_date(extracted[key])
#                 if parsed:
#                     collected_data[key] = parsed
#             elif key == "leave_type":
#                 valid_type = validate_leave_type(extracted[key])
#                 if valid_type:
#                     collected_data[key] = valid_type
#             elif key != "employee_id":
#                 collected_data[key] = extracted[key]

#     # Check if all fields collected
#     if all([collected_data["employee_name"], collected_data["leave_type"], collected_data["from_date"], collected_data["to_date"]]):
#         if not emp_record:
#             print("Assistant: Employee record not found. Please enter a valid employee name.")
#             collected_data["employee_name"] = None
#             continue

#         is_valid_leave, leave_days, message = verify_leave_availability(emp_record, collected_data["from_date"], collected_data["to_date"])
#         if not is_valid_leave:
#             print(f"Assistant: {message}")
#             collected_data["from_date"] = None
#             collected_data["to_date"] = None
#             continue

#         # Final verification before updating database
#         final_json = {
#             "employee_name": collected_data["employee_name"],
#             "employee_id": collected_data["employee_id"],
#             "leave_type": collected_data["leave_type"],
#             "from_date": collected_data["from_date"],
#             "to_date": collected_data["to_date"]
#         }

#         print("\nAssistant: Please verify your leave details before submission:")
#         print(json.dumps(final_json, indent=2))
#         confirm = input("Confirm? (Yes/No): ").strip().lower()
#         if confirm == "yes":
#             leave_col.insert_one(final_json)
#             employees_col.update_one(
#                 {"employee_id": collected_data["employee_id"]},
#                 {"$inc": {"taken_leaves": leave_days, "available_leaves": -leave_days}}
#             )
#             print("\n Leave successfully applied!")
#             break
#         else:
#             print("Assistant: Okay, please provide the updated details.")
#             collected_data, messages = reset_conversation()
#             emp_record = None













# # ------------------------------------------DON'T TOUCH THE ABOVE CODE------------------------------------------















# -------------------
# Imports
# -------------------
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage, SystemMessage
from pymongo import MongoClient
import dateparser
import json
import re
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
client = MongoClient("mongodb://localhost:27017/")
db = client["company_db"]
employees_col = db["employees"]
leave_col = db["leave_applications"]

# -------------------
# 3. System Prompt
# -------------------
current_datetime = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
system_prompt = f"""
You are a professional leave application assistant.
The current date and time is: {current_datetime}.
Collect exactly the following fields: employee_name, leave_type, from_date, to_date.
Use JSON format for all responses, like:

{{
  "employee_name": "",
  "employee_id": "",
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
- Be careful and dont return unecessary statements or instructions
"""

# ---------------------------------------------
# 4. Helper Functions For assist with the tasks
# ---------------------------------------------
allowed_leave_types = ["Sick", "Vacation", "Casual", "Miscellaneous"]
required_fields = ["employee_name", "leave_type", "from_date", "to_date"]

# Function to extract the json file
def extract_json(text):
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except:
            return {}
    return {}

# FUnction to normalize the format of the leave dates
def normalize_date(date_str):
    if not date_str:
        return None
    parsed_date = dateparser.parse(
        date_str,
        settings={"DATE_ORDER": "DMY", "PREFER_DAY_OF_MONTH": "first", "RELATIVE_BASE": datetime.now()}
    )
    if parsed_date:
        return parsed_date.strftime("%d-%m-%Y")
    return None

# Function to validate the leave type
def validate_leave_type(leave_type):
    if not leave_type:
        return None
    for allowed in allowed_leave_types:
        if leave_type.strip().lower() == allowed.lower():
            return allowed
    return None

# Function to auto extract the required fields from the text[Helping the chatmodel]
def auto_extract_fields(user_input, collected_data):
    user_input_lower = user_input.lower()
    for keyword in allowed_leave_types:
        if keyword.lower() in user_input_lower:
            collected_data["leave_type"] = keyword
            break
    name_match = re.search(r"(?:I am|This is|I'm|My name is)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", user_input)
    if name_match:
        collected_data["employee_name"] = name_match.group(1)
    date_parts = re.findall(r"from (.*?) to (.*)", user_input, re.IGNORECASE)
    if date_parts:
        from_candidate, to_candidate = date_parts[0]
        from_parsed = normalize_date(from_candidate.strip())
        to_parsed = normalize_date(to_candidate.strip())
        if from_parsed:
            collected_data["from_date"] = from_parsed
        if to_parsed:
            collected_data["to_date"] = to_parsed

# Function to verify if the Employee actually exist in the database or not
def verify_employee(employee_name, employee_id=None):
    matches = list(employees_col.find({"employee_name": {"$regex": f"{employee_name}", "$options": "i"}}))
    
    if len(matches) == 0:
        return False, None
    elif len(matches) == 1:
        return True, matches[0]
    else:
        if employee_id:
            for emp in matches:
                if emp["employee_id"].lower() == employee_id.lower():
                    return True, emp
            return False, None
        else:
            print("Assistant: Multiple employees found with this name. Please provide your employee ID to continue.")
            emp_id_input = input("Enter your Employee ID: ").strip()
            return verify_employee(employee_name, employee_id=emp_id_input)

# Fuction to check if their are any leaves left for an employee
def verify_leave_availability(emp_record, from_date, to_date):
    try:
        dt_from = datetime.strptime(from_date, "%d-%m-%Y")
        dt_to = datetime.strptime(to_date, "%d-%m-%Y")
    except Exception:
        return False, 0, "Invalid date format. Use DD-MM-YYYY."

    # Allow past dates now (removed past-date restriction)
    leave_days = (dt_to - dt_from).days + 1
    if leave_days <= 0:
        return False, leave_days, "to_date must be same or after from_date."
    if leave_days > emp_record["available_leaves"]:
        return False, leave_days, f"Requested {leave_days} days but only {emp_record['available_leaves']} available."
    return True, leave_days, ""

# Funcion to reset the values to NULL
def reset_conversation():
    collected_data = {field: None for field in required_fields}
    messages = [SystemMessage(content=system_prompt)]
    return collected_data, messages

# -------------------
# 5. Conversation Loop
# -------------------
print("Hello! I am your leave assistant. Please tell me about your leave request.")

collected_data, messages = reset_conversation()
emp_record = None

while True:
    user_input = input("User: ")
    auto_extract_fields(user_input, collected_data)

    # Employee verification
    if collected_data["employee_name"] and not emp_record:
        valid_emp, emp_record = verify_employee(collected_data["employee_name"])
        if not valid_emp:
            print("Assistant: Employee not found. Please enter a valid employee name.")
            collected_data["employee_name"] = None
            continue
        collected_data["employee_id"] = emp_record["employee_id"]


        print("\n Verified Employee Record:")
        print(json.dumps({
            "Employee_Name": emp_record["employee_name"],
            "Employee_ID": emp_record["employee_id"],
            "Email": emp_record["user_email"],
            "Total_Leaves": emp_record["total_leaves"],
            "Taken_Leaves": emp_record["taken_leaves"],
            "Available_Leaves": emp_record["available_leaves"]
        }, indent=2))
        print()

        # If employee has no available leaves
        if emp_record["available_leaves"] <= 0:
            print("Assistant: You have 0 available leaves. Please contact the authority for further assistance.")
            collected_data, messages = reset_conversation()
            emp_record = None
            continue

    # LLM context
    context_summary = "Collected so far:\n" + "\n".join(
        [f"- {k}: {v if v else '[missing]'}" for k, v in collected_data.items()]
    )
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
            elif key != "employee_id":
                collected_data[key] = extracted[key]

    # Once all fields are collected
    if all([collected_data["employee_name"], collected_data["leave_type"], collected_data["from_date"], collected_data["to_date"]]):
        if not emp_record:
            print("Assistant: Employee record not found. Please enter a valid employee name.")
            collected_data["employee_name"] = None
            continue

        is_valid_leave, leave_days, message = verify_leave_availability(
            emp_record, collected_data["from_date"], collected_data["to_date"]
        )
        if not is_valid_leave:
            print(f"Assistant: {message}")
            collected_data["from_date"] = None
            collected_data["to_date"] = None
            continue

        final_json = {
            "employee_name": collected_data["employee_name"],
            "employee_id": collected_data["employee_id"],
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
                {"employee_id": collected_data["employee_id"]},
                {"$inc": {"taken_leaves": leave_days, "available_leaves": -leave_days}}
            )
            print("\n Leave successfully applied!")
            break
        else:
            print("Assistant: Okay, please provide the updated details.")
            collected_data, messages = reset_conversation()
            emp_record = None