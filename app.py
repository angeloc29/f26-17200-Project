from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pandas as pd
import numpy as np
import math
import json

# Custom JSON encoder to handle numpy types
class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        return super(NumpyEncoder, self).default(obj)

app = Flask(__name__, static_folder='static')
app.json_encoder = NumpyEncoder
CORS(app)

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


def group_unaware_ranking(df, scores, k):
    working = df.copy()
    working["score"] = scores
    result = rank_candidates(working).head(k).copy()
    result.insert(0, "rank", range(1, len(result) + 1))
    return result


def demographic_parity_ranking(df, scores, group_column, k):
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
    if group_column not in df.columns:
        raise ValueError(f"Missing demographic column: {group_column}")
    if "job_qualified" not in df.columns:
        raise ValueError("Equal opportunity requires a job_qualified column (0/1).")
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
        remaining = k - len(qualified)
        extras = rank_candidates(unqualified).head(remaining)
        result = pd.concat([qualified, extras])

    result = rank_candidates(result).copy()
    result.insert(0, "rank", range(1, len(result) + 1))
    return result


def calculate_group_metrics(df, selected, group_column, fairness):
    groups = df[group_column].value_counts(sort=False).index
    metrics = []

    for group in groups:
        group_all = df[df[group_column] == group]
        group_selected = selected[selected[group_column] == group]
        selection_rate = len(group_selected) / len(group_all)

        metric = {
            'group': str(group),
            'total': int(len(group_all)),
            'selected': int(len(group_selected)),
            'selection_rate': float(round(selection_rate * 100, 1))
        }

        if fairness == "equal_opportunity":
            qualified_count = int((group_all["job_qualified"] == 1).sum())
            true_positives = int((group_selected["job_qualified"] == 1).sum())
            if qualified_count > 0:
                tpr = true_positives / qualified_count
                metric['tpr'] = float(round(tpr * 100, 1))
                metric['qualified_count'] = int(qualified_count)
                metric['true_positives'] = int(true_positives)
            else:
                metric['tpr'] = None

        metrics.append(metric)

    return metrics


@app.route('/')
def index():
    return send_from_directory('static', 'index.html')


@app.route('/api/rank', methods=['POST'])
def rank():
    try:
        data = request.json
        filename = data.get('filename', 'synthetic_applicants_150.csv')
        k = int(data.get('num_selected', 20))
        group_column = data.get('demographic_group', 'race')
        fairness = data.get('fairness', 'group_unaware')
        weights = data.get('weights', {})

        # Load applicants
        df = load_applicants(filename)

        # Set default weights if not provided
        if not weights:
            weights = {skill: 1.0 for skill in DEFAULT_SKILLS if skill in df.columns}

        # Calculate scores
        scores = calculate_scores(df, weights)

        # Group unaware ranking (original)
        original = group_unaware_ranking(df, scores, k)

        # Apply fairness-adjusted ranking
        if fairness == 'demographic_parity':
            adjusted = demographic_parity_ranking(df, scores, group_column, k)
        elif fairness == 'equal_opportunity':
            adjusted = equal_opportunity_ranking(df, scores, group_column, k)
        else:  # group_unaware
            adjusted = original.copy()

        # Calculate metrics
        original_metrics = calculate_group_metrics(df, original, group_column, fairness)
        adjusted_metrics = calculate_group_metrics(df, adjusted, group_column, fairness)

        # Convert to JSON-friendly format with proper type conversion
        response = {
            'total_applicants': int(len(df)),
            'num_selected': int(k),
            'fairness': fairness,
            'demographic_group': group_column,
            'original_ranking': original.astype(object).where(pd.notnull(original), None).to_dict('records'),
            'adjusted_ranking': adjusted.astype(object).where(pd.notnull(adjusted), None).to_dict('records'),
            'original_metrics': original_metrics,
            'adjusted_metrics': adjusted_metrics,
            'weights': weights
        }

        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/applicants', methods=['GET'])
def get_applicants():
    try:
        filename = request.args.get('filename', 'synthetic_applicants_150.csv')
        df = load_applicants(filename)
        return jsonify({
            'total': len(df),
            'columns': list(df.columns),
            'demographic_columns': [col for col in ['race', 'gender'] if col in df.columns]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 400


if __name__ == '__main__':
    app.run(debug=True, port=5000)
