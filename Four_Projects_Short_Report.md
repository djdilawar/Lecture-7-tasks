# Four AI-Assisted Projects — Short Report

**Student:** Mohammad Dilawar Jan (DJ)  
**AI tool used:** ChatGPT by OpenAI

---

## Project 1 — Money Detective

### Problem Solved

This project analyzes bank-statement transactions to find recurring charges, repeated merchants, possible duplicate payments, and subscriptions that may no longer be needed.

### AI Tool Used

ChatGPT was used to create the Python script, improve the transaction-detection rules, explain the code, and prepare the documentation.

### Prompts

**Initial prompt:**

> Write me a script that finds recurring charges, possibly for recurring subscriptions or duplicate or repeated payments, using my June bank statement.

**Improved prompt:**

> Keep the original transaction descriptions, normalize merchant names, flag recurring charges, detect repeated merchants and possible duplicates, and save the results in an organized format. Do not automatically label a charge as unauthorized or cancel anything.

### Verification

I compared the script’s results with the original statement and my subscription account. The script correctly identified MasterClass as a recurring charge.

### What Worked and Problems Faced

The recurring-charge detection and merchant matching worked well. However, bank-statement PDF layouts can vary, and scanned statements may not contain readable text. A repeated charge also does not always mean it is incorrect, so every result requires manual review.

### Final Result and Lesson

I found that the MasterClass subscription was no longer needed and canceled it separately. I learned that an AI-generated financial tool should identify possible issues, while the user makes the final decision.

---

## Project 2 — What’s My Grade, Really?

### Problem Solved

This project calculates an accurate course grade using the teacher’s actual rules, including category weights and dropping the lowest assignment and quiz scores.

### AI Tool Used

ChatGPT was used to create the grade calculator, apply the grading rules, correct the passing target, and verify the calculation.

### Prompts

**Initial prompt:**

> Build a grade calculator using my assignment, quiz, midterm, and final-exam scores. Apply the category weights and drop the lowest assignment and quiz scores.

**Improved prompt:**

> The grade needed to pass is 70%, not 100%. Update the script, show each category’s weighted contribution, calculate the final grade, and clearly state whether I passed.

### Verification

I manually checked the quiz category:

```text
Drop the 76% quiz.
(97 + 90) / 2 = 93.5%
93.5 × 15% = 14.025 weighted points
```

The complete manual calculation matched the script.

### What Worked and Problems Faced

The script correctly dropped the lowest scores and applied the weights. The original target was mistakenly entered as 100%, but it was later corrected to the actual 70% passing requirement.

### Final Result and Lesson

The calculated course grade was **90.075%**, which is above the 70% passing requirement. I learned that accurate rules and targets are just as important as correct arithmetic.

---

## Project 3 — The Books Don’t Match

### Problem Solved

This project reconciles a known expected collection total with messy digital payment records containing inconsistent names, abbreviations, and unclear descriptions.

### AI Tool Used

ChatGPT was used to create the reconciliation logic, apply name-matching rules, calculate balances, and identify the people requiring follow-up.

### Prompts

**Initial prompt:**

> Help me reconcile a known hand-counted total with messy digital payment records and identify who is responsible for the difference.

**Improved prompt:**

> The expected total is $200 because eight people were expected to contribute $25 each. Keep the raw records unchanged, apply my alias rules, show each person’s expected and paid amounts, calculate the total gap, and identify everyone requiring follow-up.

### Verification

The expected total was already known:

```text
8 people × $25 = $200
```

The digital records totaled $170, leaving a $30 gap. The individual balances were a $5 underpayment and one missing $25 payment:

```text
$5 + $25 = $30
$170 + $30 = $200
```

### What Worked and Problems Faced

The alias rules successfully connected inconsistent payment descriptions to the correct fictional contributors. The main difficulty was that the script could not safely guess who an unclear payment belonged to; those rules had to be supplied by the user.

### Final Result and Lesson

The full $30 difference was explained. I learned that successful reconciliation requires both correct mathematics and transparent interpretation rules.

---

## Project 4 — Organize the Mess

### Problem Solved

This project safely analyzes a messy folder to find exact duplicates, same-name files, large files, old files, and files that can be grouped by type.

### AI Tool Used

ChatGPT was used to design the safety process, create the Python script, prepare the dry-run and approval workflow, and troubleshoot the PowerShell commands.

### Prompts

**Initial prompt:**

> Help me complete Task 4 using a genuinely messy folder on my computer.

**Improved prompt:**

> I will work on a backup copy. Show me the complete plan before touching anything and wait for my approval. The default must be a dry run. Find duplicate, large, old, and same-name files, group them by type, and never delete, move, rename, or overwrite source files.

### Verification

I ran the script on a backup folder named `Downloads - Task 4 Backup`. The dry-run output confirmed that no source files were changed. I reviewed the generated CSV and Markdown plan before considering execution.

### What Worked and Problems Faced

The script created a complete file-by-file plan and protected the original files. The first command incorrectly pointed Python to a folder and caused a `can't find '__main__' module` error. Another PowerShell command failed because it was missing the `&` call operator. Using the full script path with `&` solved the issue.

### Final Result and Lesson

The dry run successfully analyzed the backup folder while keeping the originals untouched. I learned that file automation should always use a backup, a dry run, human approval, new output locations, and verification logs.

> Add the exact file, duplicate, large-file, and old-file counts from your generated `dry_run_summary.md` before final submission.

---

## Overall Reflection

These projects followed the “client, not coder” approach. I described each real problem, gave the AI the required rules and known facts, reviewed the generated scripts, and verified every result independently. I learned that AI is most useful when instructions are specific, outputs are explainable, sensitive information is protected, and the user remains responsible for final decisions.
