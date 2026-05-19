// ─── STATE MANAGEMENT & STATE VARIABLES ───
let authTab = 'login';
let currentUser = null;
let currentToken = localStorage.getItem('trading_token') || null;
let activeNav = 'dash';
let statusInterval = null;
let priceChart = null;
let selectedSymbol = 'BTC/USDT';

// API Headers Helper
function getHeaders() {
    const headers = { 'Content-Type': 'application/json' };
    if (currentToken) {
        headers['Authorization'] = `Bearer ${currentToken}`;
    }
    return headers;
}

// ─── INITIALIZATION ON DOCUMENT LOAD ───
document.addEventListener('DOMContentLoaded', () => {
    // Start Header Clock
    setInterval(updateClock, 1000);

    // Check if token exists
    if (currentToken) {
        checkTokenAndLogin();
    } else {
        showAuthScreen();
    }
});

function updateClock() {
    const clockEl = document.getElementById('current-clock');
    if (clockEl) {
        const now = new Date();
        clockEl.textContent = now.toLocaleTimeString();
    }
}

// ─── AUTHENTICATION FLOWS & VIEWS ───
function switchAuthTab(tab) {
    authTab = tab;
    document.getElementById('tab-login').classList.toggle('active', tab === 'login');
    document.getElementById('tab-register').classList.toggle('active', tab === 'register');

    const secretGroup = document.getElementById('admin-secret-group');
    const authBtnText = document.querySelector('#auth-btn span');

    if (tab === 'login') {
        authBtnText.textContent = 'Sign In Securely';
        secretGroup.classList.add('hidden');
    } else {
        authBtnText.textContent = 'Create New Account';
        toggleAdminSecretField();
    }
    clearAuthAlerts();
}

function toggleAdminSecretField() {
    const roleSelect = document.getElementById('auth-role');
    const secretGroup = document.getElementById('admin-secret-group');

    if (authTab === 'register' && roleSelect.value === 'admin') {
        secretGroup.classList.remove('hidden');
    } else {
        secretGroup.classList.add('hidden');
    }
}

// Clear error and success messages
function clearAuthAlerts() {
    document.getElementById('auth-error').classList.add('hidden');
    document.getElementById('auth-success').classList.add('hidden');
}

function showAuthError(message) {
    const banner = document.getElementById('auth-error');
    const text = document.getElementById('auth-error-text');
    text.textContent = message;
    banner.classList.remove('hidden');
    document.getElementById('auth-success').classList.add('hidden');
}

function showAuthSuccess(message) {
    const banner = document.getElementById('auth-success');
    const text = document.getElementById('auth-success-text');
    text.textContent = message;
    banner.classList.remove('hidden');
    document.getElementById('auth-error').classList.add('hidden');
}

// Submitting login / register
async function handleAuthSubmit(event) {
    event.preventDefault();
    clearAuthAlerts();

    const username = document.getElementById('auth-username').value.trim();
    const password = document.getElementById('auth-password').value;
    const role = document.getElementById('auth-role').value;
    const adminSecret = document.getElementById('auth-secret').value;

    if (authTab === 'login') {
        // Sign In
        try {
            const response = await fetch('/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });

            const result = await response.json();
            if (!response.ok) {
                showAuthError(result.detail || 'Authentication failed. Please verify credentials.');
                return;
            }

            // Login Successful
            currentToken = result.token;
            localStorage.setItem('trading_token', result.token);
            currentUser = { username: result.username, role: result.role };

            showToast('Security verification successful!', 'success');
            enterApplication();
        } catch (err) {
            showAuthError('Backend server unreachable. Make sure the server is running.');
            console.error(err);
        }
    } else {
        // Sign Up
        try {
            const body = { username, password, role };
            if (role === 'admin') {
                body.admin_secret = adminSecret;
            }

            const response = await fetch('/api/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body)
            });

            const result = await response.json();
            if (!response.ok) {
                showAuthError(result.detail || 'Registration failed.');
                return;
            }

            showAuthSuccess('Account created successfully! Switching to sign-in...');
            setTimeout(() => {
                switchAuthTab('login');
                document.getElementById('auth-username').value = username;
                document.getElementById('auth-password').value = '';
            }, 1500);

        } catch (err) {
            showAuthError('Backend connection failed.');
            console.error(err);
        }
    }
}

