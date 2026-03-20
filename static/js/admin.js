// Admin Dashboard JavaScript

document.addEventListener('DOMContentLoaded', function() {
    initializeAdminUI();
    initializeCharts();
    initializeAutoRefresh();
});

function initializeAdminUI() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Add confirm dialogs
    const deleteButtons = document.querySelectorAll('button[onclick*="confirm"]');
    deleteButtons.forEach(btn => {
        btn.addEventListener('click', function(e) {
            if (!confirm(this.getAttribute('onclick').match(/'([^']+)'/)[1])) {
                e.preventDefault();
            }
        });
    });

    // Initialize form validations
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            validateAdminForm(e);
        });
    });
}

function initializeCharts() {
    // Initialize Chart.js charts if they exist
    const trafficChart = document.getElementById('trafficChart');
    if (trafficChart) {
        loadTrafficChart();
    }

    const registrationChart = document.getElementById('registrationChart');
    if (registrationChart) {
        loadRegistrationChart();
    }

    const phishingChart = document.getElementById('phishingChart');
    if (phishingChart) {
        loadPhishingChart();
    }
}

function loadTrafficChart() {
    fetch('/api/traffic-data')
        .then(response => response.json())
        .then(data => {
            const labels = data.map(d => d.time);
            const requests = data.map(d => d.requests);

            const ctx = document.getElementById('trafficChart').getContext('2d');
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Requests per Minute',
                        data: requests,
                        borderColor: '#6B7F3E',
                        backgroundColor: 'rgba(107, 127, 62, 0.1)',
                        tension: 0.4,
                        fill: true,
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            position: 'top'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                stepSize: 5
                            }
                        }
                    }
                }
            });
        })
        .catch(err => console.error('Error loading traffic data:', err));
}

function loadRegistrationChart() {
    fetch('/api/ddos-stats')
        .then(response => response.json())
        .then(data => {
            const ctx = document.getElementById('registrationChart').getContext('2d');
            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: ['Normal Requests', 'Flagged Attacks'],
                    datasets: [{
                        data: [
                            data.total_requests_24h - data.flagged_attacks_24h,
                            data.flagged_attacks_24h
                        ],
                        backgroundColor: [
                            '#6B7F3E',
                            '#A72703'
                        ],
                        borderColor: '#FFFFFF',
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        }
                    }
                }
            });
        })
        .catch(err => console.error('Error loading DDoS stats:', err));
}

function loadPhishingChart() {
    fetch('/api/phishing-stats')
        .then(response => response.json())
        .then(data => {
            const ctx = document.getElementById('phishingChart').getContext('2d');
            new Chart(ctx, {
                type: 'pie',
                data: {
                    labels: ['Safe URLs', 'Suspicious URLs'],
                    datasets: [{
                        data: [data.safe, data.suspicious],
                        backgroundColor: [
                            '#16A34A',
                            '#A72703'
                        ],
                        borderColor: '#FFFFFF',
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        }
                    }
                }
            });
        })
        .catch(err => console.error('Error loading phishing stats:', err));
}

function initializeAutoRefresh() {
    // Refresh traffic data every 30 seconds
    setInterval(() => {
        const trafficChart = document.getElementById('trafficChart');
        if (trafficChart) {
            location.reload();
        }
    }, 30000);
}

function validateAdminForm(e) {
    const form = e.target;
    const inputs = form.querySelectorAll('input[required], textarea[required]');
    let isValid = true;

    inputs.forEach(input => {
        if (!input.value.trim()) {
            isValid = false;
            input.classList.add('is-invalid');
        } else {
            input.classList.remove('is-invalid');
        }
    });

    if (!isValid) {
        e.preventDefault();
        showAdminNotification('Please fill in all required fields', 'warning');
    }
}

function showAdminNotification(message, type = 'info') {
    const alertHtml = `
        <div class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    const container = document.querySelector('.alerts-container') || document.body;
    const tempDiv = document.createElement('div');
    tempDiv.innerHTML = alertHtml;
    container.insertBefore(tempDiv.firstElementChild, container.firstChild);

    const alert = container.querySelector('.alert:first-child');
    setTimeout(() => {
        const bsAlert = new bootstrap.Alert(alert);
        bsAlert.close();
    }, 4000);
}

// Sidebar toggle for mobile
function toggleSidebar() {
    const sidebar = document.querySelector('.sidebar-admin');
    sidebar.classList.toggle('show');
}

// Export function for tables (if needed)
function exportTableToCSV(filename) {
    const csv = [];
    const rows = document.querySelectorAll('table tr');

    for (let i = 0; i < rows.length; i++) {
        const row = [], cols = rows[i].querySelectorAll('td, th');

        for (let j = 0; j < cols.length; j++) {
            row.push(cols[j].innerText);
        }

        csv.push(row.join(','));
    }

    downloadCSV(csv.join('\n'), filename);
}

function downloadCSV(csv, filename) {
    const csvFile = new Blob([csv], { type: 'text/csv' });
    const downloadLink = document.createElement('a');
    downloadLink.href = URL.createObjectURL(csvFile);
    downloadLink.download = filename;
    document.body.appendChild(downloadLink);
    downloadLink.click();
    document.body.removeChild(downloadLink);
}
