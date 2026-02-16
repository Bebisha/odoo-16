odoo.define('kg_sgs_application.chart_loader', function (require) {
    'use strict';

    const publicWidget = require('web.public.widget');

    publicWidget.registry.ChartLoader = publicWidget.Widget.extend({
        selector: '.card',
        charts: {},

        _loadChartJS: function () {
            return new Promise((resolve, reject) => {
                if (typeof Chart !== 'undefined') {
                    resolve();
                    return;
                }
                var script = document.createElement('script');
                script.src = "https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js";
                script.onload = resolve;
                script.onerror = reject;
                document.head.appendChild(script);
            });
        },

        async _renderCharts() {
            try {
                await this._loadChartJS();

                const charts = document.querySelectorAll('.chart-canvas');

                charts.forEach((canvas) => {
                    const ctx = canvas.getContext('2d');
                    const userId = canvas.getAttribute('data-user-id');
                    const chartDataElement = document.getElementById('chart_data_' + userId);
                    if (chartDataElement) {
                        const chartData = JSON.parse(chartDataElement.textContent);

                        // Render the chart
                        new Chart(ctx, {
                            type: 'doughnut',
                            data: chartData,
                            options: {
                                responsive: true,
                                cutout: '80%',
                                plugins: {
                                    legend: { labels: { font: { size: 14 } } },
                                    tooltip: {
                                        callbacks: {
                                            label: function (tooltipItem) {
                                                return tooltipItem.label + ': ' + tooltipItem.raw;
                                            }
                                        }
                                    }
                                },
                                animation: { animateScale: true, animateRotate: true, duration: 1200 }
                            }
                        });
                    }
                });
            } catch (error) {
                console.error('Error rendering charts:', error);
            }
        },

        start: function () {
            this._super.apply(this, arguments);

            document.getElementById('filter_button').addEventListener('click', () => {
                const startDate = document.getElementById('start_date').value;
                const endDate = document.getElementById('end_date').value;
                const params = new URLSearchParams();

                if (startDate) params.append('start_date', startDate);
                if (endDate) params.append('end_date', endDate);

                window.location.href = '/portal/status/emp?' + params.toString();
            });

            this._renderCharts();
        }
    });

    return publicWidget.registry.ChartLoader;
});
