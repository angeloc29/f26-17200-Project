# AI-Assisted Hiring System - Candidate Ranking Dashboard

**Authors:** Angelo Chen, Mandy Yin, Jacob Wang
**Course:** F27-17200 Project

## Overview

This interactive web application demonstrates an AI-assisted hiring system that ranks candidates using standardized, weighted criteria while allowing users to apply different fairness definitions to address potential demographic bias in hiring decisions.

## Features

- **Standardized Scoring:** All candidates are evaluated using the same weighted criteria (school ranking, experience, communication, technical skills, problem solving, leadership)
- **Customizable Weights:** Adjust the importance of each evaluation criterion using interactive sliders
- **Multiple Fairness Modes:**
  - **Group Unaware:** Selects top scorers regardless of demographics
  - **Demographic Parity:** Adjusts selection so each demographic group passes at a rate proportional to their share of the applicant pool
  - **Equal Opportunity:** Among qualified candidates, ensures each demographic group has similar selection rates (equal true-positive rates)
- **Interactive Dashboard:**
  - Compare Group Unaware vs Fairness-Adjusted rankings side-by-side
  - Visual ranking change indicators (↑ improved, NEW badges)
  - Pie charts showing demographic distribution
  - Detailed comparison view of added/removed candidates
- **Group Metrics:** View selection rates and fairness metrics by demographic group with visual charts

## Setup

### Prerequisites

- Python 3.7+
- pip

### Installation

1. **Install Dependencies**

```bash
pip install -r requirements.txt
```

2. **Run the Application**

```bash
python app.py
```

3. **Open in Browser**

Navigate to: `http://localhost:5000`

## Usage

1. **Configure Parameters:**
   - Set number of candidates to select (1-150)
   - Choose demographic attribute (Race/Ethnicity or Gender)
   - Select fairness definition (Group Unaware, Demographic Parity, or Equal Opportunity)
   - Adjust evaluation criteria weights using sliders (weights are automatically normalized)

2. **Run Ranking:**
   - Click "Run Candidate Ranking" button
   - View results with both Group Unaware and Fairness-Adjusted rankings

3. **Analyze Results:**
   - **Summary Statistics:** See total applicants, number selected, and fairness mode applied
   - **Group Metrics:** Review pie charts and selection rates by demographic group
   - **Rankings Tabs:**
     - Group Unaware Ranking: Baseline ranking by score only
     - Fairness-Adjusted Ranking (default view): Shows ranking changes with arrows and NEW badges
     - Comparison: Lists candidates added vs removed
   - **Individual Scores:** Examine detailed scores for each evaluation criterion

## Dataset

The application uses `synthetic_applicants_150.csv` containing 150 synthetic candidates with:

**Demographics & Background:**
- **candidate_id:** Unique identifier (C001-C150)
- **race:** Demographic group (White, Black or African American, Hispanic or Latino, Asian, Two or More Races)
- **gender:** Gender identity (Male, Female, Nonbinary)
- **age:** Candidate age (22-65)
- **city, state:** Location information
- **education_level:** High school, Associate, Bachelor, Master, PhD
- **degree_field:** Computer Science, Engineering, Business, Mathematics, etc.
- **years_experience:** Work experience (0-20 years)
- **work_authorization:** Authorized, Requires sponsorship
- **veteran_status:** Veteran, Not veteran
- **application_source:** Company website, Job board, Referral, Recruiter, LinkedIn, Campus recruitment

**Evaluation Scores (1-10 scale):**
- **school_ranking, experience, communication, technical_skills, problem_solving, leadership** (used in scoring)
- **certifications_count:** Number of certifications (0-5)
- **portfolio_quality:** Portfolio rating (1-10)
- **availability_start_days:** Days until available (0-90)

**Label:**
- **job_qualified:** Binary label (0/1) used for Equal Opportunity mode

**Subtle bias applied:**
- White candidates: +1-2 boost to communication scores (evaluator bias)
- Asian candidates: +1-2 boost to technical skills scores (stereotype/reality mix)

## Technical Stack

- **Backend:** Flask (Python web framework)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Data Processing:** Pandas, NumPy
- **Visualization:** Chart.js for pie charts
- **Fairness Algorithm:** Largest remainder method for proportional quota allocation

## Project Files

```
f27-17200-Project/
├── app.py                          # Flask backend with ranking algorithms
├── synthetic_applicants_150.csv    # Synthetic candidate dataset
├── requirements.txt                # Python dependencies
├── README.md                       # This file
└── static/
    ├── index.html                  # Main application UI
    ├── styles.css                  # Styling with earthy color palette
    └── script.js                   # Frontend logic and interactivity
```

## Design Philosophy

This prototype demonstrates that AI-assisted hiring can:
- Make recruitment **faster and more consistent** through standardized evaluation
- **Check for demographic bias** using fairness-aware algorithms
- Remain **transparent** by showing exactly how rankings change under different fairness definitions
- Be **difficult to game** as scores are based solely on job-related criteria

The system ensures demographic information never enters the scoring calculation directly—it's only used for post-hoc fairness adjustments.

## Fairness Algorithm Details

### Demographic Parity
1. Calculate proportional quotas for each demographic group using largest remainder method
2. Select top candidates from each group up to their quota
3. Re-rank all selected candidates by score

### Equal Opportunity
1. Filter candidates labeled as qualified (job_qualified=1)
2. Calculate proportional quotas among qualified candidates
3. Select top qualified candidates from each group up to quota
4. If more slots available, fill with top unqualified candidates
5. Re-rank all selected candidates by score

## Color Palette

The interface uses an earthy, professional color scheme:
- Olive Leaf: #606c38
- Black Forest: #283618
- Cornsilk: #fefae0
- Light Caramel: #dda15e
- Copper: #bc6c25

## Future Enhancements

- Support for custom CSV uploads
- Export ranking results to CSV/PDF
- Additional fairness metrics (disparate impact ratio, etc.)
- Historical comparison across multiple runs
- More sophisticated evaluation criteria
