
import pandas as pd
import math


def load_applicants(filename):
    """Load and validate applicant data."""
    df = pd.read_csv(filename)

    if "candidate_id" not in df.columns:
        raise ValueError("CSV must contain a candidate_id column.")

    if df["candidate_id"].duplicated().any():
        raise ValueError("Candidate IDs must be unique.")

    return df


def calculate_scores(df, weights):
    """
    Calculate a weighted score for each candidate.

    weights: dictionary mapping skill columns to weights.
    Example: {"experience": 0.4, "communication": 0.3}
    """
    total_weight = sum(weights.values())

    if total_weight <= 0:
        raise ValueError("Total weight must be positive.")

    scores = pd.Series(0.0, index=df.index)

    for skill, weight in weights.items():
        if skill not in df.columns:
            raise ValueError(f"Missing skill column: {skill}")

        values = pd.to_numeric(df[skill], errors="coerce")

        if values.isna().any():
            raise ValueError(f"Invalid or missing values in {skill}.")

        if not values.between(1, 10).all():
            raise ValueError(f"{skill} must contain scores from 1 to 10.")

        scores += values * (weight / total_weight)

    return scores


def original_ranking(df, scores, k):
    """Return the top k candidates by weighted score."""
    result = df.copy()
    result["score"] = scores

    result = result.sort_values(
        ["score", "candidate_id"],
        ascending=[False, True]
    )

    result = result.head(k).copy()
    result.insert(0, "rank", range(1, len(result) + 1))

    return result


def calculate_group_quotas(df, group_column, k):
    """
    Calculate demographic parity quotas.

    Each group's target selection rate is approximately k / N.
    Largest-remainder rounding ensures the quotas sum to k.
    """
    group_sizes = df[group_column].value_counts(dropna=False)

    exact_quotas = group_sizes * (k / len(df))

    quotas = exact_quotas.apply(math.floor).astype(int)

    remaining = k - quotas.sum()

    # Give remaining places to groups with the largest
    # fractional remainders.
    remainders = exact_quotas - quotas

    for group in remainders.sort_values(
        ascending=False,
        kind="stable"
    ).index[:remaining]:
        quotas[group] += 1

    return quotas


def demographic_parity_ranking(df, scores, group_column, k):
    """
    Select candidates using demographic parity quotas,
    then rank selected candidates by their original scores.
    """
    if group_column not in df.columns:
        raise ValueError(f"Missing demographic column: {group_column}")

    if df[group_column].isna().any():
        raise ValueError(
            f"Missing values in demographic column: {group_column}"
        )

    working = df.copy()
    working["score"] = scores

    quotas = calculate_group_quotas(
        working, group_column, k
    )

    selected = []

    for group, quota in quotas.items():
        group_candidates = working[
            working[group_column] == group
        ]

        group_candidates = group_candidates.sort_values(
            ["score", "candidate_id"],
            ascending=[False, True]
        )

        selected.append(group_candidates.head(quota))

    result = pd.concat(selected)

    # Sort the selected candidates by their original scores.
    result = result.sort_values(
        ["score", "candidate_id"],
        ascending=[False, True]
    ).copy()

    result.insert(0, "rank", range(1, len(result) + 1))

    return result


def print_selection_comparison(df, original, adjusted, group_column):
    """Display group selection rates for both shortlists."""
    print("\n--- Selection Rate Comparison ---")

    groups = df[group_column].value_counts().index

    for group in groups:
        total = (df[group_column] == group).sum()

        original_count = (
            original[group_column] == group
        ).sum()

        adjusted_count = (
            adjusted[group_column] == group
        ).sum()

        original_rate = original_count / total * 100
        adjusted_rate = adjusted_count / total * 100

        print(f"\n{group}")
        print(f"  Applicants: {total}")
        print(
            f"  Original: {original_count} selected "
            f"({original_rate:.1f}%)"
        )
        print(
            f"  Demographic parity: {adjusted_count} selected "
            f"({adjusted_rate:.1f}%)"
        )


def main():
    print("=== AI Candidate Ranking Prototype ===\n")

    # 1. Load data
    filename = input("CSV filename: ")
    df = load_applicants(filename)

    if len(df) == 0:
        raise ValueError("CSV contains no applicants.")

    print(f"\nLoaded {len(df)} applicants.")

    # 2. Choose shortlist size
    k = int(input("Number of candidates to select: "))

    if not 1 <= k <= len(df):
        raise ValueError("Shortlist size must be between 1 and N.")

    # 3. Choose fairness demographic
    print("\nAvailable demographic columns:")
    print("race")
    print("gender")

    group_column = input(
        "\nApply demographic parity to which column? "
    ).strip()

    # 4. Choose skill weights
    possible_skills = [
        "school_ranking",
        "experience",
        "communication",
        "technical_skills"
    ]

    skills = [
        skill for skill in possible_skills
        if skill in df.columns
    ]

    if not skills:
        raise ValueError("No supported skill columns found.")

    print("\nChoose the importance of each quality.")
    print("Enter weights such as 3, 2, 4, and 5.")
    print("The weights will automatically be normalized.\n")

    weights = {}

    for skill in skills:
        weights[skill] = float(
            input(f"Weight for {skill}: ")
        )

        if weights[skill] < 0:
            raise ValueError("Weights cannot be negative.")

    if sum(weights.values()) <= 0:
        raise ValueError("At least one weight must be positive.")

    # 5. Calculate original scores
    scores = calculate_scores(df, weights)

    # 6. Generate both rankings
    original = original_ranking(df, scores, k)

    adjusted = demographic_parity_ranking(
        df, scores, group_column, k
    )

    # 7. Display results
    print("\n=== ORIGINAL RANKING ===")
    print(original.to_string(index=False))

    print("\n=== DEMOGRAPHIC PARITY RANKING ===")
    print(adjusted.to_string(index=False))

    # 8. Compare outcomes
    print_selection_comparison(
        df, original, adjusted, group_column
    )

    # 9. Export results
    original.to_csv("original_ranking.csv", index=False)
    adjusted.to_csv("demographic_parity_ranking.csv", index=False)

    print("\nResults saved:")
    print("- original_ranking.csv")
    print("- demographic_parity_ranking.csv")


if __name__ == "__main__":
    main()
