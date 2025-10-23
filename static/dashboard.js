document.addEventListener("DOMContentLoaded", () => {
    // ---------------------------
    // Hamburger menu toggle
    // ---------------------------
    const toggleBtn = document.getElementById("menu-toggle");
    const panel = document.getElementById("dropdown-panel");

    if (toggleBtn && panel) {
        toggleBtn.addEventListener("click", () => {
            toggleBtn.classList.toggle("active");
            panel.classList.toggle("active");

            const expanded = panel.classList.contains("active");
            panel.setAttribute("aria-hidden", String(!expanded));
            toggleBtn.setAttribute("aria-expanded", String(expanded));
        });
    } else {
        console.warn("Menu toggle or panel not found on this page.");
    }

    // ---------------------------
    // KPI Cards — Daily Totals
    // ---------------------------
    async function updateDailyTotals() {
        try {
            const response = await fetch('/api/daily_totals');
            if (!response.ok) throw new Error('Failed to fetch daily totals');

            const data = await response.json();
            document.getElementById('totalIn').textContent = data.IN || 0;
            document.getElementById('totalOut').textContent = data.OUT || 0;
        } catch (err) {
            console.error('Error fetching daily totals:', err);
        }
    }

    updateDailyTotals();
    setInterval(updateDailyTotals, 5000);

    // ---------------------------
    // Chart.js — Last 7 Days
    // ---------------------------
    if (typeof Chart !== "undefined") {
        const humanCtx = document.getElementById('activityChart')?.getContext('2d');
        if (humanCtx) {
            const humanChart = new Chart(humanCtx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [
                        {
                            label: 'IN',
                            data: [],
                            borderColor: '#4CAF50',
                            backgroundColor: 'rgba(76, 175, 80, 0.2)',
                            fill: true,
                            tension: 0.4
                        },
                        {
                            label: 'OUT',
                            data: [],
                            borderColor: '#F44336',
                            backgroundColor: 'rgba(244, 67, 54, 0.2)',
                            fill: true,
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { position: 'top' } },
                    scales: { y: { beginAtZero: true } }
                }
            });

            async function updateWeeklyTotalsDaily() {
                try {
                    const response = await fetch('/api/weekly_totals');
                    if (!response.ok) throw new Error("Failed to fetch weekly totals");
                    const data = await response.json();

                    humanChart.data.labels = data.labels;
                    humanChart.data.datasets[0].data = data.in;
                    humanChart.data.datasets[1].data = data.out;
                    humanChart.update();
                } catch (err) {
                    console.error("Error updating weekly totals:", err);
                }
            }

            updateWeeklyTotalsDaily();
        }
    }

    // ---------------------------
    // ✅ Traffic Chart — Alerts Source Ratio (Updated for Polling)
    // ---------------------------
    const trafficCtx = document.getElementById('trafficChart')?.getContext('2d');
    const legendContainer = document.getElementById('trafficLegend');

    if (trafficCtx && legendContainer) {
        let trafficChart; // Declare chart variable in a higher scope

        // Function to initialize the chart with empty data
        function initializeTrafficChart() {
            trafficChart = new Chart(trafficCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Loading...'],
                    datasets: [{
                        data: [100],
                        backgroundColor: ['#CFD8DC'],
                        borderWidth: 0,
                        hoverOffset: 8
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: '70%',
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                label: function (context) {
                                    let label = context.label || '';
                                    if (label) label += ': ';
                                    if (context.parsed !== null) label += context.parsed + '%';
                                    return label;
                                }
                            }
                        }
                    }
                }
            });
        }

        // Function to fetch data and update the chart
        async function updateTrafficChart() {
            try {
                const response = await fetch('/api/alerts_summary');
                if (!response.ok) throw new Error('Failed to fetch alerts summary');

                const data = await response.json();

                // Update chart data
                trafficChart.data.labels = data.labels;
                trafficChart.data.datasets[0].data = data.data;
                trafficChart.data.datasets[0].backgroundColor = ['#1976D2', '#64B5F6', '#FFA726']; // Add more colors if needed
                trafficChart.update();

                // Update legend
                legendContainer.innerHTML = '';
                data.labels.forEach((label, i) => {
                    const legendItem = document.createElement('div');
                    legendItem.className = 'legend-item';
                    const colorBox = document.createElement('span');
                    colorBox.className = 'legend-color';
                    colorBox.style.backgroundColor = trafficChart.data.datasets[0].backgroundColor[i];
                    const labelText = document.createElement('span');
                    labelText.textContent = `${label} ${data.data[i]}%`;
                    legendItem.appendChild(colorBox);
                    legendItem.appendChild(labelText);
                    legendContainer.appendChild(legendItem);
                });
            } catch (err) {
                console.error('Error fetching alerts summary:', err);
            }
        }

        // --- MODIFICATION START ---
        // Initialize the chart once on page load
        initializeTrafficChart();
        // Fetch the initial data
        updateTrafficChart();
        // Set up polling to refresh the chart every 5 seconds
        setInterval(updateTrafficChart, 5000);
        // --- MODIFICATION END ---
    }

    // ---------------------------
    // ✅ KPI Card — Daily Alerts (Updated)
    // ---------------------------
    async function updateDailyAlerts() {
        try {
            const response = await fetch('/api/daily_alerts');
            if (!response.ok) throw new Error('Failed to fetch daily alerts');

            const data = await response.json();
            document.getElementById('totalAlerts').textContent = data.alerts || 0;
            console.log(`Daily alerts updated: ${data.alerts}`);
        } catch (err) {
            console.error('Error fetching daily alerts:', err);
        }
    }

    function scheduleDailyAlertsRefresh() {
        const now = new Date();
        let noon = new Date();
        noon.setHours(12, 0, 0, 0); // Set time to 12:00:00 PM today

        // If it's already past noon today, schedule for tomorrow
        if (now > noon) {
            noon.setDate(noon.getDate() + 1);
        }

        const msUntilNoon = noon - now;
        console.log(`Scheduling next alert refresh for: ${noon.toISOString()}`);

        setTimeout(() => {
            updateDailyAlerts(); // Refresh the data
            scheduleDailyAlertsRefresh(); // Schedule the next day's refresh
        }, msUntilNoon);
    }

    // Initial fetch when the page loads
    updateDailyAlerts();
    // Schedule the daily refresh at 12:00 PM
    scheduleDailyAlertsRefresh();
});