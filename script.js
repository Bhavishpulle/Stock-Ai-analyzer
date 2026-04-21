let portfolio = [];
let chartInstance = null;

// DOM Elements
const uploadSection = document.getElementById('upload-section');
const resultsSection = document.getElementById('results-section');
const loadingState = document.getElementById('loading');

// URL Input Elements
const csvUrlInput = document.getElementById('csv-url');
const loadUrlBtn = document.getElementById('load-url-btn');

// Manual Entry Elements
const manualTicker = document.getElementById('manual-ticker');
const manualShares = document.getElementById('manual-shares');
const manualCost = document.getElementById('manual-cost');
const addManualBtn = document.getElementById('add-manual-btn');
const manualList = document.getElementById('manual-list');
const analyzeManualBtn = document.getElementById('analyze-manual-btn');

// Tabs Logic
document.querySelectorAll('.nav-tab').forEach(tab => {
    tab.addEventListener('click', (e) => {
        e.preventDefault();
        
        // Remove active from all tabs and views
        document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.view-section').forEach(v => {
            if(!v.classList.contains('hidden')) {
                v.classList.add('hidden');
            }
        });
        
        // Set active tab and view
        e.target.classList.add('active');
        const targetView = document.getElementById(e.target.getAttribute('data-target'));
        if(targetView) targetView.classList.remove('hidden');
    });
});

// URL Logic
loadUrlBtn.addEventListener('click', () => {
    const url = csvUrlInput.value.trim();
    if (!url) {
        alert("Please enter a valid URL");
        return;
    }
    
    Papa.parse(url, {
        download: true,
        header: true,
        skipEmptyLines: true,
        complete: function(results) {
            try {
                portfolio = results.data.map(row => {
                    const keys = Object.keys(row);
                    const tickerKey = keys.find(k => k.toLowerCase().includes('ticker') || k.toLowerCase().includes('symbol'));
                    const sharesKey = keys.find(k => k.toLowerCase().includes('share') || k.toLowerCase().includes('qty'));
                    const costKey = keys.find(k => k.toLowerCase().includes('cost') || k.toLowerCase().includes('price'));

                    if (!tickerKey || !sharesKey || !costKey) throw new Error("Invalid CSV format. Need Ticker, Shares, Average Cost.");

                    return {
                        ticker: row[tickerKey].trim(),
                        shares: parseFloat(row[sharesKey]),
                        avgCost: parseFloat(row[costKey])
                    };
                });
                analyzePortfolio();
            } catch (e) {
                alert(e.message);
            }
        },
        error: function(err) {
            alert("Error fetching CSV: " + err.message);
        }
    });
});

// Manual Entry Logic
addManualBtn.addEventListener('click', () => {
    const ticker = manualTicker.value.trim().toUpperCase();
    const shares = parseFloat(manualShares.value);
    const avgCost = parseFloat(manualCost.value);

    if (!ticker || isNaN(shares) || isNaN(avgCost)) {
        alert('Please fill all fields correctly.');
        return;
    }

    portfolio.push({ ticker, shares, avgCost });
    
    manualTicker.value = '';
    manualShares.value = '';
    manualCost.value = '';

    updateManualList();
});

function updateManualList() {
    manualList.innerHTML = portfolio.map((item, index) => `
        <div style="display: flex; justify-content: space-between; padding: 0.5rem; background: rgba(255,255,255,0.05); margin-top: 0.5rem; border-radius: 4px;">
            <span><strong>${item.ticker}</strong>: ${item.shares} shares @ ${item.avgCost}</span>
            <button onclick="removeManual(${index})" style="background:none; border:none; color:var(--danger); cursor:pointer;"><i data-lucide="x-circle"></i></button>
        </div>
    `).join('');
    lucide.createIcons();
    
    if (portfolio.length > 0) {
        analyzeManualBtn.classList.remove('hidden');
    } else {
        analyzeManualBtn.classList.add('hidden');
    }
}

window.removeManual = (index) => {
    portfolio.splice(index, 1);
    updateManualList();
};

analyzeManualBtn.addEventListener('click', analyzePortfolio);

