// app.js - main application logic

// input tab switching
function switchInputTab(tab) {
    document.querySelectorAll('.input-tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.input-panel').forEach(p => p.classList.remove('active'));
    document.getElementById(`tab-${tab}`).classList.add('active');
    document.getElementById(`panel-${tab}`).classList.add('active');
}

// sample parcel quick select
function useSample(surveyNo) {
    switchInputTab('survey');
    document.getElementById('survey-input').value = surveyNo;
    document.getElementById('survey-input').focus();
}

// main validation
async function runValidation() {
    const btn = document.getElementById('validate-btn');
    const surveyTab = document.getElementById('tab-survey').classList.contains('active');

    let payload = {};
    if (surveyTab) {
        const sv = document.getElementById('survey-input').value.trim();
        if (!sv) { shakeInput('survey-input'); return; }
        payload.survey_number = sv;
    } else {
        const lat = parseFloat(document.getElementById('lat-input').value);
        const lng = parseFloat(document.getElementById('lng-input').value);
        if (isNaN(lat) || isNaN(lng)) { shakeInput('lat-input'); return; }
        if (lat < 11.5 || lat > 18.5 || lng < 74.0 || lng > 78.6) {
            alert('Coordinates must be within Karnataka.\nLat: 11.5–18.5, Lng: 74.0–78.6');
            return;
        }
        payload.latitude = lat;
        payload.longitude = lng;
    }

    // UI: loading state
    btn.classList.add('loading');
    btn.disabled = true;
    updateStatus('Analyzing...', '#ffa502');

    // Show progress
    AnalysisUI.showProgress();
    const animPromise = AnalysisUI.animateSteps();

    try {
        const resp = await fetch('/api/validate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        await animPromise; // wait for animation

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.error || 'Validation failed');
        }

        const report = await resp.json();

        // Hide progress
        AnalysisUI.hideProgress();

        // Show parcel on map
        if (report.parcel.geometry) {
            MapController.showParcel(report.parcel.geometry, report.risk.level);
        }

        // Render report
        ReportUI.renderReport(report);

        // Render insights
        if (report.insights) {
            ReportUI.renderInsights(report.insights);
        }

        updateStatus('Analysis Complete', '#2ed573');

    } catch (err) {
        AnalysisUI.hideProgress();
        alert('Validation Error: ' + err.message);
        updateStatus('Error', '#ff4757');
    }

    btn.classList.remove('loading');
    btn.disabled = false;
}

// helpers
function shakeInput(id) {
    const el = document.getElementById(id);
    el.style.borderColor = '#ff4757';
    el.style.animation = 'shake 0.4s ease';
    setTimeout(() => { el.style.borderColor = ''; el.style.animation = ''; }, 500);
}

function updateStatus(text, color) {
    const dot = document.querySelector('.status-dot');
    const txt = document.querySelector('.status-text');
    if (dot) dot.style.background = color;
    if (txt) { txt.textContent = text; txt.style.color = color; }
}

// Shake animation
const style = document.createElement('style');
style.textContent = `@keyframes shake{0%,100%{transform:translateX(0)}25%{transform:translateX(-6px)}75%{transform:translateX(6px)}}`;
document.head.appendChild(style);

// nav active state
document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', (e) => {
        document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
        e.target.classList.add('active');
    });
});
