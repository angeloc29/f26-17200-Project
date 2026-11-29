// Fairness definitions for info display
const fairnessDefinitions = {
    group_unaware: 'Selects the top-scoring candidates regardless of demographic group.',
    demographic_parity: 'Adjusts the selection so each demographic group passes at a rate proportional to their share of the applicant pool.',
    equal_opportunity: 'Among candidates labeled as qualified, ensures each demographic group has a similar proportion selected (equal true-positive rates).'
};

// Weight sliders setup
const weightSliders = {
    'weight-school': 'school_ranking',
    'weight-experience': 'experience',
    'weight-communication': 'communication',
    'weight-technical': 'technical_skills',
    'weight-problem': 'problem_solving',
    'weight-leadership': 'leadership'
};

// Update slider fill based on value
function updateSliderFill(slider) {
    const value = slider.value;
    const min = slider.min || 0;
    const max = slider.max || 10;
    const percentage = ((value - min) / (max - min)) * 100;

    // Update background to show fill with solid color
    if (percentage < 50) {
        slider.style.background = `#606c38`;
    } else {
        slider.style.background = `#dda15e`;
    }
}

// Initialize weight sliders
Object.keys(weightSliders).forEach(id => {
    const slider = document.getElementById(id);
    const valueDisplay = slider.nextElementSibling;

    // Initial fill
    updateSliderFill(slider);

    slider.addEventListener('input', (e) => {
        valueDisplay.textContent = e.target.value;
        updateSliderFill(e.target);
    });
});

// Update fairness info when mode changes
document.getElementById('fairness-mode').addEventListener('change', (e) => {
    const info = document.getElementById('fairness-info');
    const mode = e.target.value;
    info.innerHTML = `<strong>${e.target.options[e.target.selectedIndex].text}:</strong> ${fairnessDefinitions[mode]}`;
});

// Tab switching
document.querySelectorAll('.tab-button').forEach(button => {
    button.addEventListener('click', (e) => {
        const targetTab = e.target.dataset.tab;

        // Update active button
        document.querySelectorAll('.tab-button').forEach(btn => btn.classList.remove('active'));
        e.target.classList.add('active');

        // Update active pane
        document.querySelectorAll('.tab-pane').forEach(pane => pane.classList.remove('active'));
        document.getElementById(`tab-${targetTab}`).classList.add('active');
    });
});

// Get weights from sliders
function getWeights() {
    const weights = {};
    Object.entries(weightSliders).forEach(([sliderId, skillName]) => {
        weights[skillName] = parseFloat(document.getElementById(sliderId).value);
    });
    return weights;
}

// Format score for display
function formatScore(score) {
    return typeof score === 'number' ? score.toFixed(2) : score;
}

// Store original and adjusted data for comparison
let originalRankingData = [];
let adjustedRankingData = [];