// API Calls and Rendering
async function analyzePortfolio() {
    if (portfolio.length === 0) return;

    uploadSection.classList.add('hidden');
    loadingState.classList.remove('hidden');

    try {
        // Analyze Portfolio
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ portfolio })
        });
        
        const data = await response.json();
        if (data.error) throw new Error(data.error);

        renderResults(data);

        // Fetch Suggestions
        fetch('/api/suggest', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ portfolio })
        })
        .then(res => res.json())
        .then(suggestData => renderSuggestions(suggestData.suggestions))
        .catch(console.error);

        // Fetch Prediction
        fetch('/api/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ portfolio })
        })
        .then(res => res.json())
        .then(predictData => renderPredictionChart(predictData))
        .catch(console.error);

        loadingState.classList.add('hidden');
        resultsSection.classList.remove('hidden');

    } catch (error) {
        alert("Error analyzing portfolio: " + error.message);
        uploadSection.classList.remove('hidden');
        loadingState.classList.add('hidden');
    }
}

function getCurrencyFormatter() {
    const currency = document.getElementById('currency-select').value;
    return new Intl.NumberFormat('en-IN', { style: 'currency', currency: currency });
}

function renderResults(data) {
    const formatter = getCurrencyFormatter();
    
    // Summary
    document.getElementById('total-value').textContent = formatter.format(data.summary.totalValue);
    document.getElementById('total-cost').textContent = formatter.format(data.summary.totalCost);
    
    const pnlEl = document.getElementById('total-pnl');
    const pnlPercentEl = document.getElementById('total-pnl-percent');
    const pnlCard = document.getElementById('pnl-card');
    
    pnlEl.textContent = formatter.format(Math.abs(data.summary.totalPnl));
    pnlEl.textContent = (data.summary.totalPnl < 0 ? '-' : '+') + pnlEl.textContent;
    
    pnlPercentEl.textContent = data.summary.totalPnlPercent.toFixed(2) + '%';

    if (data.summary.totalPnl >= 0) {
        pnlEl.className = 'positive';
        pnlPercentEl.className = 'badge positive';
    } else {
        pnlEl.className = 'negative';
        pnlPercentEl.className = 'badge negative';
    }

    // Table
    const tbody = document.querySelector('#portfolio-table tbody');
    tbody.innerHTML = data.portfolio.map(item => {
        const pnlClass = item.pnl >= 0 ? 'positive' : 'negative';
        const sign = item.pnl >= 0 ? '+' : '';
        return `
            <tr>
                <td><strong>${item.ticker}</strong></td>
                <td>${item.shares}</td>
                <td>${formatter.format(item.avgCost)}</td>
                <td>${formatter.format(item.currentPrice)}</td>
                <td>${formatter.format(item.currentValue)}</td>
                <td class="${pnlClass}">
                    ${sign}${formatter.format(item.pnl)} <br>
                    <small>(${sign}${item.pnlPercent.toFixed(2)}%)</small>
                </td>
            </tr>
        `;
    }).join('');
}

function renderSuggestions(suggestions) {
    const list = document.getElementById('suggestions-list');
    const formatter = getCurrencyFormatter();

    list.innerHTML = suggestions.map(s => `
        <div class="suggestion-item">
            <div class="suggestion-info">
                <h4>${s.name} (${s.ticker})</h4>
                <p>${s.reason}</p>
                <small>Current Price: ${formatter.format(s.currentPrice)}</small>
            </div>
            <div class="growth-score">
                <span title="Simulated Growth Score">${s.growthScore}</span>
                <small style="color: var(--text-muted)">Score</small>
            </div>
        </div>
    `).join('');
}

function renderPredictionChart(data) {
    const ctx = document.getElementById('predictionChart').getContext('2d');
    
    if (chartInstance) {
        chartInstance.destroy();
    }
    
    const allDates = [...data.historical.dates, ...data.prediction.dates];
    const historicalData = data.historical.values;
    // Pad prediction with nulls so it starts after historical
    const predictionData = Array(historicalData.length - 1).fill(null).concat(
        [historicalData[historicalData.length-1]], 
        data.prediction.values
    );

    chartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: allDates,
            datasets: [
                {
                    label: 'Historical Value',
                    data: historicalData,
                    borderColor: '#6366f1',
                    backgroundColor: 'rgba(99, 102, 241, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    pointRadius: 0
                },
                {
                    label: '30-Day Forecast (Linear Regression)',
                    data: predictionData,
                    borderColor: '#10b981',
                    borderDash: [5, 5],
                    borderWidth: 2,
                    fill: false,
                    pointRadius: 0
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: {
                    labels: { color: '#f0f0f5' }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#9aa0a6' }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#9aa0a6' }
                }
            }
        }
    });
}
