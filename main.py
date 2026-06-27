from groq import Groq
import json
import os
from send_email import send_email, resolve_email
from dotenv import load_dotenv
load_dotenv()

client = Groq(api_key= os.environ.get("GROQ_API_KEY"))

def parse_to_json(user_input: str) -> dict:
    response = client.chat.completions.create( #type: ignore
        model = "llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": (
                    "Convert the user's request into JSON: "
                    '{"tasks": [{"function": "...", "args": {...}}]}. '
                    "function MUST be one of: buy, call, email, remind, unknown. "
                    "Use 'unknown' if the request doesn't clearly match one of these. "
                    "args depends on the function — for example buy needs {item}, "
                    "call needs {person}, remind needs {task, time}, "
                    "email needs to, subject, body and summarize the body and make sure it is clear with proper email structure."
                    "if there are multiple recipients of the email, separate them into different tasks."
                    "items to be bought requires it to be separated, only one item at a time."
                    "Respond with ONLY the JSON object."
            )
            },
            {"role":"user", "content":user_input}
        ],
        response_format={"type":"json_object"}
    )
    raw = response.choices[0].message.content
    return json.loads(raw) # type: ignore

def validate(parsed: dict) -> list[str]:
    errors = []
    tasks = parsed.get("tasks")

    if not tasks or not isinstance(tasks, list):
        errors.append("No tasks found")
        return errors

    for i, task in enumerate(tasks):
        function = task.get("function")
        args = task.get("args", {})

        if not function or function == "unknown":
            errors.append(f"Task {i}: function missing or unknown")
            continue  # no point checking args if we don't even know the function

        if not isinstance(args, dict):
            errors.append(f"Task {i}: args is not a dict")
            continue

        for key, value in args.items():
            if value is None or value == "" or value == "unknown":
                errors.append(f"Task {i}: arg '{key}' is missing or unknown")

    return errors

def execute(parsed: dict):
    for task in parsed.get("tasks", []):
        function = task.get('function')
        args = task.get('args', {})
        print(f"[EXECUTING] function={function} args={task.get('args')}")
        
        match function:
            case "email":
                with open("email_list.json", "r") as f:
                    contacts  = json.load(f)
                
                to_name = args.get("to")
                to_email = resolve_email(to_name, contacts) #type: ignore
                if to_email is None:
                    print(f"[SKIPPED] no email found for '{to_name}'")
                else:
                    send_email(to=to_email, subject=args.get("subject"), body=args.get("body"))

            case "remind":
                execute_remind(args)
                
            
            case "buy":
                execute_buy(args)
                

def execute_buy(args: dict):
    item = args.get("item")
    with open("shop_list.txt", "a") as f:
        f.write(f"{item}\n")
        print(f"[ADDED TO LIST] {item}")
        
        
def execute_remind(args: dict):
    task = args.get("task")
    time = args.get("time")
    with open("reminders_log.txt", "a") as f:
        f.write(f"{task} at {time}\n")
    print(f"[LOGGED REMINDER] {task} at {time}")
                
                
        
if __name__ == "__main__":
    user_input = "buy milk, eggs, sugar, bacon, and parmasean and bacon. remind me to buy that around 9pm"
    parsed = parse_to_json(user_input)
    print("Parsed JSON:", parsed)
    validated = validate(parsed)
    if not validated:
        execute(parsed)
    else:
        print("Errors: ", validated)
    