// Verify existing stored token
async function checkTokenAndLogin() {
    try {
        const response = await fetch('/api/auth/me', {
            method: 'GET',
            headers: getHeaders()
        });

        if (response.ok) {
            const user = await response.json();
            currentUser = { username: user.username, role: user.role };
            enterApplication();
        } else {
            // Bad token
            localStorage.removeItem('trading_token');
            currentToken = null;
            showAuthScreen();
        }
    } catch (err) {
        console.error('Server offline. Showing auth screen.', err);
        showAuthScreen();
    }
}

function showAuthScreen() {
    document.getElementById('auth-container').classList.remove('hidden');
    document.getElementById('app-container').classList.add('hidden');
    if (statusInterval) {
        clearInterval(statusInterval);
        statusInterval = null;
    }
}

function enterApplication() {
    document.getElementById('auth-container').classList.add('hidden');
    const appContainer = document.getElementById('app-container');
    appContainer.classList.remove('hidden');

    // Assign role styling classes for separation
    appContainer.className = 'app-layout role-' + currentUser.role;

    // Set Profile Displays
    document.getElementById('user-display-name').textContent = currentUser.username;
    const rolePill = document.getElementById('user-display-role');
    rolePill.textContent = currentUser.role === 'admin' ? 'Administrator' : 'Standard User';

    const profileIcon = document.getElementById('profile-icon');
    if (currentUser.role === 'admin') {
        rolePill.style.color = 'var(--orange)';
        profileIcon.className = 'fa-solid fa-user-gear';
        activeNav = 'admin-settings';
    } else {
        rolePill.style.color = 'var(--purple)';
        profileIcon.className = 'fa-solid fa-user-shield';
        activeNav = 'dash';
    }

    // Switch to active navigation tab
    switchNav(activeNav);

    // Setup and start status polling
    if (!statusInterval) {
        fetchStatus(); // immediate
        statusInterval = setInterval(fetchStatus, 3000); // 3 seconds poll
    }

    // Fetch patterns once
    fetchPatterns();
}

function handleLogout() {
    localStorage.removeItem('trading_token');
    currentToken = null;
    currentUser = null;
    showToast('Securely signed out.', 'info');
    showAuthScreen();
}

// ─── NAVIGATION CONTROLS ───
function switchNav(nav) {
    activeNav = nav;

    // Toggle active link highlights
    const navDash = document.getElementById('nav-dash');
    const navLogs = document.getElementById('nav-logs');
    const navAdminSettings = document.getElementById('nav-admin-settings');
    const navAdminPatterns = document.getElementById('nav-admin-patterns');

    if (navDash) navDash.classList.toggle('active', nav === 'dash');
    if (navLogs) navLogs.classList.toggle('active', nav === 'logs');
    if (navAdminSettings) navAdminSettings.classList.toggle('active', nav === 'admin-settings');
    if (navAdminPatterns) navAdminPatterns.classList.toggle('active', nav === 'admin-patterns');

    // Toggle content views
    document.getElementById('section-dash').classList.toggle('hidden', nav !== 'dash');
    document.getElementById('section-logs').classList.toggle('hidden', nav !== 'logs');
    document.getElementById('section-admin-settings').classList.toggle('hidden', nav !== 'admin-settings');
    document.getElementById('section-admin-patterns').classList.toggle('hidden', nav !== 'admin-patterns');

    // Header title update
    const titleEl = document.getElementById('page-title');
    const subtitleEl = document.getElementById('page-subtitle');

    if (nav === 'dash') {
        titleEl.textContent = 'Market Signals Dashboard';
        subtitleEl.textContent = 'Real-time price tracker, stats, and live signal matches.';
        if (priceChart) priceChart.update(); // redraw chart
    } else if (nav === 'logs') {
        titleEl.textContent = 'Transaction Ledger';
        subtitleEl.textContent = 'Archived database signal matches and trade records.';
        fetchLogs();
    } else if (nav === 'admin-settings') {
        titleEl.textContent = 'Engine Settings & Toggles';
        subtitleEl.textContent = 'Configure trading pairs, scan speed, matching parameters, and mode status.';
    } else if (nav === 'admin-patterns') {
        titleEl.textContent = 'Shape Waveform Manager';
        subtitleEl.textContent = 'Define, test, and register customized curves for correlation scans.';
        fetchPatterns();
    }
}

