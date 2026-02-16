odoo.define('kg_sgs_application.dashboard_chart', function (require) {
    'use strict';

    var publicWidget = require('web.public.widget');

    publicWidget.registry.DashboardChart = publicWidget.Widget.extend({
        selector: '#myBarChart',

        start: function () {
            this._super.apply(this, arguments);
            document.getElementById('filter_button').addEventListener('click', () => {
                const startDate = document.getElementById('start_date').value;
                const endDate = document.getElementById('end_date').value;
                const params = new URLSearchParams();

                if (startDate) params.append('start_date', startDate);
                if (endDate) params.append('end_date', endDate);

                window.location.href = '/my/home?' + params.toString();
            });
            return this._loadAndRenderChart();
        },

        _loadAndRenderChart: async function () {
            await this._loadChartJS();
            const chartData = this._getChartDataFromHTML();
            if (chartData) {
                this._renderChart(chartData);
            } else {
                console.error('Failed to parse chart data');
            }
        },

        _loadChartJS: function () {
            return new Promise((resolve, reject) => {
                var script = document.createElement('script');
                script.src = "https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js";
                script.onload = resolve;
                script.onerror = reject;
                document.head.appendChild(script);
            });
        },

        _getChartDataFromHTML: function () {
            try {
                var rawData = document.getElementById('chart-data').textContent;
                return JSON.parse(rawData);
            } catch (e) {
                console.error('Error parsing JSON data:', e);
                return null;
            }
        },

        _renderChart: function (chartData) {
            var ctx = this.$el[0].getContext('2d');

            var labels = [
                'Pending Applications',
                'Completed Applications',
                'Hours Spent'
            ];
            var dataValues = [
                chartData.pending_applications,
                chartData.completed_applications,
                chartData.hours_spent
            ];


            var gradient1 = ctx.createLinearGradient(0, 0, 0, 400);
            gradient1.addColorStop(0, 'rgba(255, 99, 132, 0.8)');
            gradient1.addColorStop(1, 'rgba(255, 99, 132, 0.3)');

            var gradient2 = ctx.createLinearGradient(0, 0, 0, 400);
            gradient2.addColorStop(0, 'rgba(54, 162, 235, 0.8)');
            gradient2.addColorStop(1, 'rgba(54, 162, 235, 0.3)');

            var gradient3 = ctx.createLinearGradient(0, 0, 0, 400);
            gradient3.addColorStop(0, 'rgba(75, 192, 192, 0.8)');
            gradient3.addColorStop(1, 'rgba(75, 192, 192, 0.3)');

            var myBarChart = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Data',
                        data: dataValues,
                        backgroundColor: [gradient1, gradient2, gradient3],
                        borderColor: 'rgba(0, 0, 0, 0.1)',
                        borderWidth: 1,
                        hoverBackgroundColor: 'rgba(0, 0, 0, 0.1)',
                        hoverBorderWidth: 2,
                        borderRadius: 10,
                        barThickness: 50
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            display: true,
                            labels: {
                                font: {
                                    size: 16,
                                    weight: 'bold'
                                }
                            }
                        },
                        tooltip: {
                            callbacks: {
                                label: function(tooltipItem) {
                                    return tooltipItem.dataset.label + ': ' + tooltipItem.raw;
                                }
                            }
                        }
                    },
                    animation: {
                        duration: 3500,
                        easing: 'easeOutElastic'
                    },
                    scales: {
                        x: {
                            grid: {
                                display: false
                            },
                            ticks: {
                                font: {
                                    size: 14,
                                    weight: 'bold'
                                },
                                color: '#555'
                            }

                        },
                       y: {
                            beginAtZero: true,
                            grid: {
                                color: 'rgba(0, 0, 0, 0.1)'
                            },
                            ticks: {
                                stepSize: 1,
                                font: {
                                    size: 14,
                                    weight: 'bold'
                                },
                                color: '#555'
                            },
                            title: {
                                display: true,
                                text: 'Count / Hours',
                                font: {
                                    size: 16,
                                    weight: 'bold'
                                },
                                color: '#555'
                            }
                        }
                    }
                }
            });
        }
    });

    return publicWidget.registry.DashboardChart;
});







