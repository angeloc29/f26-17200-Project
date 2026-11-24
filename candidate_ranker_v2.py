import math
import pandas as pd


# Only these explicitly selected, job-related numeric columns enter the score.
DEFAULT_SKILLS = [
    "school_ranking",
    "experience",
    "communication",
    "technical_skills",
    "problem_solving",
    "leadership",
]


def load_applicants(filename):
    df = pd.read_csv(filename)

    required = {"candidate_id"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {sorted(missing)}")
    if df.empty:
        raise ValueError("CSV contains no applicants.")
    if df["candidate_id"].isna().any() or df["candidate_id"].duplicated().any():
        raise ValueError("Candidate IDs must be present and unique.")

    return df


def calculate_scores(df, weights):
    total_weight = sum(weights.values())
    if total_weight <= 0:
        raise ValueError("At least one skill weight must be positive.")

    scores = pd.Series(0.0, index=df.index)
    for skill, weight in weights.items():
        if skill not in df.columns:
            raise ValueError(f"Missing skill column: {skill}")
        if weight < 0:
            raise ValueError("Weights cannot be negative.")

        values = pd.to_numeric(df[skill], errors="coerce")
        if values.isna().any():
            raise ValueError(f"{skill} contains missing or nonnumeric values.")
        if not values.between(1, 10).all():
            raise ValueError(f"{skill} must contain values from 1 to 10.")

        scores += values * (weight / total_weight)

    return scores


def largest_remainder_quotas(group_counts, total_seats):
    """Allocate integer seats proportionally, using largest remainders."""
    exact = group_counts * (total_seats / group_counts.sum())
    quotas = exact.apply(math.floor).astype(int)
    remaining = int(total_seats - quotas.sum())
    remainders = exact - quotas

    order = remainders.sort_values(ascending=False, kind="stable").index
    for group in order[:remaining]:
        quotas.loc[group] += 1

    return quotas


def rank_candidates(candidates):
    return candidates.sort_values(
        ["score", "candidate_id"],
        ascending=[False, True]
    )


def demographic_parity_ranking(df, scores, group_column, k):
    """
    Select approximately equal proportions of each demographic group.
    This targets equal overall selection rates (demographic parity).
    """
    if group_column not in df.columns:
        raise ValueError(f"Missing demographic column: {group_column}")
    if df[group_column].isna().any():
        raise ValueError(f"{group_column} contains missing values.")

    working = df.copy()
    working["score"] = scores
    group_sizes = working[group_column].value_counts(sort=False)
    quotas = largest_remainder_quotas(group_sizes, k)

    selected = []
    for group, quota in quotas.items():
        pool = working[working[group_column] == group]
        selected.append(rank_candidates(pool).head(int(quota)))

    result = rank_candidates(pd.concat(selected)).copy()
    result.insert(0, "rank", range(1, len(result) + 1))
    return result


def equal_opportunity_ranking(df, scores, group_column, k):
    """
    Demonstration of equal opportunity using a binary ground-truth label.

    Equal opportunity targets similar true-positive rates across groups:
    among candidates labeled qualified, each group should have a similar
    proportion selected. If k <= total qualified, seats are allocated
    proportionally to each group's qualified population. If k exceeds
    the qualified population, all qualified candidates are selected
    and remaining seats are filled by score.
    """
    if group_column not in df.columns:
        raise ValueError(f"Missing demographic column: {group_column}")
    if "job_qualified" not in df.columns:
        raise ValueError(
            "Equal opportunity requires a job_qualified column (0/1)."
        )
    if df[group_column].isna().any():
        raise ValueError(f"{group_column} contains missing values.")

    labels = pd.to_numeric(df["job_qualified"], errors="coerce")
    if labels.isna().any() or not labels.isin([0, 1]).all():
        raise ValueError("job_qualified must contain only 0 and 1.")

    working = df.copy()
    working["score"] = scores
    working["job_qualified"] = labels.astype(int)

    qualified = working[working["job_qualified"] == 1]
    unqualified = working[working["job_qualified"] == 0]

    if qualified.empty:
        raise ValueError("No applicants are labeled job_qualified=1.")

    if k <= len(qualified):
        qualified_counts = qualified[group_column].value_counts(sort=False)
        quotas = largest_remainder_quotas(qualified_counts, k)

        selected = []
        for group, quota in quotas.items():
            pool = qualified[qualified[group_column] == group]
            selected.append(rank_candidates(pool).head(int(quota)))

        result = pd.concat(selected)
    else:
        # Selecting every qualified applicant gives every group with
        # qualified applicants a true-positive rate of 100%.
        remaining = k - len(qualified)
        extras = rank_candidates(unqualified).head(remaining)
        result = pd.concat([qualified, extras])

    result = rank_candidates(result).copy()
    result.insert(0, "rank", range(1, len(result) + 1))
    return result


def print_group_metrics(df, selected, group_column, fairness):
    print("\n--- Group-level metrics ---")
    groups = df[group_column].value_counts(sort=False).index

    for group in groups:
        group_all = df[df[group_column] == group]
        group_selected = selected[selected[group_column] == group]
        selection_rate = len(group_selected) / len(group_all)

        print(f"\n{group}:")
        print(
            f"  Overall selection rate: {len(group_selected)}/{len(group_all)} "
            f"({selection_rate:.1%})"
        )

        if fairness == "equal_opportunity":
            qualified_count = (group_all["job_qualified"] == 1).sum()
            true_positives = (
                group_selected["job_qualified"] == 1
            ).sum()
            if qualified_count:
                tpr = true_positives / qualified_count
                print(
                    f"  True-positive rate: {true_positives}/{qualified_count} "
                    f"({tpr:.1%})"
                )
            else:
                print("  True-positive rate: undefined (no qualified applicants)")


def main():
    print("=== Synthetic AI Candidate Ranking Prototype ===")
    filename = input("CSV filename: ").strip()
    if not filename:
        filename = "synthetic_applicants_500.csv"

    df = load_applicants(filename)
    print(f"\nLoaded {len(df)} applicants.")

    k = int(input("Number of candidates to select: "))
    if not 1 <= k <= len(df):
        raise ValueError("Shortlist size must be between 1 and applicant count.")

    demographic_columns = [
        col for col in ["race", "gender"] if col in df.columns
    ]
    print("\nDemographic columns:", ", ".join(demographic_columns))
    group_column = input("Apply fairness across which column? ").strip()
    if not group_column:
        group_column = "race"

    print("\nFairness definitions:")
    print("1. Demographic parity")
    print("2. Equal opportunity")
    choice = input("Choose 1 or 2: ").strip() or "1"

    if choice not in {"1", "2"}:
        raise ValueError("Choose 1 or 2.")
    fairness = "demographic_parity" if choice == "1" else "equal_opportunity"

    skills = [s for s in DEFAULT_SKILLS if s in df.columns]
    if not skills:
        raise ValueError("No supported skill columns were found.")

    print("\nSet relative weights (0 means ignore a quality).")
    print("Weights are normalized automatically.")
    weights = {}
    for skill in skills:
        raw = input(f"Weight for {skill}: ").strip()
        weights[skill] = float(raw) if raw else 1.0

    scores = calculate_scores(df, weights)
    original = df.copy()
    original["score"] = scores
    original = rank_candidates(original).head(k).copy()
    original.insert(0, "rank", range(1, len(original) + 1))

    if fairness == "demographic_parity":
        adjusted = demographic_parity_ranking(
            df, scores, group_column, k
        )
    else:
        adjusted = equal_opportunity_ranking(
            df, scores, group_column, k
        )

    print("\n=== ORIGINAL TOP CANDIDATES ===")
    print(original.to_string(index=False))

    print(f"\n=== {fairness.upper()} TOP CANDIDATES ===")
    print(adjusted.to_string(index=False))

    print_group_metrics(df, original, group_column, fairness)
    print("\n--- Adjusted shortlist metrics ---")
    print_group_metrics(df, adjusted, group_column, fairness)

    original.to_csv("original_ranking.csv", index=False)
    adjusted.to_csv(f"{fairness}_ranking.csv", index=False)
    print("\nSaved original_ranking.csv")
    print(f"Saved {fairness}_ranking.csv")


if __name__ == "__main__":
    main()
