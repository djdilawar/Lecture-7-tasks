"""
Task 2 — What's My Grade, Really
Customized with the student's actual scores and grading policy.
"""

from copy import deepcopy

COURSE_DATA = {
    "Assignments": {
        "weight": 0.25,
        "drop_lowest": 1,
        "scores": [
            {"name": "Assignment 1", "earned": 79, "possible": 100},
            {"name": "Assignment 2", "earned": 85, "possible": 100},
        ],
    },
    "Quizzes": {
        "weight": 0.15,
        "drop_lowest": 1,
        "scores": [
            {"name": "Quiz 1", "earned": 97, "possible": 100},
            {"name": "Quiz 2", "earned": 90, "possible": 100},
            {"name": "Quiz 3", "earned": 76, "possible": 100},
        ],
    },
    "Midterms": {
        "weight": 0.20,
        "drop_lowest": 0,
        "scores": [
            {"name": "Midterm", "earned": 88, "possible": 100},
        ],
    },
    "Final Exam": {
        "weight": 0.40,
        "drop_lowest": 0,
        "scores": [
            {"name": "Final Exam", "earned": 93, "possible": 100},
        ],
    },
}

TARGET_GRADE = 100.0
BONUS_POINTS = 0.0
REPLACEMENT_RULES = []


def score_percentage(score):
    return score["earned"] / score["possible"] * 100


def calculate_category(category):
    scores = deepcopy(category["scores"])
    drop_count = category.get("drop_lowest", 0)

    scores.sort(key=score_percentage)
    dropped = scores[:drop_count]
    kept = scores[drop_count:]

    earned = sum(score["earned"] for score in kept)
    possible = sum(score["possible"] for score in kept)
    percentage = earned / possible * 100
    weighted_points = percentage * category["weight"]

    return percentage, weighted_points, kept, dropped


def calculate_overall_grade(final_exam_score=None):
    data = deepcopy(COURSE_DATA)

    if final_exam_score is not None:
        data["Final Exam"]["scores"][0]["earned"] = final_exam_score

    total = BONUS_POINTS
    details = {}

    for name, category in data.items():
        percentage, weighted, kept, dropped = calculate_category(category)
        total += weighted
        details[name] = {
            "percentage": percentage,
            "weighted_points": weighted,
            "kept": kept,
            "dropped": dropped,
        }

    return total, details


def required_final_exam_score(target):
    non_final_points = 0

    for name, category in COURSE_DATA.items():
        if name == "Final Exam":
            continue
        _, weighted, _, _ = calculate_category(category)
        non_final_points += weighted

    final_weight = COURSE_DATA["Final Exam"]["weight"]
    return (target - non_final_points - BONUS_POINTS) / final_weight


def main():
    overall_grade, details = calculate_overall_grade()
    needed_final = required_final_exam_score(TARGET_GRADE)
    maximum_grade, _ = calculate_overall_grade(final_exam_score=100)

    print("WHAT'S MY GRADE, REALLY?")
    print("=" * 26)

    for name, result in details.items():
        print(f"\n{name}: {result['percentage']:.2f}%")
        print(f"Weighted contribution: {result['weighted_points']:.3f} points")

        if result["dropped"]:
            dropped_text = ", ".join(
                f"{score['name']} ({score_percentage(score):.2f}%)"
                for score in result["dropped"]
            )
            print(f"Dropped score: {dropped_text}")
        else:
            print("Dropped score: None")

    print(f"\nActual overall course grade: {overall_grade:.3f}%")
    print(f"Rounded course grade: {overall_grade:.2f}%")
    print(f"Target grade: {TARGET_GRADE:.2f}%")
    print(f"Final-exam score required for target: {needed_final:.2f}%")

    if needed_final > 100:
        print("The target is not mathematically possible without bonus points.")
        print(f"Highest possible course grade with 100% on the final: {maximum_grade:.3f}%")
    elif needed_final < 0:
        print("The target was already reached before the final exam.")
    else:
        print("The target is mathematically possible.")

    print("\nMANUAL VERIFICATION — QUIZZES")
    print("=" * 31)
    print("Quiz scores: 97%, 90%, and 76%")
    print("The lowest quiz, 76%, is dropped.")
    print("(97 + 90) / 200 x 100 = 93.50%")
    print("93.50% x 15% category weight = 14.025 grade points")


if __name__ == "__main__":
    main()
