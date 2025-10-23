// Power Waste Tracker - Interactive JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Animate counters
    animateCounters();
    
    // Initialize charts
    initializeCharts();
    
    // Setup form validations
    setupFormValidations();
    
    // Setup real-time updates
    setupRealTimeUpdates();
    
    // Setup notifications
    setupNotifications();

    // Theme toggle
    initializeThemeToggle();

    // AI Chat widget
    initializeAIChat();
});

// Animate counter numbers
function animateCounters() {
    const counters = document.querySelectorAll('.counter');
    
    counters.forEach(counter => {
        const target = parseInt(counter.getAttribute('data-target'));
        const duration = 2000; // 2 seconds
        const increment = target / (duration / 16); // 60fps
        let current = 0;
        
        const timer = setInterval(() => {
            current += increment;
            if (current >= target) {
                current = target;
                clearInterval(timer);
            }
            counter.textContent = Math.floor(current).toLocaleString();
        }, 16);
    });
}

// Initialize Chart.js charts
function initializeCharts() {
    // Consumption Chart
    const consumptionCtx = document.getElementById('consumptionChart');
    if (consumptionCtx) {
        const consumptionChart = new Chart(consumptionCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Consumption (kWh)',
                    data: [],
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Consumption (kWh)'
                        }
                    }
                }
            }
        });
    }

    // Device Breakdown Chart
    const deviceCtx = document.getElementById('deviceChart');
    if (deviceCtx) {
        const deviceChart = new Chart(deviceCtx, {
            type: 'doughnut',
            data: {
                labels: ['Air Conditioner', 'Refrigerator', 'Lighting', 'Electronics', 'Other'],
                datasets: [{
                    data: [30, 25, 20, 15, 10],
                    backgroundColor: [
                        '#667eea',
                        '#764ba2',
                        '#11998e',
                        '#38ef7d',
                        '#f093fb'
                    ],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                    }
                }
            }
        });
    }

    // Waste Detection Chart
    const wasteCtx = document.getElementById('wasteChart');
    if (wasteCtx) {
        const wasteChart = new Chart(wasteCtx, {
            type: 'bar',
            data: {
                labels: ['Low', 'Medium', 'High', 'Critical'],
                datasets: [{
                    label: 'Waste Incidents',
                    data: [5, 3, 2, 1],
                    backgroundColor: [
                        '#38ef7d',
                        '#f093fb',
                        '#f5576c',
                        '#dc3545'
                    ],
                    borderRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Number of Incidents'
                        }
                    }
                }
            }
        });
    }
}

// Setup form validations
function setupFormValidations() {
    const forms = document.querySelectorAll('.needs-validation');
    
    forms.forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });

    // Real-time validation for consumption form
    const consumptionForm = document.getElementById('consumptionForm');
    if (consumptionForm) {
        const consumptionInput = consumptionForm.querySelector('input[name="consumption"]');
        const costInput = consumptionForm.querySelector('input[name="cost_per_unit"]');
        
        if (consumptionInput && costInput) {
            consumptionInput.addEventListener('input', function() {
                const consumption = parseFloat(this.value) || 0;
                const costPerUnit = parseFloat(costInput.value) || 0;
                const totalCost = consumption * costPerUnit;
                
                // Update total cost display
                const totalCostDisplay = document.getElementById('totalCostDisplay');
                if (totalCostDisplay) {
                    totalCostDisplay.textContent = `$${totalCost.toFixed(2)}`;
                }
            });
        }
    }
}

// Setup real-time updates
function setupRealTimeUpdates() {
    // Update dashboard metrics every 30 seconds
    setInterval(() => {
        fetch('/api/dashboard-metrics/')
            .then(response => response.json())
            .then(data => {
                updateDashboardMetrics(data);
            })
            .catch(error => {
                console.log('Error fetching metrics:', error);
            });
    }, 30000);

    // Update waste detection alerts
    setInterval(() => {
        fetch('/api/waste-alerts/')
            .then(response => response.json())
            .then(data => {
                updateWasteAlerts(data);
            })
            .catch(error => {
                console.log('Error fetching alerts:', error);
            });
    }, 60000);
}

// Update dashboard metrics
function updateDashboardMetrics(data) {
    const elements = {
        totalConsumption: document.getElementById('totalConsumption'),
        totalCost: document.getElementById('totalCost'),
        avgDaily: document.getElementById('avgDaily'),
        wasteDetected: document.getElementById('wasteDetected')
    };

    Object.keys(elements).forEach(key => {
        if (elements[key] && data[key] !== undefined) {
            elements[key].textContent = data[key];
        }
    });
}