// ─── BOT POLLING STATUS & GRAPHS ───
async function fetchStatus() {
    try {
        const symbolQuery = encodeURIComponent(selectedSymbol);
        const response = await fetch(`/api/bot/status?symbol=${symbolQuery}`, {
            method: 'GET',
            headers: getHeaders()
        });

        if (!response.ok) {
            if (response.status === 401) handleLogout();
            return;
        }

        const data = await response.json();
        updateDashboardUI(data);
    } catch (err) {
        console.error('Error fetching bot status:', err);
    }
}

function updateDashboardUI(data) {
    // 1. Update selector tabs and symbol configuration
    if (data.config && data.config.symbols) {
        renderCoinSelectorTabs(data.config.symbols);
    }

    // 2. User Stats Cards Update
    const statUserSymbol = document.getElementById('stat-user-symbol');
    const statUserModePill = document.getElementById('stat-user-mode-pill');
    const statUserWindow = document.getElementById('stat-user-window');
    const statUserTimeframe = document.getElementById('stat-user-timeframe');
    const statUserThreshold = document.getElementById('stat-user-threshold');
    const statUserLatestAction = document.getElementById('stat-user-latest-action');
    const statUserLatestTime = document.getElementById('stat-user-latest-time');

    if (statUserSymbol) statUserSymbol.textContent = data.symbol;
    if (statUserModePill) {
        if (data.mock_mode) {
            statUserModePill.textContent = 'MOCK MODE';
            statUserModePill.className = 'badge badge-purple';
        } else {
            statUserModePill.textContent = 'LIVE FEED';
            statUserModePill.className = 'badge badge-info';
        }
    }
    if (statUserWindow) statUserWindow.textContent = `${data.config.window_size} Candles`;
    if (statUserTimeframe) statUserTimeframe.textContent = `Timeframe: ${data.config.timeframe}`;
    if (statUserThreshold) statUserThreshold.textContent = data.config.threshold.toFixed(2);

    if (data.signals && data.signals.length > 0) {
        const latest = data.signals[data.signals.length - 1];
        if (statUserLatestAction) {
            statUserLatestAction.textContent = `${latest.action} (${latest.pattern})`;
            statUserLatestAction.style.color = latest.action === 'BUY' ? 'var(--color-buy)' : 'var(--color-sell)';
        }
        if (statUserLatestTime) statUserLatestTime.textContent = `At: ${latest.timestamp}`;
    } else {
        if (statUserLatestAction) {
            statUserLatestAction.textContent = 'NONE';
            statUserLatestAction.style.color = 'var(--text-main)';
        }
        if (statUserLatestTime) statUserLatestTime.textContent = 'No signals yet';
    }

    // 3. Admin Overview Update
    const statAdminStatus = document.getElementById('stat-admin-status');
    const statAdminPill = document.getElementById('stat-admin-pill');
    const statAdminPairsCount = document.getElementById('stat-admin-pairs-count');
    const statAdminPairsList = document.getElementById('stat-admin-pairs-list');
    const statAdminTimeframe = document.getElementById('stat-admin-timeframe');
    const statAdminPoll = document.getElementById('stat-admin-poll');
    const statAdminMode = document.getElementById('stat-admin-mode');

    if (statAdminStatus && statAdminPill) {
        if (data.is_running) {
            statAdminStatus.textContent = 'Active Scanning';
            statAdminPill.textContent = 'RUNNING';
            statAdminPill.className = 'badge badge-success';
        } else {
            statAdminStatus.textContent = 'Suspended';
            statAdminPill.textContent = 'STOPPED';
            statAdminPill.className = 'badge badge-error';
        }
    }

    if (data.config && data.config.symbols) {
        if (statAdminPairsCount) statAdminPairsCount.textContent = `${data.config.symbols.length} Pairs`;
        if (statAdminPairsList) statAdminPairsList.textContent = data.config.symbols.map(s => s.split('/')[0]).join(', ');
    }
    if (data.config) {
        if (statAdminTimeframe) statAdminTimeframe.textContent = data.config.timeframe;
        if (statAdminPoll) statAdminPoll.textContent = `Poll: ${data.config.poll_seconds}s`;
    }
    if (statAdminMode) {
        statAdminMode.textContent = data.mock_mode ? 'MOCK RANDOM' : 'LIVE CCXT';
    }

    // 4. Update dynamic forms in Admin panel
    if (currentUser && currentUser.role === 'admin') {
        const toggleBtn = document.getElementById('btn-toggle-bot');
        if (toggleBtn) {
            if (data.is_running) {
                toggleBtn.innerHTML = '<i class="fa-solid fa-pause"></i> Suspend Bot Processing';
                toggleBtn.className = 'btn btn-danger btn-block';
            } else {
                toggleBtn.innerHTML = '<i class="fa-solid fa-play"></i> Initiate Bot Engine';
                toggleBtn.className = 'btn btn-success btn-block';
            }
        }

        // Auto fill form inputs if fields are not currently focused
        const focusedId = document.activeElement ? document.activeElement.id : null;
        const configFields = ['cfg-symbols', 'cfg-timeframe', 'cfg-poll', 'cfg-window', 'cfg-threshold', 'cfg-mock'];
        if (!configFields.includes(focusedId)) {
            if (document.getElementById('cfg-symbols') && data.config.symbols) {
                document.getElementById('cfg-symbols').value = data.config.symbols.join(', ');
            }
            if (document.getElementById('cfg-timeframe')) {
                document.getElementById('cfg-timeframe').value = data.config.timeframe;
            }
            if (document.getElementById('cfg-poll')) {
                document.getElementById('cfg-poll').value = data.config.poll_seconds;
            }
            if (document.getElementById('cfg-window')) {
                document.getElementById('cfg-window').value = data.config.window_size;
            }
            if (document.getElementById('cfg-threshold')) {
                document.getElementById('cfg-threshold').value = data.config.threshold;
            }
            if (document.getElementById('cfg-mock')) {
                document.getElementById('cfg-mock').value = data.mock_mode ? 'true' : 'false';
            }
        }
    }

    // 5. Draw Selected Price Chart Label & Price Graph
    const chartLabel = document.getElementById('chart-symbol-label');
    if (chartLabel) {
        chartLabel.textContent = `${data.symbol} - ${data.config.timeframe}`;
    }
    drawPriceChart(data.history, data.signals);

    // 6. Signals Feed & Badge Count
    renderSignalsFeed(data.signals);
    const countBadge = document.getElementById('signals-count');
    if (countBadge) {
        countBadge.textContent = `${data.signals.length} matches`;
    }
}

