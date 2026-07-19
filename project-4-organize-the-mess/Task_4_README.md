# Project 4 — Organize the Mess

## Overview

This project safely analyzes a messy folder to find duplicate files, large files, old files, and files that can be grouped by type.

## AI Tool Used

- ChatGPT

## Safety Approach

- Worked only on a backup copy of the folder
- Ran a dry run before making changes
- Reviewed the complete cleanup plan
- Required approval before execution
- Copied files into a new organized folder
- Did not delete, move, rename, or overwrite original files

## How to Run

```powershell
& "C:\Python314\python.exe" "organize_the_mess.py" "C:\path\to\your\backup-folder"
```

After reviewing the generated plan, use the execution command shown by the script and type:

```text
I APPROVE
```

## Verification

I reviewed the dry-run report, checked the proposed file locations, and spot-checked the organized output. The original folder remained unchanged.

## What I Learned

I learned that file automation should be transparent, reversible, and approved by the user before making any changes.
