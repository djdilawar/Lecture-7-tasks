# Task 4 — Prompts Used

## Initial Prompt

> Now we have to do Task 4 just like we did the first three tasks:
>
> **Task 4 — Organize the Mess (The Files You Forgot)**
>
> Create a safe file-cleanup project that works on a backup copy of a messy folder. The script should:
>
> - Find duplicate files by name or content
> - Flag very large files
> - Flag old or forgotten files
> - Group files by type
> - Show a complete dry-run plan before making any changes
> - Wait for approval before execution
> - Write results to new folders instead of overwriting originals
> - Keep the original files untouched

## Improved Safety Prompt

> Show me your full plan first—every file you would move, delete, rename, or copy—and wait for my approval before touching anything.
>
> Do not delete, move, rename, overwrite, or copy any file during the dry run. Work only on a backup copy. After approval, copy files into a new organized folder and place suspected duplicates in a separate review folder instead of deleting them.

## Troubleshooting Prompt 1

> I received this error:
>
> `C:\Python314\python.exe: can't find '__main__' module in 'C:\Users\djdil\Downloads\Task_4_Organize_the_Mess_Package'`
>
> Help me run the correct Python script from the extracted package.

## Troubleshooting Prompt 2

> I ran this command in PowerShell:
>
> `"C:\Python314\python.exe" organize_the_mess.py`
>
> PowerShell returned:
>
> `Unexpected token 'organize_the_mess.py' in expression or statement.`
>
> Give me the correct PowerShell command.

## Final Working PowerShell Command

```powershell
& "C:\Python314\python.exe" "C:\Users\djdil\Downloads\Task_4_Organize_the_Mess_Package\organize_the_mess.py" "C:\Users\djdil\OneDrive\Desktop\Downloads - Task 4 Backup"
```

## Prompt for the Short README

> Make me a short README Markdown file for Task 4 only and make it downloadable.

## Prompt for the Task 4 Prompt File

> Convert the prompts used for Task 4 only into a downloadable Markdown file.
