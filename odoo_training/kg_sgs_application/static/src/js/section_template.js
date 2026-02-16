odoo.define('kg_sgs_application.section_loader', function (require) {
    'use strict';

    const publicWidget = require('web.public.widget');

    publicWidget.registry.SectionLoader = publicWidget.Widget.extend({
        selector: '.card_set',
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
                document.querySelectorAll('.card_set').forEach((card, index) => {
                    const chartId = card.id;
                    const ctx = document.getElementById(chartId).getContext('2d');
                    const chartDataScript = document.getElementById(`chart_doughnut_${index + 1}`);
                    const chartSection = JSON.parse(chartDataScript.textContent);

                    const backgroundColors = ['#399918', '#FF4C4C', '#399918', '#FF4C4C'];

                    chartSection.datasets.forEach(dataset => {
                        dataset.backgroundColor = backgroundColors;
                        dataset.borderWidth = 2;
                        dataset.borderColor = '#ffffff';
                    });

                    new Chart(ctx, {
                        type: "doughnut",
                        data: chartSection,
                        options: {
                            responsive: true,
                            cutout: '80%',
                            plugins: {
                                legend: {
                                    labels: {
                                        font: { size: 14, family: "'Helvetica Neue', 'Helvetica', 'Arial', sans-serif" }
                                    }
                                },
                                tooltip: {
                                    backgroundColor: 'rgba(0, 0, 0, 0.7)',
                                    titleFont: { size: 16, family: "'Helvetica Neue', 'Helvetica', 'Arial', sans-serif" },
                                    bodyFont: { size: 14, family: "'Helvetica Neue', 'Helvetica', 'Arial', sans-serif" },
                                    callbacks: {
                                        label: function (tooltipItem) {
                                            return tooltipItem.label + ': ' + tooltipItem.raw;
                                        }
                                    }
                                }
                            },
                            animation: {
                                animateScale: true,
                                animateRotate: true,
                                duration: 1200,
                                easing: 'easeInOutQuad'
                            },
                            hover: {
                                mode: 'nearest',
                                intersect: true,
                                animationDuration: 400
                            }
                        }
                    });
                });
            } catch (error) {
                console.error('Error rendering charts:', error);
            }
        },

        _onFilterButtonClick: function () {
            const startDate = document.getElementById('start_date').value;
            const endDate = document.getElementById('end_date').value;

            const params = new URLSearchParams();
            if (startDate) {
                params.append('start_date', startDate);
            }
            if (endDate) {
                params.append('end_date', endDate);
            }

            window.location.href = '/portal/status/section?' + params.toString();
        },

        start: function () {
            this._super.apply(this, arguments);
            this._renderCharts();

            document.getElementById('filter_button').addEventListener('click', this._onFilterButtonClick.bind(this));
        }
    });

    return publicWidget.registry.SectionLoader;
});