// Render dynamic Coin Tabs
function renderCoinSelectorTabs(symbols) {
    const container = document.getElementById('coin-selector-tabs');
    if (!container) return;

    if (symbols.length > 0 && !symbols.includes(selectedSymbol)) {
        selectedSymbol = symbols[0];
    }

    container.innerHTML = symbols.map(sym => {
        const activeClass = sym === selectedSymbol ? 'active' : '';
        const shortName = sym.split('/')[0];
        return `<button class="coin-tab ${activeClass}" onclick="selectCoin('${sym}')">
            ${shortName}
        </button>`;
    }).join('');
}

function selectCoin(symbol) {
    selectedSymbol = symbol;
    const buttons = document.querySelectorAll('.coin-tab');
    buttons.forEach(btn => {
        const btnText = btn.textContent.trim();
        btn.classList.toggle('active', symbol.startsWith(btnText));
    });

    // Trigger update immediately
    fetchStatus();
}

// Render dynamic signal side list
function renderSignalsFeed(signals) {
    const feed = document.getElementById('signals-feed');
    if (!feed) return;

    if (signals.length === 0) {
        feed.innerHTML = `
            <div class="empty-state">
                <i class="fa-solid fa-signal-stream-slash"></i>
                <p>Awaiting background market scanner events...</p>
            </div>`;
        return;
    }

    // Render in reverse (newest first)
    const reversed = [...signals].reverse();
    feed.innerHTML = reversed.map(s => {
        const badgeColor = s.action === 'BUY' ? 'badge-success' : 'badge-error';
        const actionLabel = s.action;
        return `
            <div class="signal-row">
                <div class="signal-left">
                    <span class="signal-pat-title">${s.pattern}</span>
                    <span class="signal-subinfo"><i class="fa-solid fa-clock"></i> ${s.timestamp} | Distance: ${s.distance}</span>
                </div>
                <div class="signal-right">
                    <div class="signal-price">$${s.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}</div>
                    <span class="badge ${badgeColor}">${actionLabel}</span>
                </div>
            </div>
        `;
    }).join('');
}