// Create ranking table with change indicators
function createRankingTable(data, tableId, comparisonData = null) {
    const table = document.getElementById(tableId);
    table.innerHTML = '';

    console.log('Creating table:', tableId);
    console.log('Has comparison data:', !!comparisonData);
    console.log('Data length:', data?.length);

    if (!data || data.length === 0) {
        table.innerHTML = '<tr><td>No data available</td></tr>';
        return;
    }

    // Create lookup map for comparison
    const comparisonMap = new Map();
    if (comparisonData) {
        comparisonData.forEach(row => {
            comparisonMap.set(row.candidate_id, row.rank);
        });
        console.log('Comparison map size:', comparisonMap.size);
    }

    // Track arrow statistics
    let upCount = 0, downCount = 0, newCount = 0, noChangeCount = 0;

    // Create header
    const thead = document.createElement('thead');
    const headerRow = document.createElement('tr');
    const headers = ['Rank', 'ID', 'Race', 'Gender', 'Age', 'Education', 'Field', 'Years Exp', 'Score', 'School', 'Exp', 'Comm', 'Tech', 'Problem', 'Leader', 'Certs', 'Portfolio'];

    headers.forEach(header => {
        const th = document.createElement('th');
        th.textContent = header;
        headerRow.appendChild(th);
    });
    thead.appendChild(headerRow);
    table.appendChild(thead);

    // Create body
    const tbody = document.createElement('tbody');
    data.forEach(row => {
        const tr = document.createElement('tr');

        // Rank with change indicator
        const rankTd = document.createElement('td');
        rankTd.className = 'rank-cell';

        const rankSpan = document.createElement('span');
        rankSpan.textContent = row.rank || '-';
        rankTd.appendChild(rankSpan);

        // Add change indicator if comparison data exists
        if (comparisonData && comparisonMap.has(row.candidate_id)) {
            const oldRank = comparisonMap.get(row.candidate_id);
            const newRank = row.rank;
            const change = oldRank - newRank; // Positive = improved (moved up)

            console.log(`${row.candidate_id}: old rank ${oldRank} → new rank ${newRank}, change ${change > 0 ? '↑' : change < 0 ? '↓' : '='}`+ change);

            if (change !== 0) {
                const changeSpan = document.createElement('span');
                if (change > 0) {
                    changeSpan.className = 'rank-change improved';
                    changeSpan.textContent = `↑${change}`;
                    upCount++;
                } else {
                    changeSpan.className = 'rank-change declined';
                    changeSpan.textContent = `↓${Math.abs(change)}`;
                    downCount++;
                }
                rankTd.appendChild(changeSpan);
                console.log('Added change indicator:', changeSpan.textContent);
            } else {
                noChangeCount++;
            }
        } else if (comparisonData && !comparisonMap.has(row.candidate_id)) {
            // New to this ranking
            const changeSpan = document.createElement('span');
            changeSpan.className = 'rank-change new';
            changeSpan.textContent = 'NEW';
            changeSpan.title = 'Added to selection';
            rankTd.appendChild(changeSpan);
            newCount++;
            console.log('Added NEW indicator for:', row.candidate_id);
        }

        tr.appendChild(rankTd);

        // ID
        const idTd = document.createElement('td');
        idTd.textContent = row.candidate_id || '-';
        tr.appendChild(idTd);

        // Race
        const raceTd = document.createElement('td');
        raceTd.textContent = row.race || '-';
        tr.appendChild(raceTd);

        // Gender
        const genderTd = document.createElement('td');
        genderTd.textContent = row.gender || '-';
        tr.appendChild(genderTd);

        // Age
        const ageTd = document.createElement('td');
        ageTd.textContent = row.age || '-';
        tr.appendChild(ageTd);

        // Education Level
        const eduTd = document.createElement('td');
        eduTd.textContent = row.education_level || '-';
        tr.appendChild(eduTd);

        // Degree Field
        const fieldTd = document.createElement('td');
        fieldTd.textContent = row.degree_field || '-';
        tr.appendChild(fieldTd);

        // Years Experience
        const yearsExpTd = document.createElement('td');
        yearsExpTd.textContent = row.years_experience || '-';
        tr.appendChild(yearsExpTd);

        // Score
        const scoreTd = document.createElement('td');
        scoreTd.className = 'score-cell';
        scoreTd.textContent = formatScore(row.score);
        tr.appendChild(scoreTd);

        // Individual scores
        ['school_ranking', 'experience', 'communication', 'technical_skills', 'problem_solving', 'leadership', 'certifications_count', 'portfolio_quality'].forEach(skill => {
            const td = document.createElement('td');
            td.textContent = row[skill] || '-';
            tr.appendChild(td);
        });

        tbody.appendChild(tr);
    });
    table.appendChild(tbody);

    // Log summary statistics
    if (comparisonData) {
        console.log(`=== RANKING CHANGE SUMMARY (${tableId}) ===`);
        console.log(`↑ Improved: ${upCount}`);
        console.log(`↓ Declined: ${downCount}`);
        console.log(`= No Change: ${noChangeCount}`);
        console.log(`NEW: ${newCount}`);
        console.log(`Total: ${data.length}`);
        console.log(`=====================================`);
    }
}

// Store chart instances
let originalChart = null;
let adjustedChart = null;

// Color palette for charts
const chartColors = [
    '#606c38', // Olive Leaf
    '#bc6c25', // Copper
    '#dda15e', // Light Caramel
    '#283618', // Black Forest
    '#81904e', // Mid Olive
    '#a67c52', // Mid Caramel
];

