#!/usr/bin/env python3
"""
Task 4 — Organize the Mess (The Files You Forgot)

SAFE DESIGN
-----------
1. Run only on a backup copy of your messy folder.
2. Default mode is DRY RUN. It analyzes files and writes a complete plan.
3. Execution requires BOTH:
      --execute
      --plan "path/to/cleanup_plan.json"
   and an exact typed confirmation.
4. Execution only COPIES files into a new Organized_Output folder.
5. It never deletes, moves, renames, or overwrites source files.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


DEFAULT_LARGE_MB = 100
DEFAULT_OLD_DAYS = 365
CHUNK_SIZE = 1024 * 1024


CATEGORY_EXTENSIONS = {
    "Images": {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff",
        ".webp", ".heic", ".svg", ".ico", ".raw"
    },
    "Videos": {
        ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".m4v", ".webm",
        ".flv", ".mpeg", ".mpg"
    },
    "Audio": {
        ".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".wma"
    },
    "Documents": {
        ".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".md",
        ".epub", ".pages"
    },
    "Spreadsheets": {
        ".xls", ".xlsx", ".xlsm", ".csv", ".ods", ".numbers"
    },
    "Presentations": {
        ".ppt", ".pptx", ".odp", ".key"
    },
    "Archives": {
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"
    },
    "Installers": {
        ".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".appx", ".msix"
    },
    "Code": {
        ".py", ".js", ".ts", ".html", ".css", ".java", ".c", ".cpp",
        ".h", ".cs", ".php", ".rb", ".go", ".rs", ".sh", ".bat", ".ps1",
        ".sql", ".ipynb"
    },
    "Data": {
        ".json", ".xml", ".yaml", ".yml", ".parquet", ".db", ".sqlite",
        ".log"
    },
}


@dataclass
class FileRecord:
    source: str
    relative_source: str
    size_bytes: int
    size_mb: float
    modified_utc: str
    age_days: int
    extension: str
    category: str
    sha256: str
    exact_duplicate_group: str
    duplicate_name_group: str
    is_large: bool
    is_old: bool
    proposed_action: str
    proposed_destination: str
    notes: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Safely analyze and organize a BACKUP COPY of a messy folder."
    )
    parser.add_argument(
        "folder",
        type=Path,
        help="Path to the BACKUP COPY of the folder you want to analyze."
    )
    parser.add_argument(
        "--large-mb",
        type=int,
        default=DEFAULT_LARGE_MB,
        help=f"Flag files at or above this size in MB. Default: {DEFAULT_LARGE_MB}"
    )
    parser.add_argument(
        "--old-days",
        type=int,
        default=DEFAULT_OLD_DAYS,
        help=f"Flag files not modified for this many days. Default: {DEFAULT_OLD_DAYS}"
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Copy files according to an approved dry-run plan."
    )
    parser.add_argument(
        "--plan",
        type=Path,
        help="Path to cleanup_plan.json created by the dry run."
    )
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        while True:
            chunk = file_handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def classify_file(path: Path) -> str:
    lower_name = path.name.lower()
    if any(term in lower_name for term in ("screenshot", "screen shot", "snipping tool", "screen_capture")):
        return "Screenshots"

    extension = path.suffix.lower()
    for category, extensions in CATEGORY_EXTENSIONS.items():
        if extension in extensions:
            return category
    return "Other"


def safe_relative(path: Path, root: Path) -> Path:
    return path.resolve().relative_to(root.resolve())


def discover_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for current_root, dir_names, file_names in os.walk(root, followlinks=False):
        # Avoid common system/recycle folders.
        dir_names[:] = [
            name for name in dir_names
            if name not in {"$RECYCLE.BIN", "System Volume Information"}
        ]
        current = Path(current_root)
        for file_name in file_names:
            file_path = current / file_name
            try:
                if file_path.is_file() and not file_path.is_symlink():
                    files.append(file_path)
            except OSError:
                print(f"Warning: could not inspect {file_path}", file=sys.stderr)
    return sorted(files, key=lambda p: str(p).lower())


def unique_destination(candidate: Path, reserved: set[str]) -> Path:
    candidate_key = str(candidate).lower()
    if candidate_key not in reserved:
        reserved.add(candidate_key)
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    counter = 2
    while True:
        alternate = candidate.with_name(f"{stem}__copy_{counter}{suffix}")
        alternate_key = str(alternate).lower()
        if alternate_key not in reserved:
            reserved.add(alternate_key)
            return alternate
        counter += 1


def create_dry_run(root: Path, large_mb: int, old_days: int) -> Path:
    root = root.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Folder does not exist or is not a directory: {root}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    review_dir = root.parent / f"{root.name}_Cleanup_Review_{timestamp}"
    review_dir.mkdir(parents=False, exist_ok=False)
    organized_root = review_dir / "Organized_Output"

    print(f"Analyzing backup folder: {root}")
    files = discover_files(root)
    print(f"Files found: {len(files)}")

    raw_data = []
    hash_groups: dict[tuple[int, str], list[Path]] = defaultdict(list)
    name_groups: dict[str, list[Path]] = defaultdict(list)
    errors: list[dict[str, str]] = []

    for index, path in enumerate(files, start=1):
        if index == 1 or index % 100 == 0 or index == len(files):
            print(f"Hashing file {index} of {len(files)}...")
        try:
            stat = path.stat()
            file_hash = sha256_file(path)
            modified = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
            age_days = max(0, (datetime.now(timezone.utc) - modified).days)
            relative = safe_relative(path, root)

            item = {
                "path": path,
                "relative": relative,
                "size_bytes": stat.st_size,
                "size_mb": round(stat.st_size / (1024 * 1024), 2),
                "modified": modified.isoformat(),
                "age_days": age_days,
                "extension": path.suffix.lower() or "[no extension]",
                "category": classify_file(path),
                "sha256": file_hash,
            }
            raw_data.append(item)
            hash_groups[(stat.st_size, file_hash)].append(path)
            name_groups[path.name.lower()].append(path)
        except (OSError, PermissionError, ValueError) as exc:
            errors.append({"file": str(path), "error": str(exc)})

    exact_duplicate_ids: dict[str, str] = {}
    duplicate_number = 1
    for (_, file_hash), group in sorted(hash_groups.items(), key=lambda x: x[0][1]):
        if len(group) > 1:
            group_id = f"EXACT-{duplicate_number:03d}"
            duplicate_number += 1
            for path in group:
                exact_duplicate_ids[str(path)] = group_id

    duplicate_name_ids: dict[str, str] = {}
    name_number = 1
    for _, group in sorted(name_groups.items()):
        if len(group) > 1:
            group_id = f"NAME-{name_number:03d}"
            name_number += 1
            for path in group:
                duplicate_name_ids[str(path)] = group_id

    first_exact_path: dict[str, str] = {}
    reserved_destinations: set[str] = set()
    records: list[FileRecord] = []

    for item in raw_data:
        path = item["path"]
        exact_group = exact_duplicate_ids.get(str(path), "")
        name_group = duplicate_name_ids.get(str(path), "")
        notes = []

        if exact_group:
            if exact_group not in first_exact_path:
                first_exact_path[exact_group] = str(path)
                notes.append("First file in an exact-content duplicate group.")
                action = "COPY_PRIMARY"
                candidate = organized_root / item["category"] / path.name
            else:
                notes.append(
                    "Exact duplicate of: " + first_exact_path[exact_group]
                )
                action = "COPY_TO_DUPLICATES_REVIEW"
                candidate = organized_root / "Duplicates_Review" / exact_group / path.name
        else:
            action = "COPY_UNIQUE"
            candidate = organized_root / item["category"] / path.name

        destination = unique_destination(candidate, reserved_destinations)

        if destination.name != path.name:
            notes.append(
                "Destination filename gets a suffix only to avoid overwriting another copied file."
            )
        if item["size_mb"] >= large_mb:
            notes.append(f"Large file: at least {large_mb} MB.")
        if item["age_days"] >= old_days:
            notes.append(f"Old file: not modified for at least {old_days} days.")
        if name_group:
            notes.append("Another file has the same filename, although contents may differ.")

        records.append(
            FileRecord(
                source=str(path),
                relative_source=str(item["relative"]),
                size_bytes=item["size_bytes"],
                size_mb=item["size_mb"],
                modified_utc=item["modified"],
                age_days=item["age_days"],
                extension=item["extension"],
                category=item["category"],
                sha256=item["sha256"],
                exact_duplicate_group=exact_group,
                duplicate_name_group=name_group,
                is_large=item["size_mb"] >= large_mb,
                is_old=item["age_days"] >= old_days,
                proposed_action=action,
                proposed_destination=str(destination),
                notes=" ".join(notes),
            )
        )

    plan = {
        "plan_version": 1,
        "created_local": datetime.now().astimezone().isoformat(),
        "source_backup_folder": str(root),
        "review_folder": str(review_dir),
        "organized_output_folder": str(organized_root),
        "safety_rules": {
            "dry_run_only": True,
            "deletes_source_files": False,
            "moves_source_files": False,
            "renames_source_files": False,
            "overwrites_existing_files": False,
            "execution_action": "copy only",
        },
        "settings": {
            "large_file_threshold_mb": large_mb,
            "old_file_threshold_days": old_days,
        },
        "records": [asdict(record) for record in records],
        "errors": errors,
    }

    json_path = review_dir / "cleanup_plan.json"
    json_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")

    csv_path = review_dir / "cleanup_plan.csv"
    fieldnames = list(asdict(records[0]).keys()) if records else [
        "source", "relative_source", "size_bytes", "size_mb", "modified_utc",
        "age_days", "extension", "category", "sha256",
        "exact_duplicate_group", "duplicate_name_group", "is_large", "is_old",
        "proposed_action", "proposed_destination", "notes"
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow(asdict(record))

    duplicate_groups = defaultdict(list)
    for record in records:
        if record.exact_duplicate_group:
            duplicate_groups[record.exact_duplicate_group].append(record)

    recoverable_bytes = 0
    for group_records in duplicate_groups.values():
        # All exact duplicates in a group have equal size. Keep one and count the rest.
        recoverable_bytes += sum(r.size_bytes for r in group_records[1:])

    category_counts = defaultdict(int)
    category_bytes = defaultdict(int)
    for record in records:
        category_counts[record.category] += 1
        category_bytes[record.category] += record.size_bytes

    summary_lines = [
        "# Task 4 — Organize the Mess: Dry-Run Report",
        "",
        "## Safety status",
        "",
        "- This report was created from a **backup copy** selected by the user.",
        "- No files were deleted, moved, renamed, overwritten, or copied during this dry run.",
        "- Execution, if approved, will only copy files into a new `Organized_Output` folder.",
        "",
        "## Summary",
        "",
        f"- Files successfully analyzed: **{len(records)}**",
        f"- Files that could not be analyzed: **{len(errors)}**",
        f"- Exact duplicate groups: **{len(duplicate_groups)}**",
        f"- Potential space represented by extra exact copies: **{recoverable_bytes / (1024**3):.2f} GB**",
        f"- Large files (≥ {large_mb} MB): **{sum(r.is_large for r in records)}**",
        f"- Old files (≥ {old_days} days): **{sum(r.is_old for r in records)}**",
        f"- Same-name groups: **{len({r.duplicate_name_group for r in records if r.duplicate_name_group})}**",
        "",
        "## Files by category",
        "",
        "| Category | Files | Total size (MB) |",
        "|---|---:|---:|",
    ]
    for category in sorted(category_counts):
        summary_lines.append(
            f"| {category} | {category_counts[category]} | "
            f"{category_bytes[category] / (1024**2):.2f} |"
        )

    summary_lines.extend([
        "",
        "## Proposed operations",
        "",
        "The complete file-by-file list is in `cleanup_plan.csv`. "
        "Every proposed action is a copy operation. Originals remain untouched.",
        "",
        "## Review checklist before approval",
        "",
        "1. Open `cleanup_plan.csv` in Excel.",
        "2. Review the `source`, `proposed_action`, `proposed_destination`, and `notes` columns.",
        "3. Spot-check exact duplicate groups to confirm they are truly duplicates.",
        "4. Review large and old files before deciding what to keep later.",
        "5. Run execution only after the plan is acceptable.",
        "",
        "## Important",
        "",
        "The script intentionally does not delete duplicates. It places extra exact copies in "
        "`Duplicates_Review` so the user can decide manually after verification.",
    ])

    if errors:
        summary_lines.extend([
            "",
            "## Analysis errors",
            "",
        ])
        for error in errors:
            summary_lines.append(f"- `{error['file']}` — {error['error']}")

    (review_dir / "dry_run_summary.md").write_text(
        "\n".join(summary_lines), encoding="utf-8"
    )

    print("")
    print("DRY RUN COMPLETE — NO FILES WERE CHANGED.")
    print(f"Review folder: {review_dir}")
    print(f"Full plan:     {csv_path}")
    print(f"Summary:       {review_dir / 'dry_run_summary.md'}")
    print("")
    print("After reviewing and approving the complete plan, run:")
    print(f'python "{Path(__file__).resolve()}" "{root}" --execute --plan "{json_path}"')
    return review_dir


def execute_approved_plan(folder: Path, plan_path: Path) -> None:
    folder = folder.expanduser().resolve()
    plan_path = plan_path.expanduser().resolve()

    if not plan_path.exists():
        raise ValueError(f"Plan file not found: {plan_path}")

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    planned_source = Path(plan["source_backup_folder"]).resolve()

    if folder != planned_source:
        raise ValueError(
            "The folder does not match the source folder recorded in the approved plan."
        )

    safety = plan.get("safety_rules", {})
    if any([
        safety.get("deletes_source_files"),
        safety.get("moves_source_files"),
        safety.get("renames_source_files"),
        safety.get("overwrites_existing_files"),
    ]):
        raise ValueError("Plan safety settings are not acceptable. Execution stopped.")

    output_root = Path(plan["organized_output_folder"]).resolve()
    if output_root.exists() and any(output_root.iterdir()):
        raise ValueError(
            f"Organized output already contains files: {output_root}\n"
            "Execution stopped to prevent overwriting or mixing runs."
        )

    print("APPROVAL CHECK")
    print("This will COPY files only.")
    print("It will NOT delete, move, rename, or overwrite source files.")
    print(f"Source backup folder: {planned_source}")
    print(f"New organized folder: {output_root}")
    print("")
    confirmation = input('Type exactly "I APPROVE" to execute the reviewed plan: ').strip()
    if confirmation != "I APPROVE":
        print("Approval not received. Nothing was changed.")
        return

    output_root.mkdir(parents=True, exist_ok=False)
    log_rows = []
    copied = 0
    skipped = 0
    failed = 0

    for index, record in enumerate(plan.get("records", []), start=1):
        source = Path(record["source"])
        destination = Path(record["proposed_destination"])

        status = ""
        message = ""
        try:
            if not source.exists() or not source.is_file():
                status = "SKIPPED"
                message = "Source file no longer exists."
                skipped += 1
            elif destination.exists():
                status = "SKIPPED"
                message = "Destination already exists; no overwrite permitted."
                skipped += 1
            else:
                # Verify contents still match the approved plan.
                current_size = source.stat().st_size
                if current_size != record["size_bytes"]:
                    status = "SKIPPED"
                    message = "Source size changed after dry run."
                    skipped += 1
                else:
                    current_hash = sha256_file(source)
                    if current_hash != record["sha256"]:
                        status = "SKIPPED"
                        message = "Source contents changed after dry run."
                        skipped += 1
                    else:
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(source, destination)
                        status = "COPIED"
                        message = "Copied successfully."
                        copied += 1
        except (OSError, PermissionError, shutil.Error) as exc:
            status = "FAILED"
            message = str(exc)
            failed += 1

        log_rows.append({
            "source": str(source),
            "destination": str(destination),
            "status": status,
            "message": message,
        })

        if index == 1 or index % 100 == 0 or index == len(plan.get("records", [])):
            print(f"Processed {index} of {len(plan.get('records', []))} planned files...")

    log_path = plan_path.parent / "execution_log.csv"
    with log_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["source", "destination", "status", "message"]
        )
        writer.writeheader()
        writer.writerows(log_rows)

    verification_path = plan_path.parent / "verification_checklist.md"
    verification_path.write_text(
        "\n".join([
            "# Task 4 — Verification Checklist",
            "",
            f"- Files copied successfully: **{copied}**",
            f"- Files skipped safely: **{skipped}**",
            f"- Files that failed: **{failed}**",
            "",
            "## Spot-check",
            "",
            "1. Open the `Organized_Output` folder.",
            "2. Open at least one copied file from each category.",
            "3. Compare several copied files with their source versions.",
            "4. Review `Duplicates_Review` manually.",
            "5. Keep the original backup copy until you are fully satisfied.",
            "6. Do not delete original files based only on this script.",
            "",
            f"Detailed execution log: `{log_path.name}`",
        ]),
        encoding="utf-8"
    )

    print("")
    print("EXECUTION COMPLETE")
    print(f"Copied: {copied}")
    print(f"Skipped safely: {skipped}")
    print(f"Failed: {failed}")
    print(f"Organized output: {output_root}")
    print(f"Execution log: {log_path}")
    print(f"Verification checklist: {verification_path}")


def main() -> int:
    args = parse_args()
    try:
        if args.execute:
            if args.plan is None:
                raise ValueError("--execute requires --plan pointing to cleanup_plan.json")
            execute_approved_plan(args.folder, args.plan)
        else:
            if args.plan is not None:
                raise ValueError("--plan is only used together with --execute")
            create_dry_run(args.folder, args.large_mb, args.old_days)
        return 0
    except (ValueError, OSError, PermissionError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
