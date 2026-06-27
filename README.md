# Prompt Parser

This prompt parser parses natural language commands into structured JSON, validates them, and executes real actions (creating a shopping list, sending email, logging reminders).

## Why did I create this?

LLMs are very unreliable — results change with each iteration, even with the same input. This makes execution risky without predictable answers from the LLM. We can use JSON to provide structure to its answers from free-form text input, and validate the result before it reaches execution. JSON also lets us map structured output directly onto specific functions the user can trigger, instead of trying to parse intent from raw sentences each time.

## How it works

```
User input → Groq LLM → JSON output → Validation → Function execution
```

1. The user types a natural language command (e.g. *"buy milk, remind me to call mom at 6, and email boss about the report"*).
2. The LLM (via Groq) parses this into structured JSON — a list of tasks, each with a `function` and `args`.
3. Each task is validated — missing or unresolved fields (including the LLM saying `"unknown"`) are flagged and skipped rather than executed blindly.
4. Valid tasks are routed to their matching function:
   - **email** → sends a real email via the Gmail API
   - **buy** → appends the item to a local shopping list
   - **remind** → logs the reminder and time to a local file

## Setup

### 1. Clone and install dependencies

```bash
git clone <your-repo-url>
cd prompt-parser
pip install -r requirements.txt
```

### 2. Groq API key

You need your own API key from [Groq](https://console.groq.com) — the free tier is enough for this project.

1. Copy `.env.example` to `.env`.
2. Add your key:
   ```
   GROQ_API_KEY=your_key_here
   ```

### 3. Gmail integration (optional — required only for the email feature)

The email feature requires your own Google OAuth credentials — these are personal and **not included** in this repo. If you skip this setup, email tasks will be safely skipped rather than crashing the program.

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and create a new project (or select an existing one).
2. Navigate to **APIs & Services > Library**, search for **Gmail API**, and click **Enable**.
3. Go to **APIs & Services > OAuth consent screen**. Choose **External**, fill in basic app info (app name, support email, developer contact), and save.
4. Go to **APIs & Services > Credentials**. Click **Create Credentials > OAuth client ID**, choose **Desktop app** as the type, and create it.
5. Download the resulting JSON file, rename it to `credentials.json`, and place it in the project's root folder.
6. Run the program. On first run, a browser window will open asking you to log in and approve access. After approving, a `token.json` file will be created automatically — you won't need to log in again after that.

> **Note:** `credentials.json` and `token.json` contain sensitive account access and should never be committed to version control (already excluded via `.gitignore`).

### 4. Contacts file (for email)

Add a `contacts.json` file mapping names to email addresses, e.g.:

```json
{
  "mom": "mom@example.com",
  "boss": "boss@example.com"
}
```

## Usage

```bash
python main.py
```

Example input:

```
buy milk, remind me to call mom at 6, and email boss about the report
```

This will:
- Add `milk` to `shopping_list.txt`
- Log a reminder for "call mom" at "6" to `reminders_log.txt`
- Send a real email to whoever "boss" resolves to in `contacts.json`

## Known limitations

- **Single-shot parsing** — there's no retry or self-correction loop yet. If the LLM produces structurally invalid JSON, the task is currently just skipped rather than retried.
- **Semantic ambiguity isn't fully solved** — ambiguous inputs (e.g. a bare time like "10" with no am/pm) can still be misinterpreted, since this is a limitation of prompting, not something validation can catch.
- **Fixed function list** — the program only recognizes a pre-defined set of functions (`email`, `buy`, `remind`). It doesn't dynamically learn or register new ones.
- **No scheduling yet** — reminders are logged, not actually triggered as notifications at the right time.
- **Not a multi-step agent** — each input is parsed and executed once. There's no planning, memory, or feedback loop between steps.

## What I learned

Building this surfaced a distinction that isn't obvious until you hit it: **structural validity and semantic correctness are different problems.** JSON validation can catch malformed or missing fields cheaply and reliably in code — but it can't catch a confidently wrong answer, like an LLM inferring "pm" for a time the user never specified. That gap is why the prompt design (explicit field definitions, worked examples, "preserve verbatim" instructions) matters as much as the validation layer itself — they're solving two different failure modes, not the same one.
