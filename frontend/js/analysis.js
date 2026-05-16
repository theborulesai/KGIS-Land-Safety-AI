// analysis.js - validation progress UI

const AnalysisUI = (() => {
    const STEPS = ['parcel','kgis','water','forest','eco','restricted','satellite','ai'];

    function showProgress() {
        document.getElementById('progress-section').style.display = 'block';
        STEPS.forEach(s => {
            const el = document.getElementById(`step-${s}`);
            if (el) { el.className = 'progress-step'; el.querySelector('.step-status').textContent = 'Pending'; }
        });
        document.getElementById('progress-section').scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    function hideProgress() {
        document.getElementById('progress-section').style.display = 'none';
    }

    async function animateSteps() {
        for (let i = 0; i < STEPS.length; i++) {
            const el = document.getElementById(`step-${STEPS[i]}`);
            if (!el) continue;
            el.className = 'progress-step active';
            el.querySelector('.step-status').textContent = 'Processing...';
            await sleep(300 + Math.random() * 200);
            el.className = 'progress-step done';
            el.querySelector('.step-status').textContent = '✓ Complete';
        }
        await sleep(300);
    }

    function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

    return { showProgress, hideProgress, animateSteps };
})();
