// report.js - renders the safety report and handles PDF export

const ReportUI = (() => {
    const RISK_COLORS = { LOW: '#2ed573', MEDIUM: '#ffa502', HIGH: '#ff4757' };
    const GAUGE_OFFSETS = { LOW: 210, MEDIUM: 125, HIGH: 40 };
    const LAYER_ICONS = { waterbodies: '🌊', forests: '🌲', ecosensitive: '🦋', restricted: '🏛️' };
    const LAYER_NAMES = { waterbodies: 'Water Bodies & Lakes', forests: 'Forest Boundaries', ecosensitive: 'Eco-Sensitive Zones', restricted: 'Restricted Lands' };

    function renderReport(report) {
        document.getElementById('report-section').style.display = 'block';

        // Gauge
        const risk = report.risk.level;
        const color = RISK_COLORS[risk];
        const gauge = document.getElementById('gauge-fill');
        gauge.style.strokeDashoffset = GAUGE_OFFSETS[risk] || 251;
        document.getElementById('gauge-label').textContent = risk;
        document.getElementById('gauge-label').style.color = color;
        document.getElementById('gauge-sublabel').textContent = `${report.risk.confidence}% Confidence`;
        document.getElementById('report-id').textContent = report.report_id;
        document.getElementById('confidence-value').textContent = `${report.risk.confidence}%`;
        document.getElementById('survey-no').textContent = report.parcel.survey_number;
        document.getElementById('location-value').textContent = `${report.parcel.district}, ${report.parcel.taluk}`;

        // Validation cards
        const grid = document.getElementById('validation-grid');
        grid.innerHTML = '';
        ['waterbodies','forests','ecosensitive','restricted'].forEach(key => {
            const v = report.validation[key];
            if (!v) return;
            const statusClass = v.status === 'CLEAR' ? 'clear' : v.status === 'WARNING' ? 'warning' : 'flagged';
            const card = document.createElement('div');
            card.className = `validation-card ${statusClass}`;
            card.innerHTML = `
                <div class="v-icon">${LAYER_ICONS[key]}</div>
                <div class="v-name">${LAYER_NAMES[key]}</div>
                <div class="v-status ${statusClass}">${v.status}</div>
                <div class="v-overlap" style="color:${statusClass==='clear'?'#2ed573':statusClass==='warning'?'#ffa502':'#ff4757'}">${v.total_overlap_percentage.toFixed(1)}%</div>
                <div class="v-detail">
                    ${v.has_overlap ? `Overlaps ${v.overlap_count} feature(s)<br>${v.total_overlap_sqm.toFixed(0)} m² affected` : v.nearest_feature ? `Nearest: ${v.nearest_feature}<br>Distance: ${v.nearest_distance_m.toFixed(0)}m` : 'No nearby features'}
                </div>`;
            grid.appendChild(card);
        });

        // Feature importance bars
        const impContainer = document.getElementById('importance-bars');
        impContainer.innerHTML = '';
        const imp = report.feature_importance || {};
        const maxImp = Math.max(...Object.values(imp), 1);
        const impColors = ['#00d4ff','#7c3aed','#2ed573','#ffa502','#ff4757','#e056a0','#0099ff','#ff6347','#a29bfe','#fd79a8'];
        let ci = 0;
        for (const [name, val] of Object.entries(imp)) {
            const pct = (val / maxImp) * 100;
            const row = document.createElement('div');
            row.className = 'imp-row';
            row.innerHTML = `
                <span class="imp-label">${name.replace(/_/g,' ')}</span>
                <div class="imp-bar-bg"><div class="imp-bar" style="width:${pct}%;background:${impColors[ci%impColors.length]}">${val.toFixed(1)}%</div></div>`;
            impContainer.appendChild(row);
            ci++;
        }

        // Charts
        ChartController.renderRiskChart(report.risk.probabilities);
        ChartController.renderOverlapChart(report.validation);
        ChartController.renderSatelliteChart(report.satellite);

        document.getElementById('report-section').scrollIntoView({ behavior: 'smooth' });
    }

    function renderInsights(insights) {
        document.getElementById('insights-section').style.display = 'block';
        document.getElementById('insight-summary').innerHTML = `<p>${insights.summary}</p>`;

        const list = document.getElementById('explanations-list');
        list.innerHTML = '';
        (insights.detailed_explanations || []).slice(1).forEach(text => {
            const item = document.createElement('div');
            const cls = text.includes('ALERT') ? 'alert' : text.includes('WARNING') ? 'warn' : 'safe';
            item.className = `explanation-item ${cls}`;
            item.textContent = text;
            list.appendChild(item);
        });

        const recCard = document.getElementById('recommendations-card');
        const recList = document.getElementById('recommendations-list');
        recCard.style.display = 'block';
        recList.innerHTML = '';
        (insights.recommendations || []).forEach(r => {
            const li = document.createElement('li');
            li.textContent = r;
            recList.appendChild(li);
        });

        const disc = document.getElementById('disclaimer-card');
        disc.style.display = 'block';
        document.getElementById('disclaimer-text').textContent = insights.disclaimer;
    }

    return { renderReport, renderInsights };
})();

async function exportPDF() {
    const btn = document.getElementById('export-btn');
    btn.textContent = 'Generating...';
    btn.disabled = true;
    try {
        const { jsPDF } = window.jspdf;
        const content = document.getElementById('report-content');
        const canvas = await html2canvas(content, { backgroundColor: '#0a0e27', scale: 1.5, useCORS: true });
        const pdf = new jsPDF('p','mm','a4');
        const w = pdf.internal.pageSize.getWidth();
        const h = (canvas.height * w) / canvas.width;
        pdf.addImage(canvas.toDataURL('image/png'), 'PNG', 0, 0, w, h);
        pdf.save('KGIS_Land_Safety_Report.pdf');
    } catch(e) { console.error('PDF export error:', e); alert('PDF export failed. Please try again.'); }
    btn.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg> Export PDF';
    btn.disabled = false;
}