// Update waste alerts
function updateWasteAlerts(data) {
    const alertsContainer = document.getElementById('wasteAlerts');
    if (alertsContainer && data.alerts) {
        alertsContainer.innerHTML = '';
        
        data.alerts.forEach(alert => {
            const alertElement = createAlertElement(alert);
            alertsContainer.appendChild(alertElement);
        });
    }
}

// Create alert element
function createAlertElement(alert) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${getAlertClass(alert.severity)} alert-dismissible fade show`;
    
    alertDiv.innerHTML = `
        <div class="d-flex justify-content-between align-items-start">
            <div>
                <h6 class="alert-heading mb-1">${alert.waste_type}</h6>
                <p class="mb-1">${alert.device_type} - ${alert.waste_amount} kWh waste</p>
                <small class="text-muted">${new Date(alert.detected_at).toLocaleString()}</small>
            </div>
            <span class="badge bg-${getAlertClass(alert.severity)}">${alert.severity}</span>
        </div>
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    return alertDiv;
}

// Get alert class based on severity
function getAlertClass(severity) {
    const severityMap = {
        'low': 'info',
        'medium': 'warning',
        'high': 'danger',
        'critical': 'danger'
    };
    return severityMap[severity] || 'info';
}

// Setup notifications
function setupNotifications() {
    // Request notification permission
    if ('Notification' in window) {
        Notification.requestPermission();
    }

    // Show notification for new waste detection
    window.addEventListener('wasteDetected', function(event) {
        showNotification('Waste Detected', `New waste pattern detected: ${event.detail.wasteType}`);
    });

    // Show notification for goal achievement
    window.addEventListener('goalAchieved', function(event) {
        showNotification('Goal Achieved!', `Congratulations! You've achieved your ${event.detail.goalType} goal.`);
    });
}

// Theme management
function initializeThemeToggle() {
    const toggle = document.getElementById('themeToggle');
    if (!toggle) return;
    const root = document.documentElement;
    const stored = localStorage.getItem('theme');
    if (stored) {
        root.setAttribute('data-theme', stored);
        updateThemeIcon(toggle, stored);
    }
    toggle.addEventListener('click', function() {
        const current = root.getAttribute('data-theme') || 'light';
        const next = current === 'light' ? 'dark' : 'light';
        root.setAttribute('data-theme', next);
        localStorage.setItem('theme', next);
        updateThemeIcon(toggle, next);
    });
}

function updateThemeIcon(btn, theme) {
    btn.innerHTML = theme === 'dark' ? '<i class="fas fa-sun"></i>' : '<i class="fas fa-moon"></i>';
}

// AI Chat
function initializeAIChat() {
    const widget = document.getElementById('aiChatWidget');
    if (!widget) return;
    const body = document.getElementById('aiChatBody');
    const messages = document.getElementById('aiChatMessages');
    const input = document.getElementById('aiChatInput');
    const send = document.getElementById('aiChatSend');
    const minBtn = document.getElementById('aiChatMin');
    const closeBtn = document.getElementById('aiChatClose');
    const typing = document.getElementById('aiTyping');
    const suggestBtns = Array.from(document.querySelectorAll('.ai-suggest'));

    // Seed welcome
    if (!getPersisted('ai_welcomed')) {
        addBotMsg(messages, "Hi! I analyze your energy data to spot waste and suggest savings. Ask me about night spikes, device hotspots, or CO₂ impact.");
        setPersisted('ai_welcomed', '1');
    } else {
        // restore history
        const hist = JSON.parse(localStorage.getItem('ai_history') || '[]');
        hist.forEach(m => addMsgRich(messages, m.text, m.who, m.time));
        messages.scrollTop = messages.scrollHeight;
    }

    minBtn?.addEventListener('click', () => {
        const hidden = body.style.display === 'none';
        body.style.display = hidden ? 'flex' : 'none';
        setPersisted('ai_minimized', hidden ? '0' : '1');
    });
    closeBtn?.addEventListener('click', () => {
        widget.style.display = 'none';
        setPersisted('ai_closed', '1');
    });
    // Apply minimize state
    if (getPersisted('ai_minimized') === '1') body.style.display = 'none';
    if (getPersisted('ai_closed') === '1') widget.style.display = 'none';

    // Suggestion buttons behavior: if not logged in (no input), go to login
    suggestBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const text = btn.getAttribute('data-text') || '';
            if (input) {
                input.value = text;
                input.focus();
            } else {
                window.location.href = '/login/?next=' + encodeURIComponent(window.location.pathname);
            }
        });
    });

    // If user not authenticated, input/send may be missing. Stop here.
    if (!input || !send) return;

    const submit = () => {
        const text = (input.value || '').trim();
        if (!text) return;
        addUserMsg(messages, text);
        input.value = '';
        showTyping(typing, true);
        const history = JSON.parse(localStorage.getItem('ai_history') || '[]');
        fetch('/api/chat/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCSRFToken() },
            body: JSON.stringify({ message: text, history: history.slice(-8) })
        })
        .then(r => r.json())
        .then(data => {
            showTyping(typing, false);
            if (data.error) throw new Error(data.error);
            const tips = data.tips || [];
            tips.forEach(t => addBotMsg(messages, t));
            messages.scrollTop = messages.scrollHeight;
        })
        .catch(err => {
            showTyping(typing, false);
            addBotMsg(messages, 'Sorry, I ran into an error: ' + err.message)
        });
    };

    send.addEventListener('click', submit);
    input.addEventListener('keydown', e => {
        if (e.key === 'Enter') submit();
    });
}

