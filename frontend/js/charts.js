// charts.js - chart.js visualizations for risk and satellite data

const ChartController = (() => {
    let riskChart = null, overlapChart = null, satelliteChart = null;

    const COLORS = {
        green: '#2ed573', yellow: '#ffa502', red: '#ff4757',
        blue: '#0099ff', pink: '#e056a0', orange: '#ff6347', accent: '#00d4ff',
    };

    function renderRiskChart(probabilities) {
        const ctx = document.getElementById('riskChart');
        if (!ctx) return;
        if (riskChart) riskChart.destroy();

        riskChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Low Risk', 'Medium Risk', 'High Risk'],
                datasets: [{
                    data: [probabilities.LOW || 0, probabilities.MEDIUM || 0, probabilities.HIGH || 0],
                    backgroundColor: [COLORS.green, COLORS.yellow, COLORS.red],
                    borderWidth: 0, hoverOffset: 8,
                }]
            },
            options: {
                responsive: true, maintainAspectRatio: true,
                cutout: '65%',
                plugins: {
                    legend: { position: 'bottom', labels: { color: '#8b92b0', font: { size: 11, family: 'Inter' }, padding: 12, usePointStyle: true, pointStyleWidth: 8 } },
                }
            }
        });
    }

    function renderOverlapChart(validation) {
        const ctx = document.getElementById('overlapChart');
        if (!ctx) return;
        if (overlapChart) overlapChart.destroy();

        const layers = ['waterbodies','forests','ecosensitive','restricted'];
        const labels = ['Water Bodies','Forests','Eco-Sensitive','Restricted'];
        const colors = [COLORS.blue, COLORS.green, COLORS.pink, COLORS.orange];
        const data = layers.map(l => validation[l]?.total_overlap_percentage || 0);

        overlapChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels,
                datasets: [{ label: 'Overlap %', data, backgroundColor: colors.map(c=>c+'99'), borderColor: colors, borderWidth: 1.5, borderRadius: 6 }]
            },
            options: {
                responsive: true, maintainAspectRatio: true, indexAxis: 'y',
                scales: { x: { grid: { color: 'rgba(100,140,255,0.06)' }, ticks: { color: '#8b92b0', font: { size: 10 } } }, y: { grid: { display: false }, ticks: { color: '#8b92b0', font: { size: 11 } } } },
                plugins: { legend: { display: false } }
            }
        });
    }

    function renderSatelliteChart(satellite) {
        const ctx = document.getElementById('satelliteChart');
        if (!ctx) return;
        if (satelliteChart) satelliteChart.destroy();

        const ndvi = satellite.ndvi?.value || 0;
        const ndwi = satellite.ndwi?.value || 0;
        const ndbi = satellite.ndbi?.value || 0;
        const lst = (satellite.lst?.value || 25) / 50; // normalize

        satelliteChart = new Chart(ctx, {
            type: 'radar',
            data: {
                labels: ['NDVI', 'NDWI', 'NDBI', 'LST (norm)'],
                datasets: [{
                    label: 'Satellite Indices',
                    data: [ndvi, ndwi, ndbi, lst],
                    backgroundColor: 'rgba(0,212,255,0.15)',
                    borderColor: COLORS.accent,
                    borderWidth: 2, pointBackgroundColor: COLORS.accent, pointRadius: 4,
                }]
            },
            options: {
                responsive: true, maintainAspectRatio: true,
                scales: { r: { grid: { color: 'rgba(100,140,255,0.1)' }, ticks: { display: false }, pointLabels: { color: '#8b92b0', font: { size: 11 } }, suggestedMin: -0.5, suggestedMax: 1 } },
                plugins: { legend: { display: false } }
            }
        });
    }

    return { renderRiskChart, renderOverlapChart, renderSatelliteChart };
})();
