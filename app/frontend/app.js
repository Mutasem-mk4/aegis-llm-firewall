document.addEventListener('DOMContentLoaded', () => {
    // --- State & DOM Elements ---
    let token = localStorage.getItem('fw_jwt');
    let currentTenantApiKey = null;
    let blockedWords = [];
    
    let trafficChart;

    const els = {
        loginScreen: document.getElementById('login-screen'),
        dashScreen: document.getElementById('dashboard-screen'),
        loginForm: document.getElementById('login-form'),
        loginError: document.getElementById('login-error'),
        tenantSelect: document.getElementById('tenant-select'),
        metricTotal: document.getElementById('metric-total'),
        metricBlocked: document.getElementById('metric-blocked'),
        metricTokens: document.getElementById('metric-tokens'),
        metricCost: document.getElementById('metric-cost'),
        piiToggle: document.getElementById('pii-toggle'),
        newWordInput: document.getElementById('new-word'),
        addWordForm: document.getElementById('add-word-form'),
        blockedList: document.getElementById('blocked-words-list'),
        savePolicyBtn: document.getElementById('save-policy-btn'),
        logoutBtn: document.getElementById('logout-btn'),
        toast: document.getElementById('toast'),
        body: document.body
    };

    // --- Boot ---
    if (token) {
        showDashboard();
    }

    // --- Core UI Logic ---
    function showToast() {
        els.toast.classList.remove('translate-y-20', 'opacity-0');
        setTimeout(() => {
            els.toast.classList.add('translate-y-20', 'opacity-0');
        }, 3000);
    }

    function renderWords() {
        els.blockedList.innerHTML = '';
        blockedWords.forEach((word, index) => {
            const badge = document.createElement('div');
            badge.className = 'bg-alert/20 text-alert border border-alert/50 text-xs px-2 py-1 rounded flex items-center gap-2';
            badge.innerHTML = `
                <span>${word}</span>
                <button class="hover:text-white" onclick="removeWord(${index})">&times;</button>
            `;
            els.blockedList.appendChild(badge);
        });
    }

    window.removeWord = (index) => {
        blockedWords.splice(index, 1);
        renderWords();
    };

    function initChart() {
        const ctx = document.getElementById('trafficChart').getContext('2d');
        trafficChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Allowed (Clean)', 'Blocked / Masked Threads'],
                datasets: [{
                    data: [1, 0], // placeholders
                    backgroundColor: ['#10b981', '#ef4444'],
                    borderWidth: 0,
                    hoverOffset: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '75%',
                plugins: {
                    legend: { position: 'bottom', labels: { color: '#94a3b8' } }
                }
            }
        });
    }

    // --- API Calls ---
    async function apiFetch(endpoint, options = {}) {
        options.headers = {
            ...options.headers,
            'Authorization': `Bearer ${token}`,
            'Content-Type': options.body instanceof URLSearchParams ? 'application/x-www-form-urlencoded' : 'application/json'
        };
        const res = await fetch(`/api/admin${endpoint}`, options);
        if (res.status === 401) { logout(); throw new Error('Unauthorized'); }
        return res;
    }

    async function loadMetrics() {
        try {
            const res = await apiFetch('/metrics');
            const data = await res.json();
            const total = data.data.total_requests;
            const blocked = data.data.blocked_requests;
            
            els.metricTotal.innerText = total;
            els.metricBlocked.innerText = blocked;
            els.metricTokens.innerText = data.data.total_tokens_processed || 0;
            els.metricCost.innerText = '$' + (data.data.total_cost_usd || 0).toFixed(4);
            
            if(trafficChart) {
                trafficChart.data.datasets[0].data = [total - blocked, blocked];
                trafficChart.update();
            }
        } catch (e) { console.error('Metrics failed', e); }
    }

    async function loadTenants() {
        try {
            const res = await apiFetch('/tenants');
            const tenants = await res.json();
            els.tenantSelect.innerHTML = '';
            tenants.forEach(t => {
                const opt = document.createElement('option');
                opt.value = t.id;
                opt.dataset.apiKey = t.api_key;
                opt.textContent = `${t.name} (ID: ${t.id})`;
                els.tenantSelect.appendChild(opt);
            });
            if (tenants.length > 0) {
                switchTenant();
            }
        } catch (e) { console.error('Tenants failed', e); }
    }

    async function switchTenant() {
        const option = els.tenantSelect.options[els.tenantSelect.selectedIndex];
        const tenantId = option.value;
        currentTenantApiKey = option.dataset.apiKey;

        try {
            const res = await apiFetch(`/policy/${tenantId}`);
            const policy = await res.json();
            blockedWords = policy.blocked_words || [];
            els.piiToggle.checked = policy.enable_pii_masking;
            renderWords();
        } catch (e) { console.error('Policy fetch failed', e); }
    }

    // --- Event Listeners ---
    els.loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const params = new URLSearchParams();
        params.append('username', document.getElementById('username').value);
        params.append('password', document.getElementById('password').value);

        const res = await fetch('/api/admin/login', {
            method: 'POST',
            body: params
        });

        if (res.ok) {
            const data = await res.json();
            token = data.access_token;
            localStorage.setItem('fw_jwt', token);
            showDashboard();
        } else {
            els.loginError.classList.remove('hidden');
        }
    });

    els.addWordForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const word = els.newWordInput.value.trim();
        if (word && !blockedWords.includes(word)) {
            blockedWords.push(word);
            renderWords();
            els.newWordInput.value = '';
        }
    });

    els.tenantSelect.addEventListener('change', switchTenant);

    els.savePolicyBtn.addEventListener('click', async () => {
        if (!currentTenantApiKey) return;
        
        els.savePolicyBtn.innerText = 'DEPLOYING...';
        els.savePolicyBtn.classList.add('opacity-50', 'cursor-wait');

        const payload = {
            blocked_words: blockedWords,
            allowed_models: ["gpt-3.5-turbo", "llama2", "mistral"],
            enable_pii_masking: els.piiToggle.checked
        };

        try {
            const res = await fetch('/api/admin/policy', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'x-api-key': currentTenantApiKey,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            if (res.ok) {
                showToast();
            }
        } catch (e) {
            console.error('Failed to save policy');
        } finally {
            els.savePolicyBtn.innerText = 'DEPLOY POLICY & CLEAR REDIS';
            els.savePolicyBtn.classList.remove('opacity-50', 'cursor-wait');
        }
    });

    els.logoutBtn.addEventListener('click', logout);

    function logout() {
        localStorage.removeItem('fw_jwt');
        token = null;
        els.dashScreen.classList.add('hidden');
        els.loginScreen.classList.remove('hidden');
        els.body.classList.replace('items-start', 'items-center');
        els.loginError.classList.add('hidden');
    }

    function showDashboard() {
        els.loginScreen.classList.add('hidden');
        els.dashScreen.classList.remove('hidden');
        els.body.classList.replace('items-center', 'items-start');
        
        if (!trafficChart) initChart();
        loadMetrics();
        loadTenants();
        
        // Auto refresh metrics every 5 seconds for the "Command Center" feel
        setInterval(loadMetrics, 5000);
    }
});