// Chart drawing function with Chart.js
function drawPriceChart(history, signals) {
    const canvas = document.getElementById('priceChart');
    if (!canvas) return;

    if (history.length === 0) {
        if (priceChart) {
            priceChart.destroy();
            priceChart = null;
        }
        return;
    }

    const labels = history.map(h => h.timestamp);
    const prices = history.map(h => h.price);

    // Map signals onto the graph timestamps
    const buyScatter = [];
    const sellScatter = [];

    signals.forEach(s => {
        const index = history.findIndex(h => h.timestamp === s.timestamp);
        if (index !== -1) {
            const pt = { x: s.timestamp, y: s.price };
            if (s.action === 'BUY') {
                buyScatter.push(pt);
            } else {
                sellScatter.push(pt);
            }
        }
    });

    if (priceChart) {
        // Update Chart Data directly
        priceChart.data.labels = labels;
        priceChart.data.datasets[0].data = prices;
        priceChart.data.datasets[1].data = buyScatter;
        priceChart.data.datasets[2].data = sellScatter;
        priceChart.update('none'); // silent update
    } else {
        const ctx = canvas.getContext('2d');

        // Neon color gradient for line
        const gradient = ctx.createLinearGradient(0, 0, 0, 300);
        gradient.addColorStop(0, 'rgba(0, 240, 255, 0.3)');
        gradient.addColorStop(1, 'rgba(0, 240, 255, 0.0)');

        priceChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Price Feed',
                        data: prices,
                        borderColor: '#00f0ff',
                        borderWidth: 2,
                        backgroundColor: gradient,
                        fill: true,
                        tension: 0.25,
                        pointRadius: 3,
                        pointBackgroundColor: '#00f0ff',
                        order: 3
                    },
                    {
                        label: 'BUY Match',
                        data: buyScatter,
                        type: 'scatter',
                        backgroundColor: '#10b981',
                        borderColor: '#f8fafc',
                        borderWidth: 1.5,
                        pointRadius: 9,
                        pointStyle: 'triangle',
                        rotation: 0,
                        z: 99,
                        order: 1
                    },
                    {
                        label: 'SELL Match',
                        data: sellScatter,
                        type: 'scatter',
                        backgroundColor: '#ef4444',
                        borderColor: '#f8fafc',
                        borderWidth: 1.5,
                        pointRadius: 9,
                        pointStyle: 'triangle',
                        rotation: 180,
                        z: 99,
                        order: 2
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        labels: {
                            color: '#f8fafc',
                            font: { family: 'Outfit', size: 12 }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                if (context.dataset.type === 'scatter') {
                                    return `${context.dataset.label}: $${context.raw.y.toFixed(2)}`;
                                }
                                return `Price: $${context.parsed.y.toFixed(2)}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8', font: { family: 'Outfit' } }
                    },
                    y: {
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8', font: { family: 'Outfit' } }
                    }
                }
            }
        });
    }
}

// ─── ADMIN CONTROL FORM SUBMISSIONS ───
async function toggleBotState() {
    const btn = document.getElementById('btn-toggle-bot');
    const running = btn.classList.contains('btn-danger'); // if red, it's currently running
    const action = running ? 'stop' : 'start';

    try {
        const response = await fetch('/api/bot/control', {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify({ action })
        });

        const result = await response.json();
        if (response.ok) {
            showToast(result.message, 'success');
            fetchStatus();
        } else {
            showToast(result.detail || 'Control command failed', 'error');
        }
    } catch (err) {
        showToast('Server unreachable.', 'error');
    }
}

async function handleConfigSubmit(event) {
    event.preventDefault();

    const symbolsStr = document.getElementById('cfg-symbols').value;
    const symbols = symbolsStr.split(',')
        .map(s => s.trim())
        .filter(s => s.length > 0);

    const timeframe = document.getElementById('cfg-timeframe').value.trim();
    const poll_seconds = parseInt(document.getElementById('cfg-poll').value);
    const window_size = parseInt(document.getElementById('cfg-window').value);
    const threshold = parseFloat(document.getElementById('cfg-threshold').value);
    const mock_mode = document.getElementById('cfg-mock').value === 'true';

    try {
        const response = await fetch('/api/bot/config', {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify({ symbols, timeframe, poll_seconds, window_size, threshold, mock_mode })
        });

        const result = await response.json();
        if (response.ok) {
            showToast('Parameters reloaded successfully!', 'success');
            fetchStatus();
        } else {
            showToast(result.detail || 'Config change rejected', 'error');
        }
    } catch (err) {
        showToast('Communication failed.', 'error');
    }
}

// ─── PATTERN LIBRARY ACTIONS ───
async function fetchPatterns() {
    try {
        const response = await fetch('/api/patterns', { headers: getHeaders() });
        const data = await response.json();

        const patternsCountEl = document.getElementById('stat-patterns-count');
        if (patternsCountEl) {
            patternsCountEl.textContent = `${data.length} Stored`;
        }

        const listBadge = document.getElementById('patterns-total-badge');
        if (listBadge) listBadge.textContent = `${data.length} total`;

        renderPatternsList(data);
    } catch (err) {
        console.error('Error fetching patterns:', err);
    }
}

// Render dynamic pattern list inside registered library
function renderPatternsList(patterns) {
    const container = document.getElementById('patterns-container');
    if (!container) return;

    if (patterns.length === 0) {
        container.innerHTML = `
            <div class="empty-state" style="grid-column: span 2;">
                <i class="fa-solid fa-folder-open"></i>
                <p>No waveform patterns registered. Add one using the Admin override console.</p>
            </div>`;
        return;
    }

    container.innerHTML = patterns.map(p => {
        const badgeColor = p.signal === 'BUY' ? 'badge-success' : 'badge-error';
        const deleteButton = (currentUser && currentUser.role === 'admin')
            ? `<button class="btn-delete-pattern" title="Delete shape" onclick="handleDeletePattern('${p.name}')">
                   <i class="fa-solid fa-trash-can"></i>
                </button>`
            : '';

        // Generate a visual SVG path curve based on min-max normalized values
        const svgPath = generateSVGPathForPattern(p.pattern_data);

        return `
            <div class="pattern-card">
                <div class="pattern-card-header">
                    <h4>${p.name}</h4>
                    <span class="badge ${badgeColor}">${p.signal}</span>
                </div>
                
                <!-- Custom micro visualizer -->
                <div class="pattern-visual-box">
                    <svg class="pattern-curve-svg" viewBox="0 0 100 40">
                        <path d="${svgPath}" fill="none" stroke="${p.signal === 'BUY' ? '#10b981' : '#ef4444'}" stroke-width="2.5" stroke-linecap="round" />
                    </svg>
                </div>
                
                <div class="pattern-card-footer">
                    <span class="pattern-values">Points: [${p.pattern_data.join(', ')}]</span>
                    ${deleteButton}
                </div>
            </div>
        `;
    }).join('');
}

// Meticulous SVG path generation based on pattern point values
function generateSVGPathForPattern(points) {
    if (!points || points.length === 0) return '';

    const count = points.length;
    const width = 100;
    const height = 40;

    const stepX = width / (count - 1);

    // In SVG coordinates, y=0 is top, y=max is bottom.
    // Our pattern points are normalized (0 to 1), where 1.0 is highest and 0.0 is lowest.
    // We map 1.0 -> y=5 (top padding) and 0.0 -> y=35 (bottom padding)
    const coordinates = points.map((val, idx) => {
        const x = idx * stepX;
        const y = 35 - (val * 30); // 30px scaling span, 5px padding
        return `${x.toFixed(1)},${y.toFixed(1)}`;
    });

    return 'M ' + coordinates.join(' L ');
}

async function handleDeletePattern(name) {
    if (!confirm(`Are you sure you want to delete pattern shape '${name}'?`)) return;

    try {
        const response = await fetch(`/api/patterns/${encodeURIComponent(name)}`, {
            method: 'DELETE',
            headers: getHeaders()
        });

        const result = await response.json();
        if (response.ok) {
            showToast(result.message, 'success');
            fetchPatterns();
            fetchStatus();
        } else {
            showToast(result.detail || 'Delete rejected', 'error');
        }
    } catch (err) {
        showToast('Communication failed.', 'error');
    }
}

async function handleCreatePatternSubmit(event) {
    event.preventDefault();
    const errorBanner = document.getElementById('pattern-error');
    errorBanner.classList.add('hidden');

    const name = document.getElementById('pat-name').value.trim();
    const signal = document.getElementById('pat-signal').value;
    const dataStr = document.getElementById('pat-data').value;

    // Parse point floats
    const pattern_data = dataStr.split(',')
        .map(x => x.trim())
        .filter(x => x.length > 0)
        .map(x => {
            const parsed = parseFloat(x);
            if (isNaN(parsed) || parsed < 0 || parsed > 1) {
                return null;
            }
            return parsed;
        });

    if (pattern_data.includes(null)) {
        errorBanner.classList.remove('hidden');
        document.getElementById('pattern-error-text').textContent = 'Values must be valid numbers between 0.0 and 1.0';
        return;
    }

    try {
        const response = await fetch('/api/patterns', {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify({ name, pattern_data, signal })
        });

        const result = await response.json();
        if (response.ok) {
            showToast(result.message, 'success');
            document.getElementById('create-pattern-form').reset();
            fetchPatterns();
            fetchStatus();
        } else {
            errorBanner.classList.remove('hidden');
            document.getElementById('pattern-error-text').textContent = result.detail || 'Failed to add pattern.';
        }
    } catch (err) {
        showToast('Network error.', 'error');
    }
}

// ─── SQLITE TRANSACTION LOGS VIEW ───
async function fetchLogs() {
    const tbody = document.getElementById('logs-tbody');
    if (!tbody) return;

    try {
        const response = await fetch('/api/bot/logs?limit=40', { headers: getHeaders() });
        if (!response.ok) return;

        const logs = await response.json();

        if (logs.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="7" class="text-center" style="color: var(--text-dark); padding: 30px;">
                        No database transaction archives exist. Let the bot execute!
                    </td>
                </tr>`;
            return;
        }

        tbody.innerHTML = logs.map(l => {
            let badge = '';
            if (l.action === 'BUY') badge = '<span class="badge badge-success">BUY</span>';
            else if (l.action === 'SELL') badge = '<span class="badge badge-error">SELL</span>';
            else badge = '<span class="badge badge-dark">NONE</span>';

            const pat = l.matched_pattern ? l.matched_pattern : '<span style="color: var(--text-dark)">-</span>';
            const mode = l.status === 'LIVE'
                ? '<span class="badge badge-info">LIVE</span>'
                : '<span class="badge badge-purple">MOCK</span>';

            return `
                <tr>
                    <td>#${l.id}</td>
                    <td>${l.timestamp}</td>
                    <td>${l.symbol}</td>
                    <td>$${l.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                    <td>${pat}</td>
                    <td>${badge}</td>
                    <td>${mode}</td>
                </tr>
            `;
        }).join('');
    } catch (err) {
        console.error('Error fetching logs:', err);
    }
}

// ─── UTILITY: GLASS DYNAMIC TOAST ───
function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    const text = document.getElementById('toast-text');
    const icon = document.getElementById('toast-icon');

    text.textContent = message;

    if (type === 'success') {
        icon.className = 'fa-solid fa-circle-check';
        icon.style.color = 'var(--color-buy)';
        toast.style.borderColor = 'var(--color-buy-bg)';
    } else if (type === 'error') {
        icon.className = 'fa-solid fa-triangle-exclamation';
        icon.style.color = 'var(--color-sell)';
        toast.style.borderColor = 'var(--color-sell-bg)';
    } else {
        icon.className = 'fa-solid fa-circle-info';
        icon.style.color = 'var(--purple)';
        toast.style.borderColor = 'var(--purple-glow)';
    }

    toast.classList.remove('hidden');

    // Slide out after 3.5 seconds
    setTimeout(() => {
        toast.classList.add('hidden');
    }, 3500);
}