function addUserMsg(container, text) { addMsg(container, text, 'user'); }
function addBotMsg(container, text) { addMsg(container, text, 'bot'); }
function addMsg(container, text, who) {
    const time = new Date().toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'});
    addMsgRich(container, text, who, time);
    const hist = JSON.parse(localStorage.getItem('ai_history') || '[]');
    hist.push({ who, text, time });
    localStorage.setItem('ai_history', JSON.stringify(hist.slice(-50)));
}

function addMsgRich(container, text, who, time) {
    const row = document.createElement('div');
    row.className = 'ai-row ' + who;
    const avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.innerHTML = who === 'bot' ? '<i class="fas fa-robot"></i>' : '<i class="fas fa-user"></i>';
    const bubble = document.createElement('div');
    bubble.className = 'ai-bubble';
    bubble.textContent = text;
    const timeEl = document.createElement('div');
    timeEl.className = 'ai-time';
    timeEl.textContent = time || '';
    const content = document.createElement('div');
    content.appendChild(bubble);
    content.appendChild(timeEl);
    if (who === 'bot') {
        row.appendChild(avatar);
        row.appendChild(content);
    } else {
        row.appendChild(content);
        row.appendChild(avatar);
    }
    container.appendChild(row);
}

function showTyping(el, on) { if (el) el.style.display = on ? 'block' : 'none'; }

function getPersisted(k){ return localStorage.getItem(k) || ''; }
function setPersisted(k,v){ localStorage.setItem(k,v); }

function getCSRFToken() {
    const match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? match[1] : '';
}

// Show browser notification
function showNotification(title, body) {
    if ('Notification' in window && Notification.permission === 'granted') {
        new Notification(title, {
            body: body,
            icon: '/static/favicon.ico'
        });
    }
}

// Utility functions
function formatNumber(num) {
    return new Intl.NumberFormat().format(num);
}

function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

function formatDate(date) {
    return new Intl.DateTimeFormat('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    }).format(new Date(date));
}

// Export functions for global use
window.PowerWasteTracker = {
    formatNumber,
    formatCurrency,
    formatDate,
    showNotification
};

// Handle CSV file upload preview
function handleCSVUpload(event) {
    const file = event.target.files[0];
    if (file && file.type === 'text/csv') {
        const reader = new FileReader();
        reader.onload = function(e) {
            const csv = e.target.result;
            const lines = csv.split('\n');
            const preview = document.getElementById('csvPreview');
            
            if (preview) {
                preview.innerHTML = `
                    <div class="alert alert-info">
                        <h6>CSV Preview (First 5 rows):</h6>
                        <pre class="mb-0">${lines.slice(0, 5).join('\n')}</pre>
                    </div>
                `;
            }
        };
        reader.readAsText(file);
    }
}

// Add event listener for CSV upload
document.addEventListener('DOMContentLoaded', function() {
    const csvInput = document.querySelector('input[type="file"][accept*="csv"]');
    if (csvInput) {
        csvInput.addEventListener('change', handleCSVUpload);
    }
});

// Smooth scrolling for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Add loading states to forms
document.querySelectorAll('form').forEach(form => {
    form.addEventListener('submit', function() {
        const submitBtn = this.querySelector('button[type="submit"]');
        if (submitBtn) {
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing...';
            submitBtn.disabled = true;
        }
    });
});

// Auto-refresh charts when data changes
function refreshCharts() {
    // Trigger chart refresh
    Chart.helpers.each(Chart.instances, function(chart) {
        chart.update();
    });
}

// Export refresh function
window.refreshCharts = refreshCharts;
