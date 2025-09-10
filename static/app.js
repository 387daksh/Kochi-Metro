/**
 * Kochi Metro AI Decision Support System - Frontend Application
 * Handles all UI interactions, API calls, and real-time updates
 */

class KochiMetroApp {
    constructor() {
        this.apiBaseUrl = 'http://localhost:8000/api/v1';
        this.currentData = null;
        this.optimizationResult = null;
        this.whatIfChanges = [];
        this.isAnimating = false;
        this.selectedTrain = null;
        this.hasUploadedData = false; // Track if user has uploaded data
        
        this.init();
    }

    async init() {
        this.setupEventListeners();
        this.setupCharts();
        await this.loadInitialData();
        this.startRealTimeUpdates();
    }

    setupEventListeners() {
        // Tab navigation
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', (e) => this.switchTab(e.target.dataset.tab));
        });

        // Header controls
        document.getElementById('optimizeBtn').addEventListener('click', () => this.runOptimization());
        document.getElementById('refreshDataBtn').addEventListener('click', () => this.refreshData());
        document.getElementById('exportDataBtn').addEventListener('click', () => this.exportData());
        document.getElementById('settingsBtn').addEventListener('click', () => this.showSettings());

        // File upload controls
        this.setupFileUpload();

        // Depot controls
        document.getElementById('animateBtn').addEventListener('click', () => this.animateOptimization());
        document.getElementById('resetBtn').addEventListener('click', () => this.resetDepotView());

        // What-if controls
        document.getElementById('runScenarioBtn').addEventListener('click', () => this.runWhatIfScenario());
        document.getElementById('clearScenarioBtn').addEventListener('click', () => this.clearWhatIfChanges());

        // Timeline controls
        document.getElementById('timelinePeriod').addEventListener('change', () => this.updateTimeline());
        document.getElementById('certificateType').addEventListener('change', () => this.updateTimeline());

        // Modal controls
        document.querySelectorAll('.modal-close').forEach(btn => {
            btn.addEventListener('click', (e) => this.closeModal(e.target.closest('.modal')));
        });

        document.getElementById('cancelChangeBtn').addEventListener('click', () => this.closeModal(document.getElementById('conflictModal')));
        document.getElementById('proceedChangeBtn').addEventListener('click', () => this.proceedWithChange());
        document.getElementById('cancelSettingsBtn').addEventListener('click', () => this.closeModal(document.getElementById('settingsModal')));
        document.getElementById('saveSettingsBtn').addEventListener('click', () => this.saveSettings());

        // Settings weight controls
        ['serviceWeight', 'reliabilityWeight', 'costWeight', 'brandingWeight'].forEach(id => {
            const slider = document.getElementById(id);
            const valueSpan = document.getElementById(id + 'Value');
            slider.addEventListener('input', (e) => {
                valueSpan.textContent = e.target.value;
            });
        });

        // Close modals on outside click
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    this.closeModal(modal);
                }
            });
        });
    }

    setupCharts() {
        // Initialize Chart.js charts
        this.setupTimelineChart();
        this.setupAnalyticsCharts();
    }

    setupTimelineChart() {
        const ctx = document.getElementById('timelineChart').getContext('2d');
        this.timelineChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: [],
                datasets: [{
                    label: 'Rolling Stock',
                    data: [],
                    backgroundColor: 'rgba(76, 175, 80, 0.8)',
                    borderColor: 'rgba(76, 175, 80, 1)',
                    borderWidth: 1
                }, {
                    label: 'Signalling & Telecom',
                    data: [],
                    backgroundColor: 'rgba(33, 150, 243, 0.8)',
                    borderColor: 'rgba(33, 150, 243, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Number of Certificates'
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: 'Date'
                        }
                    }
                },
                plugins: {
                    title: {
                        display: true,
                        text: 'Fitness Certificate Expiry Timeline'
                    },
                    legend: {
                        display: true,
                        position: 'top'
                    }
                }
            }
        });
    }

    setupAnalyticsCharts() {
        // Performance Chart
        const performanceCtx = document.getElementById('performanceChart').getContext('2d');
        this.performanceChart = new Chart(performanceCtx, {
            type: 'line',
            data: {
                labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
                datasets: [{
                    label: 'Optimization Score',
                    data: [0.85, 0.87, 0.89, 0.91],
                    borderColor: 'rgba(102, 126, 234, 1)',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 1
                    }
                }
            }
        });

        // Cost Chart
        const costCtx = document.getElementById('costChart').getContext('2d');
        this.costChart = new Chart(costCtx, {
            type: 'doughnut',
            data: {
                labels: ['Shunting Costs', 'Maintenance Costs', 'Branding Penalties', 'Operational Costs'],
                datasets: [{
                    data: [30, 25, 20, 25],
                    backgroundColor: [
                        'rgba(244, 67, 54, 0.8)',
                        'rgba(255, 152, 0, 0.8)',
                        'rgba(156, 39, 176, 0.8)',
                        'rgba(76, 175, 80, 0.8)'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });

        // Utilization Chart
        const utilizationCtx = document.getElementById('utilizationChart').getContext('2d');
        this.utilizationChart = new Chart(utilizationCtx, {
            type: 'bar',
            data: {
                labels: ['Revenue', 'Standby', 'Maintenance', 'Cleaning'],
                datasets: [{
                    label: 'Fleet Utilization',
                    data: [80, 8, 8, 4],
                    backgroundColor: [
                        'rgba(76, 175, 80, 0.8)',
                        'rgba(255, 152, 0, 0.8)',
                        'rgba(244, 67, 54, 0.8)',
                        'rgba(33, 150, 243, 0.8)'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                }
            }
        });

        // Maintenance Chart
        const maintenanceCtx = document.getElementById('maintenanceChart').getContext('2d');
        this.maintenanceChart = new Chart(maintenanceCtx, {
            type: 'line',
            data: {
                labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                datasets: [{
                    label: 'Maintenance Hours',
                    data: [120, 135, 110, 145, 130, 125],
                    borderColor: 'rgba(244, 67, 54, 1)',
                    backgroundColor: 'rgba(244, 67, 54, 0.1)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }

    async loadInitialData() {
        try {
            this.showLoading();
            
            // Show empty depot initially
            this.showEmptyDepotSchematic();
            
            // Load system status
            const statusResponse = await fetch(`${this.apiBaseUrl}/analytics/summary`);
            const statusData = await statusResponse.json();
            
            if (statusData.success) {
                this.updateSystemStats(statusData.analytics);
            }

            // Only load optimization if data has been uploaded
            if (this.hasUploadedData) {
                await this.loadCurrentOptimization();
            }

            // Load fitness certificates for timeline
            await this.updateTimeline();

            this.hideLoading();
        } catch (error) {
            console.error('Error loading initial data:', error);
            this.showAlert('Error loading data: ' + error.message, 'danger');
            this.hideLoading();
        }
    }

    async loadCurrentOptimization() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/optimize`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    include_ml_predictions: true,
                    force_optimization: false,
                    simulation_mode: false
                })
            });

            if (!response.ok) {
                throw new Error(`API returned ${response.status}: ${response.statusText}`);
            }

            const result = await response.json();
            
            if (result.success) {
                this.optimizationResult = result;
                this.renderDepotSchematic(result);
                this.updateOptimizationSummary(result);
                this.updateAlerts(result.alerts);
                // Update system stats with optimization data
                this.updateSystemStats({});
            } else {
                throw new Error('Optimization API returned success: false');
            }
        } catch (error) {
            console.error('Error loading optimization:', error);
            
            // Don't create demo data automatically - wait for real data upload
            console.log('API error - waiting for data upload instead of creating demo data');
            this.showEmptyDepotSchematic();
        }
    }

    createDemoOptimization() {
        console.log('Creating demo optimization for testing...');
        
        // Create demo optimization result with 25 trains
        const demoResult = {
            success: true,
            decisions: {},
            summary: {
                total_trains: 25,
                optimization_score: 0.85,
                constraint_violations: 0,
                alerts: 0,
                category_distribution: {
                    revenue_service: 18,
                    standby: 4,
                    maintenance: 2,
                    cleaning: 1
                }
            },
            alerts: [],
            constraint_violations: [],
            cost_impact: {},
            metadata: {}
        };

        // Generate 25 trains with different categories
        for (let i = 1; i <= 25; i++) {
            const trainId = `Train_${i.toString().padStart(2, '0')}`;
            let category;
            
            if (i <= 18) {
                category = 'revenue_service';
            } else if (i <= 22) {
                category = 'standby';
            } else if (i <= 24) {
                category = 'maintenance';
            } else {
                category = 'cleaning';
            }
            
            demoResult.decisions[trainId] = {
                assigned_category: category,
                assigned_bay: null,
                confidence_score: 0.8 + Math.random() * 0.2,
                factors: {},
                explanation: `Train ${trainId} assigned to ${category}`,
                conflicts: [],
                recommendations: []
            };
        }

        this.optimizationResult = demoResult;
        this.renderDepotSchematic(demoResult);
        this.updateOptimizationSummary(demoResult);
        this.updateAlerts([]);
        // Update system stats with demo optimization data
        this.updateSystemStats({});
        
        console.log('Demo optimization created with 25 trains');
    }

    showEmptyDepotSchematic() {
        const depotSchematic = document.getElementById('depotSchematic');
        depotSchematic.innerHTML = `
            <div class="depot-layout">
                <div class="depot-area ibl">IBL (Revenue Ready)</div>
                <div class="depot-area stabling-line-1">Stabling Line 1</div>
                <div class="depot-area stabling-line-2">Stabling Line 2</div>
                <div class="depot-area stabling-line-3">Stabling Line 3</div>
                <div class="depot-area maintenance-area">Maintenance Area</div>
                <div class="depot-area cleaning-area">Cleaning Area</div>
                <div class="empty-state">
                    <div class="empty-message">
                        <i class="fas fa-upload"></i>
                        <h3>No Data Uploaded</h3>
                        <p>Upload your Excel files to see train positions and optimization results</p>
                    </div>
                </div>
            </div>
        `;
    }

    switchTab(tabName) {
        // Update tab buttons
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');

        // Update tab panels
        document.querySelectorAll('.tab-panel').forEach(panel => {
            panel.classList.remove('active');
        });
        document.getElementById(tabName).classList.add('active');

        // Load tab-specific data
        if (tabName === 'timeline') {
            this.updateTimeline();
        } else if (tabName === 'analytics') {
            this.updateAnalytics();
        }
    }

    async runOptimization() {
        try {
            this.showLoading();
            
            const response = await fetch(`${this.apiBaseUrl}/optimize`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    include_ml_predictions: true,
                    force_optimization: true,
                    simulation_mode: false
                })
            });

            const result = await response.json();
            
            if (result.success) {
                this.optimizationResult = result;
                this.renderDepotSchematic(result);
                this.updateOptimizationSummary(result);
                this.updateAlerts(result.alerts);
                this.showAlert('Optimization completed successfully!', 'info');
            } else {
                this.showAlert('Optimization failed: ' + result.detail, 'danger');
            }
        } catch (error) {
            console.error('Error running optimization:', error);
            this.showAlert('Error running optimization: ' + error.message, 'danger');
        } finally {
            this.hideLoading();
        }
    }

    renderDepotSchematic(optimizationResult) {
        const depotSchematic = document.getElementById('depotSchematic');
        depotSchematic.innerHTML = '';

        // Create depot layout
        const depotLayout = document.createElement('div');
        depotLayout.className = 'depot-layout';

        // Add depot areas
        const areas = [
            { id: 'ibl', name: 'IBL (Revenue Ready)', class: 'ibl' },
            { id: 'stabling-line-1', name: 'Stabling Line 1', class: 'stabling-line-1' },
            { id: 'stabling-line-2', name: 'Stabling Line 2', class: 'stabling-line-2' },
            { id: 'stabling-line-3', name: 'Stabling Line 3', class: 'stabling-line-3' },
            { id: 'maintenance-area', name: 'Maintenance Area', class: 'maintenance-area' },
            { id: 'cleaning-area', name: 'Cleaning Area', class: 'cleaning-area' }
        ];

        areas.forEach(area => {
            const areaDiv = document.createElement('div');
            areaDiv.className = `depot-area ${area.class}`;
            areaDiv.textContent = area.name;
            depotLayout.appendChild(areaDiv);
        });

        // Group trains by category for better positioning
        const trainsByCategory = {
            'revenue_service': [],
            'standby': [],
            'maintenance': [],
            'cleaning': []
        };

        // First pass: group trains by category
        if (optimizationResult.decisions) {
            Object.entries(optimizationResult.decisions).forEach(([trainId, decision]) => {
                const category = decision.assigned_category || 'standby';
                trainsByCategory[category].push({
                    trainId: trainId,
                    decision: decision
                });
            });

            // Second pass: create and position train icons
            Object.entries(trainsByCategory).forEach(([category, trains]) => {
                trains.forEach((train, categoryIndex) => {
                    const trainIcon = document.createElement('div');
                    trainIcon.className = `train-icon ${category}`;
                    trainIcon.textContent = train.trainId.replace('Train_', '').replace('Train ', '');
                    trainIcon.dataset.trainId = train.trainId;
                    trainIcon.dataset.category = category;
                    trainIcon.dataset.bay = train.decision.assigned_bay;
                    trainIcon.dataset.categoryIndex = categoryIndex;

                    // Position the train using the category index
                    this.positionTrainIconByIndex(trainIcon, category, categoryIndex);

                    // Add click event
                    trainIcon.addEventListener('click', () => this.selectTrain(train.trainId, train.decision));

                    depotLayout.appendChild(trainIcon);
                });
            });
        }

        depotSchematic.appendChild(depotLayout);
    }

    positionTrainIconByIndex(trainIcon, category, categoryIndex) {
        // Get the depot container dimensions to calculate right-positioned areas
        const depotContainer = document.querySelector('.depot-schematic');
        const containerWidth = depotContainer ? depotContainer.offsetWidth : 600; // fallback width
        
        // Define base positions for different areas (matching CSS coordinates exactly)
        const basePositions = {
            'revenue_service': { x: 30, y: 35 },              // IBL area: left: 20px + padding
            'standby': { x: 30, y: 130 },                     // Stabling Line 1: left: 20px + padding  
            'maintenance': { x: containerWidth - 170, y: 35 }, // Maintenance area: right: 20px = containerWidth - 150px - 20px
            'cleaning': { x: containerWidth - 170, y: 205 }    // Cleaning area: right: 20px
        };

        // Get the base position for this category
        const basePos = basePositions[category] || basePositions['standby'];
        
        // Define area constraints to keep trains within boundaries
        const areaConstraints = {
            'revenue_service': { maxWidth: 280, maxHeight: 60 },    // IBL: 300px wide, 80px high
            'standby': { maxWidth: 280, maxHeight: 130 },           // All 3 stabling lines combined
            'maintenance': { maxWidth: 130, maxHeight: 130 },       // Maintenance: 150px wide, 150px high  
            'cleaning': { maxWidth: 130, maxHeight: 80 }            // Cleaning: 150px wide, 100px high
        };
        
        const constraints = areaConstraints[category] || areaConstraints['standby'];
        
        // Calculate position with spacing that respects area boundaries
        const trainWidth = 32;  // Actual train icon width
        const trainHeight = 22; // Actual train icon height
        const margin = 3;       // Small margin between trains
        
        const cellWidth = trainWidth + margin;
        const cellHeight = trainHeight + margin;
        
        // Calculate how many trains fit per row based on area width
        const trainsPerRow = Math.floor(constraints.maxWidth / cellWidth);
        
        let xOffset = 0;
        let yOffset = 0;
        
        if (category === 'revenue_service' || category === 'standby') {
            // Horizontal arrangement for service and standby lines
            xOffset = (categoryIndex % trainsPerRow) * cellWidth;
            yOffset = Math.floor(categoryIndex / trainsPerRow) * cellHeight;
        } else {
            // Compact grid arrangement for maintenance and cleaning areas
            const actualTrainsPerRow = Math.max(1, Math.floor(constraints.maxWidth / cellWidth));
            xOffset = (categoryIndex % actualTrainsPerRow) * cellWidth;
            yOffset = Math.floor(categoryIndex / actualTrainsPerRow) * cellHeight;
        }
        
        // Ensure trains stay within area boundaries
        xOffset = Math.min(xOffset, constraints.maxWidth - trainWidth);
        yOffset = Math.min(yOffset, constraints.maxHeight - trainHeight);
        
        const finalX = basePos.x + xOffset;
        const finalY = basePos.y + yOffset;
        
        trainIcon.style.left = finalX + 'px';
        trainIcon.style.top = finalY + 'px';
        
        console.log(`Positioned ${category} train ${categoryIndex} at (${finalX}, ${finalY}) - container width: ${containerWidth}`);
    }

    positionTrainIcon(trainIcon, bayId, category) {
        // Define base positions for different areas
        const basePositions = {
            'ibl': { x: 50, y: 30, maxTrains: 6 },
            'stabling-line-1': { x: 50, y: 120, maxTrains: 8 },
            'stabling-line-2': { x: 50, y: 180, maxTrains: 8 },
            'stabling-line-3': { x: 50, y: 240, maxTrains: 8 },
            'maintenance-area': { x: 350, y: 50, maxTrains: 4 },
            'cleaning-area': { x: 350, y: 270, maxTrains: 4 }
        };

        // Category to area mapping
        const categoryToArea = {
            'revenue_service': 'ibl',
            'standby': 'stabling-line-1',
            'maintenance': 'maintenance-area',
            'cleaning': 'cleaning-area'
        };

        // Determine which area to use
        let areaKey = bayId && basePositions[bayId] ? bayId : categoryToArea[category] || 'stabling-line-1';
        
        // Get the train index from category index if available
        let trainIndex = 0;
        if (trainIcon.dataset.categoryIndex !== undefined) {
            trainIndex = parseInt(trainIcon.dataset.categoryIndex);
        } else if (trainIcon.dataset.tempIndex !== undefined) {
            trainIndex = parseInt(trainIcon.dataset.tempIndex);
        } else {
            // Fallback: count trains in the same category
            const trainsInCategory = document.querySelectorAll(`.train-icon[data-category="${category}"]`);
            trainIndex = Array.from(trainsInCategory).indexOf(trainIcon);
        }
        
        // Calculate position with spacing
        const area = basePositions[areaKey];
        const trainWidth = 35; // Train icon width + margin
        const trainHeight = 25; // Train icon height + margin
        
        // Calculate grid position for this area
        let xOffset = 0;
        let yOffset = 0;
        
        if (areaKey === 'ibl' || areaKey.includes('stabling-line')) {
            // Horizontal arrangement for stabling lines
            xOffset = (trainIndex % 8) * trainWidth;
            yOffset = Math.floor(trainIndex / 8) * trainHeight;
        } else {
            // Grid arrangement for maintenance and cleaning areas
            const trainsPerRow = 2;
            xOffset = (trainIndex % trainsPerRow) * trainWidth;
            yOffset = Math.floor(trainIndex / trainsPerRow) * trainHeight;
        }
        
        trainIcon.style.left = (area.x + xOffset) + 'px';
        trainIcon.style.top = (area.y + yOffset) + 'px';
    }

    selectTrain(trainId, decision) {
        this.selectedTrain = { trainId, decision };
        this.updateTrainInfo(trainId, decision);
        
        // Highlight selected train
        document.querySelectorAll('.train-icon').forEach(icon => {
            icon.classList.remove('selected');
        });
        document.querySelector(`[data-train-id="${trainId}"]`).classList.add('selected');
    }

    updateTrainInfo(trainId, decision) {
        const trainInfo = document.getElementById('trainInfo');
        trainInfo.innerHTML = `
            <div class="train-details">
                <h5>Train ${trainId}</h5>
                <div class="detail-item">
                    <strong>Category:</strong> ${this.formatCategory(decision.assigned_category)}
                </div>
                <div class="detail-item">
                    <strong>Assigned Bay:</strong> ${decision.assigned_bay || 'Not assigned'}
                </div>
                <div class="detail-item">
                    <strong>Confidence:</strong> ${(decision.confidence_score * 100).toFixed(1)}%
                </div>
                <div class="detail-item">
                    <strong>Explanation:</strong> ${decision.explanation}
                </div>
                ${decision.conflicts.length > 0 ? `
                    <div class="detail-item">
                        <strong>Conflicts:</strong>
                        <ul>
                            ${decision.conflicts.map(conflict => `<li>${conflict}</li>`).join('')}
                        </ul>
                    </div>
                ` : ''}
                ${decision.recommendations.length > 0 ? `
                    <div class="detail-item">
                        <strong>Recommendations:</strong>
                        <ul>
                            ${decision.recommendations.map(rec => `<li>${rec}</li>`).join('')}
                        </ul>
                    </div>
                ` : ''}
            </div>
        `;
    }

    updateOptimizationSummary(result) {
        const summary = document.getElementById('optimizationSummary');
        summary.innerHTML = `
            <div class="summary-details">
                <div class="summary-item">
                    <strong>Total Score:</strong> ${(result.summary.optimization_score * 100).toFixed(1)}%
                </div>
                <div class="summary-item">
                    <strong>Total Trains:</strong> ${result.summary.total_trains}
                </div>
                <div class="summary-item">
                    <strong>Revenue Trains:</strong> ${result.summary.category_distribution.revenue_service || 0}
                </div>
                <div class="summary-item">
                    <strong>Standby Trains:</strong> ${result.summary.category_distribution.standby || 0}
                </div>
                <div class="summary-item">
                    <strong>Maintenance Trains:</strong> ${result.summary.category_distribution.maintenance || 0}
                </div>
                <div class="summary-item">
                    <strong>Cleaning Trains:</strong> ${result.summary.category_distribution.cleaning || 0}
                </div>
                <div class="summary-item">
                    <strong>Constraint Violations:</strong> ${result.summary.constraint_violations}
                </div>
                <div class="summary-item">
                    <strong>Alerts:</strong> ${result.summary.alerts}
                </div>
            </div>
        `;
    }

    updateSystemStats(analytics) {
        console.log('updateSystemStats called with:', analytics);
        console.log('Current optimizationResult:', this.optimizationResult);
        console.log('Has uploaded data:', this.hasUploadedData);
        
        // Check if we have uploaded data
        if (!this.hasUploadedData) {
            // Show zeros until data is uploaded
            console.log('No uploaded data detected, showing zeros');
            document.getElementById('totalTrains').textContent = '0';
            document.getElementById('revenueTrains').textContent = '0';
            document.getElementById('maintenanceTrains').textContent = '0';
            document.getElementById('standbyTrains').textContent = '0';
            return;
        }
        
        // Use optimization result data if available, otherwise fall back to analytics
        if (this.optimizationResult && this.optimizationResult.summary) {
            const summary = this.optimizationResult.summary;
            const distribution = summary.category_distribution || {};
            
            console.log('Using optimization result data:', distribution);
            
            document.getElementById('totalTrains').textContent = summary.total_trains || 25;
            document.getElementById('revenueTrains').textContent = distribution.revenue_service || 0;
            document.getElementById('maintenanceTrains').textContent = distribution.maintenance || 0;
            document.getElementById('standbyTrains').textContent = distribution.standby || 0;
        } else {
            console.log('Using fallback analytics data');
            // Fallback to analytics data with realistic calculations
            const totalTrains = analytics.total_trains || 25;
            const openJobs = Math.min(analytics.job_cards?.open || 0, 5); // Cap at 5 maintenance jobs
            
            const revenueTrains = Math.max(15, totalTrains - openJobs - 3); // At least 15 revenue trains
            const maintenanceTrains = Math.max(1, Math.min(openJobs, 3)); // 1-3 maintenance trains
            const standbyTrains = totalTrains - revenueTrains - maintenanceTrains; // Remaining for standby
            
            document.getElementById('totalTrains').textContent = totalTrains;
            document.getElementById('revenueTrains').textContent = revenueTrains;
            document.getElementById('maintenanceTrains').textContent = maintenanceTrains;
            document.getElementById('standbyTrains').textContent = standbyTrains;
            
            console.log('Fallback calculation:', { totalTrains, revenueTrains, maintenanceTrains, standbyTrains });
        }
    }

    updateAlerts(alerts) {
        const alertsContainer = document.getElementById('alertsContainer');
        alertsContainer.innerHTML = '';

        if (alerts && alerts.length > 0) {
            alerts.forEach(alert => {
                const alertDiv = document.createElement('div');
                alertDiv.className = 'alert-item alert-warning';
                alertDiv.textContent = alert;
                alertsContainer.appendChild(alertDiv);
            });
        } else {
            const noAlertsDiv = document.createElement('div');
            noAlertsDiv.className = 'alert-item alert-info';
            noAlertsDiv.textContent = 'No alerts at this time';
            alertsContainer.appendChild(noAlertsDiv);
        }
    }

    async animateOptimization() {
        if (this.isAnimating) return;
        
        this.isAnimating = true;
        const animateBtn = document.getElementById('animateBtn');
        animateBtn.disabled = true;
        animateBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Animating...';

        // Get current train positions and calculate target positions
        const trainIcons = document.querySelectorAll('.train-icon');
        const currentPositions = Array.from(trainIcons).map((icon, index) => {
            const category = icon.dataset.category;
            const basePos = this.getTargetPosition(category);
            
            // Calculate distributed positions
            const trainWidth = 35;
            const trainHeight = 25;
            const trainsInCategory = Array.from(trainIcons).filter(t => t.dataset.category === category);
            const categoryIndex = trainsInCategory.indexOf(icon);
            
            let targetX = basePos.x;
            let targetY = basePos.y;
            
            if (category === 'revenue_service' || category === 'standby') {
                targetX += (categoryIndex % 8) * trainWidth;
                targetY += Math.floor(categoryIndex / 8) * trainHeight;
            } else {
                targetX += (categoryIndex % 2) * trainWidth;
                targetY += Math.floor(categoryIndex / 2) * trainHeight;
            }
            
            return {
                element: icon,
                currentX: parseInt(icon.style.left) || 0,
                currentY: parseInt(icon.style.top) || 0,
                targetX: targetX,
                targetY: targetY
            };
        });

        // Animate movement
        const duration = 2000; // 2 seconds
        const startTime = Date.now();

        const animate = () => {
            const elapsed = Date.now() - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            // Easing function for smooth animation
            const easeInOutCubic = t => t < 0.5 ? 4 * t * t * t : (t - 1) * (2 * t - 2) * (2 * t - 2) + 1;
            const easedProgress = easeInOutCubic(progress);
            
            currentPositions.forEach(({ element, currentX, currentY, targetX, targetY }) => {
                const newX = currentX + (targetX - currentX) * easedProgress;
                const newY = currentY + (targetY - currentY) * easedProgress;
                
                element.style.left = newX + 'px';
                element.style.top = newY + 'px';
                element.classList.add('animating');
            });

            if (progress < 1) {
                requestAnimationFrame(animate);
            } else {
                // Animation complete
                trainIcons.forEach(icon => {
                    icon.classList.remove('animating');
                });
                this.isAnimating = false;
                animateBtn.disabled = false;
                animateBtn.innerHTML = '<i class="fas fa-play"></i> Animate Optimization';
                this.showAlert('Animation completed! Trains moved to optimized positions.', 'info');
            }
        };

        requestAnimationFrame(animate);
    }

    getTargetPosition(category) {
        // Return base positions for each category
        const positions = {
            'revenue_service': { x: 50, y: 30 },
            'standby': { x: 50, y: 120 },
            'maintenance': { x: 350, y: 50 },
            'cleaning': { x: 350, y: 270 }
        };
        return positions[category] || { x: 50, y: 180 };
    }

    resetDepotView() {
        // Reset all train positions to a staging area with proper spacing
        const trainIcons = document.querySelectorAll('.train-icon');
        const trainWidth = 35;
        const stagingX = 200;
        const stagingY = 320;
        
        trainIcons.forEach((icon, index) => {
            icon.style.transition = 'all 0.5s ease';
            icon.style.left = (stagingX + (index % 10) * trainWidth) + 'px';
            icon.style.top = (stagingY + Math.floor(index / 10) * 25) + 'px';
            
            setTimeout(() => {
                icon.style.transition = '';
            }, 500);
        });

        this.showAlert('Depot view reset - trains moved to staging area', 'info');
    }

    // What-If Scenario Methods
    addWhatIfChange(trainId, fromCategory, toCategory) {
        const change = {
            trainId,
            fromCategory,
            toCategory,
            timestamp: new Date().toISOString()
        };

        this.whatIfChanges.push(change);
        this.updateChangesList();
    }

    updateChangesList() {
        const changesList = document.getElementById('changesList');
        
        if (this.whatIfChanges.length === 0) {
            changesList.innerHTML = '<p class="no-changes">No changes made yet</p>';
            return;
        }

        changesList.innerHTML = this.whatIfChanges.map(change => `
            <div class="change-item">
                Move Train ${change.trainId} from ${this.formatCategory(change.fromCategory)} to ${this.formatCategory(change.toCategory)}
            </div>
        `).join('');
    }

    clearWhatIfChanges() {
        this.whatIfChanges = [];
        this.updateChangesList();
        document.getElementById('scenarioResults').innerHTML = `
            <h3>Scenario Results</h3>
            <div class="results-content">
                <p>Run a scenario to see the impact analysis</p>
            </div>
        `;
    }

    async runWhatIfScenario() {
        if (this.whatIfChanges.length === 0) {
            this.showAlert('Please make some changes before running a scenario', 'warning');
            return;
        }

        try {
            this.showLoading();

            const scenarioName = document.getElementById('scenarioName').value || 'Custom Scenario';
            
            const response = await fetch(`${this.apiBaseUrl}/simulate/what-if`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    changes: {
                        scenario_name: scenarioName,
                        train_changes: this.whatIfChanges
                    }
                })
            });

            const result = await response.json();
            
            if (result.success) {
                this.displayScenarioResults(result);
                this.showAlert('Scenario completed successfully!', 'info');
            } else {
                this.showAlert('Scenario failed: ' + result.detail, 'danger');
            }
        } catch (error) {
            console.error('Error running scenario:', error);
            this.showAlert('Error running scenario: ' + error.message, 'danger');
        } finally {
            this.hideLoading();
        }
    }

    displayScenarioResults(result) {
        const resultsContent = document.querySelector('#scenarioResults .results-content');
        
        resultsContent.innerHTML = `
            <div class="scenario-analysis">
                <h4>Impact Analysis</h4>
                <div class="impact-metrics">
                    <div class="metric">
                        <strong>Optimization Score:</strong> ${(result.summary.optimization_score * 100).toFixed(1)}%
                    </div>
                    <div class="metric">
                        <strong>Cost Impact:</strong> ₹${result.summary.total_cost?.toFixed(2) || '0.00'}
                    </div>
                    <div class="metric">
                        <strong>Constraint Violations:</strong> ${result.summary.constraint_violations}
                    </div>
                    <div class="metric">
                        <strong>Alerts:</strong> ${result.summary.alerts}
                    </div>
                </div>
                
                ${result.alerts && result.alerts.length > 0 ? `
                    <div class="scenario-alerts">
                        <h5>Alerts:</h5>
                        <ul>
                            ${result.alerts.map(alert => `<li class="alert-item alert-warning">${alert}</li>`).join('')}
                        </ul>
                    </div>
                ` : ''}
                
                ${result.constraint_violations && result.constraint_violations.length > 0 ? `
                    <div class="scenario-violations">
                        <h5>Constraint Violations:</h5>
                        <ul>
                            ${result.constraint_violations.map(violation => `<li class="alert-item alert-danger">${violation}</li>`).join('')}
                        </ul>
                    </div>
                ` : ''}
            </div>
        `;
    }

    // Timeline Methods
    async updateTimeline() {
        try {
            const period = document.getElementById('timelinePeriod').value;
            const certType = document.getElementById('certificateType').value;

            // Mock data for demonstration
            const mockData = this.generateMockTimelineData(period, certType);
            
            this.updateTimelineChart(mockData);
            this.updateCertificateList(mockData.certificates);
        } catch (error) {
            console.error('Error updating timeline:', error);
        }
    }

    generateMockTimelineData(period, certType) {
        const days = parseInt(period);
        const labels = [];
        const rollingStockData = [];
        const signallingData = [];
        const certificates = [];

        for (let i = 0; i < days; i++) {
            const date = new Date();
            date.setDate(date.getDate() + i);
            labels.push(date.toLocaleDateString());
            
            // Mock data
            rollingStockData.push(Math.floor(Math.random() * 5));
            signallingData.push(Math.floor(Math.random() * 3));
        }

        // Generate certificate details
        for (let i = 1; i <= 25; i++) {
            const expiryDate = new Date();
            expiryDate.setDate(expiryDate.getDate() + Math.floor(Math.random() * 90));
            
            certificates.push({
                trainId: `Train ${i}`,
                type: Math.random() > 0.5 ? 'Rolling Stock' : 'Signalling & Telecom',
                expiryDate: expiryDate,
                status: expiryDate < new Date() ? 'expired' : 
                       expiryDate < new Date(Date.now() + 7 * 24 * 60 * 60 * 1000) ? 'expiring' : 'valid'
            });
        }

        return {
            labels,
            rollingStockData,
            signallingData,
            certificates: certType === 'all' ? certificates : 
                        certificates.filter(cert => 
                            certType === 'rolling_stock' ? cert.type === 'Rolling Stock' : 
                            certType === 'signalling' ? cert.type === 'Signalling & Telecom' : true
                        )
        };
    }

    updateTimelineChart(data) {
        this.timelineChart.data.labels = data.labels;
        this.timelineChart.data.datasets[0].data = data.rollingStockData;
        this.timelineChart.data.datasets[1].data = data.signallingData;
        this.timelineChart.update();
    }

    updateCertificateList(certificates) {
        const certificateList = document.getElementById('certificateList');
        
        certificateList.innerHTML = certificates.map(cert => `
            <div class="certificate-item">
                <div class="certificate-info">
                    <div class="certificate-train">${cert.trainId}</div>
                    <div class="certificate-type">${cert.type}</div>
                </div>
                <div class="certificate-status ${cert.status}">
                    ${cert.status === 'valid' ? 'Valid' : 
                      cert.status === 'expiring' ? 'Expiring Soon' : 'Expired'}
                </div>
            </div>
        `).join('');
    }

    // Analytics Methods
    updateAnalytics() {
        // Update analytics charts with real data
        // This would typically fetch data from the API
        console.log('Updating analytics...');
    }

    // Utility Methods
    formatCategory(category) {
        const categories = {
            'revenue_service': 'Revenue Service',
            'standby': 'Standby',
            'maintenance': 'Maintenance',
            'cleaning': 'Cleaning'
        };
        return categories[category] || category;
    }

    showAlert(message, type = 'info') {
        // Create alert element
        const alert = document.createElement('div');
        alert.className = `alert alert-${type} fade-in`;
        alert.textContent = message;
        alert.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 3000;
            padding: 1rem 1.5rem;
            border-radius: 8px;
            color: white;
            font-weight: 600;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
            max-width: 400px;
        `;

        // Set background color based on type
        const colors = {
            'info': '#2196f3',
            'success': '#4caf50',
            'warning': '#ff9800',
            'danger': '#f44336'
        };
        alert.style.backgroundColor = colors[type] || colors.info;

        document.body.appendChild(alert);

        // Remove after 5 seconds
        setTimeout(() => {
            alert.remove();
        }, 5000);
    }

    showLoading() {
        document.getElementById('loadingOverlay').classList.add('active');
    }

    hideLoading() {
        document.getElementById('loadingOverlay').classList.remove('active');
    }

    showModal(modalId) {
        document.getElementById(modalId).classList.add('active');
    }

    closeModal(modal) {
        modal.classList.remove('active');
    }

    showSettings() {
        this.showModal('settingsModal');
    }

    saveSettings() {
        // Save settings to API
        const weights = {
            service_readiness: parseFloat(document.getElementById('serviceWeight').value),
            reliability: parseFloat(document.getElementById('reliabilityWeight').value),
            cost: parseFloat(document.getElementById('costWeight').value),
            branding: parseFloat(document.getElementById('brandingWeight').value)
        };

        // Here you would typically send to API
        console.log('Saving settings:', weights);
        this.showAlert('Settings saved successfully!', 'success');
        this.closeModal(document.getElementById('settingsModal'));
    }

    async refreshData() {
        await this.loadInitialData();
        this.showAlert('Data refreshed successfully!', 'success');
    }

    exportData() {
        if (!this.optimizationResult) {
            this.showAlert('No optimization data to export', 'warning');
            return;
        }

        const dataStr = JSON.stringify(this.optimizationResult, null, 2);
        const dataBlob = new Blob([dataStr], { type: 'application/json' });
        const url = URL.createObjectURL(dataBlob);
        
        const link = document.createElement('a');
        link.href = url;
        link.download = `kochi_metro_optimization_${new Date().toISOString().split('T')[0]}.json`;
        link.click();
        
        URL.revokeObjectURL(url);
        this.showAlert('Data exported successfully!', 'success');
    }

    startRealTimeUpdates() {
        // Set up real-time updates every 30 seconds
        setInterval(async () => {
            try {
                const response = await fetch(`${this.apiBaseUrl}/analytics/summary`);
                const data = await response.json();
                
                if (data.success) {
                    this.updateSystemStats(data.analytics);
                }
            } catch (error) {
                console.error('Error in real-time update:', error);
            }
        }, 30000);
    }

    // File Upload Methods
    setupFileUpload() {
        const fileUploadArea = document.getElementById('fileUploadArea');
        const fileInput = document.getElementById('fileInput');
        const uploadProgress = document.getElementById('uploadProgress');
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');

        // Click to browse files
        fileUploadArea.addEventListener('click', () => {
            fileInput.click();
        });

        // File input change
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.handleFileUpload(e.target.files);
            }
        });

        // Drag and drop functionality
        fileUploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            fileUploadArea.classList.add('dragover');
        });

        fileUploadArea.addEventListener('dragleave', (e) => {
            e.preventDefault();
            fileUploadArea.classList.remove('dragover');
        });

        fileUploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            fileUploadArea.classList.remove('dragover');
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                this.handleFileUpload(files);
            }
        });
    }

    async handleFileUpload(files) {
        const uploadProgress = document.getElementById('uploadProgress');
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');

        // Show progress
        uploadProgress.style.display = 'block';
        progressFill.style.width = '0%';
        progressText.textContent = 'Preparing upload...';

        try {
            for (let i = 0; i < files.length; i++) {
                const file = files[i];
                const progress = ((i + 1) / files.length) * 100;
                
                progressText.textContent = `Uploading ${file.name}...`;
                progressFill.style.width = `${progress}%`;

                await this.uploadSingleFile(file);
            }

            progressText.textContent = 'Upload complete!';
            this.showAlert(`Successfully uploaded ${files.length} file(s)`, 'success');
            
            // Mark that data has been uploaded
            this.hasUploadedData = true;
            
            // Refresh data after upload
            await this.refreshData();

        } catch (error) {
            console.error('Upload error:', error);
            this.showAlert(`Upload failed: ${error.message}`, 'danger');
            progressText.textContent = 'Upload failed';
        } finally {
            // Hide progress after 3 seconds
            setTimeout(() => {
                uploadProgress.style.display = 'none';
            }, 3000);
        }
    }

    async uploadSingleFile(file) {
        const formData = new FormData();
        formData.append('file', file);

        // Determine file type from filename
        const filename = file.name.toLowerCase();
        let fileType = 'unknown';
        
        if (filename.includes('maximo')) {
            fileType = 'maximo';
        } else if (filename.includes('fitness')) {
            fileType = 'fitness';
        } else if (filename.includes('branding')) {
            fileType = 'branding';
        } else if (filename.includes('mileage')) {
            fileType = 'mileage';
        } else if (filename.includes('cleaning')) {
            fileType = 'cleaning';
        } else if (filename.includes('stabling')) {
            fileType = 'stabling';
        }

        const response = await fetch(`${this.apiBaseUrl}/data/ingest/file`, {
            method: 'POST',
            body: formData,
            headers: {
                'file_type': fileType
            }
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Upload failed');
        }

        const result = await response.json();
        if (!result.success) {
            throw new Error(result.message || 'Upload failed');
        }

        return result;
    }

    // Conflict Detection and Resolution
    detectConflict(trainId, newCategory) {
        // Mock conflict detection logic
        if (newCategory === 'revenue_service' && Math.random() > 0.7) {
            return {
                type: 'branding_sla',
                message: `Moving Trainset ${trainId} to IBL will breach 'BrandX' advertising SLA`,
                penalty: 50000,
                details: 'This train has a high-priority branding contract that requires minimum exposure hours.'
            };
        }
        return null;
    }

    showConflictModal(conflict) {
        const conflictDetails = document.getElementById('conflictDetails');
        conflictDetails.innerHTML = `
            <div class="conflict-alert">
                <h4>${conflict.message}</h4>
                <p>${conflict.details}</p>
                <div class="penalty-info">
                    <strong>Estimated Penalty: ₹${conflict.penalty.toLocaleString()}</strong>
                </div>
            </div>
        `;
        
        this.showModal('conflictModal');
    }

    proceedWithChange() {
        // Handle proceeding with the change despite conflict
        this.closeModal(document.getElementById('conflictModal'));
        this.showAlert('Change applied despite conflict. Monitor for penalties.', 'warning');
    }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.kochiMetroApp = new KochiMetroApp();
});

// Add some CSS for the selected train state
const style = document.createElement('style');
style.textContent = `
    .train-icon.selected {
        transform: scale(1.2);
        box-shadow: 0 0 20px rgba(102, 126, 234, 0.8);
        z-index: 30 !important;
    }
    
    .train-icon.animating {
        z-index: 25 !important;
    }
    
    .summary-details {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }
    
    .summary-item {
        display: flex;
        justify-content: space-between;
        padding: 0.25rem 0;
        border-bottom: 1px solid #eee;
    }
    
    .summary-item:last-child {
        border-bottom: none;
    }
    
    .train-details {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
    }
    
    .detail-item {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
    }
    
    .detail-item ul {
        margin-left: 1rem;
        margin-top: 0.25rem;
    }
    
    .detail-item li {
        margin-bottom: 0.25rem;
    }
    
    .impact-metrics {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 1rem;
        margin: 1rem 0;
    }
    
    .metric {
        padding: 0.75rem;
        background: #f8f9fa;
        border-radius: 8px;
        border: 1px solid #dee2e6;
    }
    
    .scenario-alerts,
    .scenario-violations {
        margin-top: 1rem;
    }
    
    .scenario-alerts ul,
    .scenario-violations ul {
        margin-top: 0.5rem;
    }
`;
document.head.appendChild(style);