// Create metrics display with pie chart
function createMetrics(metrics, containerId, chartId) {
    const textContainer = document.getElementById(containerId);
    const chartCanvas = document.getElementById(chartId);

    if (!metrics || metrics.length === 0) {
        textContainer.innerHTML = '<p>No metrics available</p>';
        return;
    }

    // Prepare data for pie chart
    const labels = metrics.map(m => m.group);
    const data = metrics.map(m => m.selected);
    const percentages = metrics.map(m => m.selection_rate);

    // Destroy existing chart if it exists
    if (chartId === 'original-chart' && originalChart) {
        originalChart.destroy();
    }
    if (chartId === 'adjusted-chart' && adjustedChart) {
        adjustedChart.destroy();
    }

    // Create new chart
    const chart = new Chart(chartCanvas, {
        type: 'pie',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: chartColors.slice(0, labels.length),
                borderColor: '#ffffff',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        boxWidth: 15,
                        padding: 10,
                        font: {
                            size: 11
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const percentage = percentages[context.dataIndex];
                            return `${label}: ${value} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });

    // Store chart instance
    if (chartId === 'original-chart') {
        originalChart = chart;
    } else if (chartId === 'adjusted-chart') {
        adjustedChart = chart;
    }

    // Create text summary below chart
    textContainer.innerHTML = '';
    metrics.forEach(metric => {
        const item = document.createElement('div');
        item.style.marginBottom = '5px';
        item.innerHTML = `<strong>${metric.group}:</strong> ${metric.selected}/${metric.total} (<span style="color: var(--olive-leaf); font-weight: 600;">${metric.selection_rate}%</span>)`;
        textContainer.appendChild(item);
    });
}

// Display comparison changes
function displayChanges(original, adjusted) {
    const originalIds = new Set(original.map(c => c.candidate_id));
    const adjustedIds = new Set(adjusted.map(c => c.candidate_id));

    const added = adjusted.filter(c => !originalIds.has(c.candidate_id));
    const removed = original.filter(c => !adjustedIds.has(c.candidate_id));

    // Display added
    const addedContainer = document.getElementById('added-candidates');
    addedContainer.innerHTML = '';
    if (added.length === 0) {
        addedContainer.innerHTML = '<p style="color: #666;">No candidates added</p>';
    } else {
        added.forEach(candidate => {
            const card = document.createElement('div');
            card.className = 'candidate-card added';
            card.innerHTML = `
                <div class="candidate-name">${candidate.candidate_id}</div>
                <div class="candidate-score">Score: ${formatScore(candidate.score)} | ${candidate.race} | ${candidate.gender}</div>
            `;
            addedContainer.appendChild(card);
        });
    }

    // Display removed
    const removedContainer = document.getElementById('removed-candidates');
    removedContainer.innerHTML = '';
    if (removed.length === 0) {
        removedContainer.innerHTML = '<p style="color: #666;">No candidates removed</p>';
    } else {
        removed.forEach(candidate => {
            const card = document.createElement('div');
            card.className = 'candidate-card removed';
            card.innerHTML = `
                <div class="candidate-name">${candidate.candidate_id}</div>
                <div class="candidate-score">Score: ${formatScore(candidate.score)} | ${candidate.race} | ${candidate.gender}</div>
            `;
            removedContainer.appendChild(card);
        });
    }
}

// Run ranking analysis
async function runRanking() {
    const numSelected = parseInt(document.getElementById('num-selected').value);
    const demographicGroup = document.getElementById('demographic-group').value;
    const fairnessMode = document.getElementById('fairness-mode').value;
    const weights = getWeights();

    // Show loading
    document.getElementById('loading').style.display = 'block';
    document.getElementById('results').style.display = 'none';

    try {
        const response = await fetch('/api/rank', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                filename: 'synthetic_applicants_150.csv',
                num_selected: numSelected,
                demographic_group: demographicGroup,
                fairness: fairnessMode,
                weights: weights
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Request failed');
        }

        const data = await response.json();

        // Hide loading, show results
        document.getElementById('loading').style.display = 'none';
        document.getElementById('results').style.display = 'block';

        // Update summary stats
        const summaryStats = document.getElementById('summary-stats');
        summaryStats.innerHTML = `
            <div class="stat-box">
                <div class="stat-label">Total Applicants</div>
                <div class="stat-value">${data.total_applicants}</div>
            </div>
            <div class="stat-box">
                <div class="stat-label">Selected</div>
                <div class="stat-value">${data.num_selected}</div>
            </div>
            <div class="stat-box">
                <div class="stat-label">Fairness Mode</div>
                <div class="stat-value" style="font-size: 1.1rem;">${document.getElementById('fairness-mode').options[document.getElementById('fairness-mode').selectedIndex].text}</div>
            </div>
        `;

        // Update adjusted title
        const fairnessText = document.getElementById('fairness-mode').options[document.getElementById('fairness-mode').selectedIndex].text;
        document.getElementById('adjusted-title').textContent = fairnessText;

        // Store data for comparison
        originalRankingData = data.original_ranking;
        adjustedRankingData = data.adjusted_ranking;

        // Create tables with change indicators
        createRankingTable(data.original_ranking, 'original-table'); // No comparison for original
        createRankingTable(data.adjusted_ranking, 'adjusted-table', data.original_ranking); // Compare with original

        // Create metrics with pie charts
        createMetrics(data.original_metrics, 'original-metrics', 'original-chart');
        createMetrics(data.adjusted_metrics, 'adjusted-metrics', 'adjusted-chart');

        // Display changes
        displayChanges(data.original_ranking, data.adjusted_ranking);

        // Scroll to results
        document.getElementById('results').scrollIntoView({ behavior: 'smooth' });

    } catch (error) {
        alert('Error: ' + error.message);
        document.getElementById('loading').style.display = 'none';
    }
}

// Run button event listener
document.getElementById('run-ranking').addEventListener('click', runRanking);

// Allow Enter key in num-selected input
document.getElementById('num-selected').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        runRanking();
    }
});
