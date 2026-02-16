
/** @odoo-module */
//import { loadJS } from "@web/core/assets";
import { registry } from "@web/core/registry";
const { Component , onWillStart,onMounted} = owl;
const actionRegistry = registry.category("actions");
//import { Component, onWillStart } from '@odoo/owl';
import { loadJS } from '@web/core/assets';
import { useService } from "@web/core/utils/hooks";
import rpc from 'web.rpc';

export class SalesDashboard extends Component {
    setup(){
        this.actionService = useService("action")

         onWillStart(() => loadJS("/web/static/lib/Chart/Chart.js"));


        onMounted(() => {
            this.createBarGraph();
            this.createPieChart();
            this.getTopFiveCustomers();
            this.calculateLastWeekSalesAmount();
            this.calculateLastMonthSalesAmount();
            this.calculateLastYearSalesAmount();
            this.calculateTotalSalesAmount();
//            this.handleMonthChange();


        });
    }
//   async handleMonthChange() {
//    const selectedMonth = document.getElementById('monthSelect').value;
//    co
////    createBarGraph(selectedMonth);
//}


//
//async createBarGraph() {
//    if (typeof Chart !== 'undefined') {
//       try {
//            const salesData = await rpc.query({
//                model: 'sale.order',
//                method: 'get_sales_data',
//                args: [],
//            });
//        const data = {
//            labels: ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
//            datasets: [{
//                label: 'My First Dataset',
//                  data: this._prepareChartData(salesData).values,
//                backgroundColor: [
//                    'rgba(255, 99, 132, 0.2)',
//                    'rgba(54, 162, 235, 0.2)',
//                    'rgba(255, 206, 86, 0.2)',
//                    'rgba(75, 192, 192, 0.2)',
//                    'rgba(153, 102, 255, 0.2)',
//                    'rgba(255, 159, 64, 0.2)'
//                ],
//                borderColor: [
//                    'rgba(255, 99, 132, 1)',
//                    'rgba(54, 162, 235, 1)',
//                    'rgba(255, 206, 86, 1)',
//                    'rgba(75, 192, 192, 1)',
//                    'rgba(153, 102, 255, 1)',
//                    'rgba(255, 159, 64, 1)'
//                ],
//                borderWidth: 1
//            }]
//        };
//
//        const options = {
//            indexAxis: 'y', // Display bars horizontally
//            scales: {
//                x: {
//                    beginAtZero: true
//                }
//            }
//        };
//
//        const ctx = document.querySelector("#myChart");
//        new Chart(ctx, {
//            type: 'horizontalBar', // Use horizontalBar chart type
//            data: data,
//            options: options
//        });
//   } catch (error) {
//            console.error('Error fetching sales data:', error);
//        }
//    } else {
//        console.error('Chart.js is not loaded.');
//    }
//}

async createBarGraph() {
    if (typeof Chart !== 'undefined') {
        try {
            const salesData = await rpc.query({
                model: 'sale.order',
                method: 'get_sales_data',
                args: [],
            });
            const lastWeekSalesData = this._getLastWeekSales(salesData);
            const preparedData = this._prepareChartData(lastWeekSalesData);

            const labels = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
            const dataValues = preparedData.values;

            // Set all bars to pink color
            const backgroundColor = 'rgba(255, 99, 132, 1)'; // Pink

            const datasets = [{
                label: 'Last Week Sales Order Amount',
                data: dataValues,
                backgroundColor: backgroundColor,
                borderWidth: 1
            }];

            const options = {
                indexAxis: 'y', // Display bars horizontally
                scales: {
                    x: {
                        beginAtZero: true
                    }
                },
                plugins: {
                    title: {
                        display: true,
                        text: 'Last Week Sales Order Amount',
                        font: {
                            size: 18
                        }
                    }
                }
            };

            const ctx = document.querySelector("#myChart");
            new Chart(ctx, {
                type: 'horizontalBar',
                data: {
                    labels: labels,
                    datasets: datasets
                },
                options: options
            });
        } catch (error) {
            console.error('Error fetching sales data:', error);
        }
    } else {
        console.error('Chart.js is not loaded.');
    }
}



_prepareChartData(salesData) {
    const weekdays = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];


    const salesByWeekday = weekdays.map(() => 0);

    // Group sales data by weekday and calculate total sales for each day
    salesData.forEach(sale => {
        const saleDate = new Date(sale.date);
        const weekdayIndex = saleDate.getDay();
        salesByWeekday[weekdayIndex] += sale.amount_total;
    });

    // Extract labels and values for chart
    const labels = weekdays;
    const values = salesByWeekday;

    return {
        labels: labels,
        values: values
    };
}

_getLastWeekSales(salesData) {
    const today = iconnew Date();
    const lastWeekStart = new Date(today.getFullYear(), today.getMonth(), today.getDate() - today.getDay() - 6);
    const lastWeekEnd = new Date(today.getFullYear(), today.getMonth(), today.getDate() - today.getDay());
    return salesData.filter(sale => {
        const saleDate = new Date(sale.date);
        return saleDate >= lastWeekStart && saleDate <= lastWeekEnd;
    });
}

async createPieChart() {
    try {
        const response = await rpc.query({
            model: 'sale.order',
            method: 'get_top_5_products',
            args: [],
        });

        if (!response || !response.length) {
            console.error('No data returned from RPC call');
            return;
        }

        const topFiveProducts = response;
        const totalSold = topFiveProducts.reduce((acc, product) => acc + product.total_sold, 0);

        const data = {
            labels: topFiveProducts.map(product => `${product.product_name} (${((product.total_sold / totalSold) * 100).toFixed(2)}%)`),
            datasets: [{
                data: topFiveProducts.map(product => product.total_sold),
              backgroundColor: [
    'rgba(255, 99, 132, 1)',
    'rgba(153, 102, 255, 1)',
    'rgba(75, 192, 192, 1)',
    'rgba(255, 206, 86, 1)',
    'rgba(255, 99, 71, 1)'
],
                borderWidth: 1
            }]
        };

        const options = {
            responsive: true,
             plugins: {
        datalabels: {
            formatter: (value, ctx) => {
                return ctx.chart.data.labels[ctx.dataIndex] + ': ' + ctx.chart.data.datasets[0].data[ctx.dataIndex] + ' (' + ctx.dataset.data[ctx.dataIndex] + '%)';
            },
            color: '#fff',
            anchor: 'end',
            align: 'start',
            offset: 5
        }
    },

    legend: {
        display: true,
        position: 'right',
        labels: {
            usePointStyle: true
        }
    },
tooltips: {
        callbacks: {
            label: function(tooltipItem, data) {
                const dataset = data.datasets[tooltipItem.datasetIndex];
                const index = tooltipItem.index;
                const value = dataset.data[index];
                const total = dataset.data.reduce((acc, data) => acc + data, 0);
                const percentage = ((value / total) * 100).toFixed(2);
                return percentage + '%';
            }
        }
    }
        };

        const ctx = document.querySelector("#myPieChart");
        new Chart(ctx, {
            type: 'pie',
            data: data,
            options: options,

        });
    } catch (error) {
        console.error('Error creating pie chart:', error);
    }
}


//     getTopFiveCustomers: function() {
//         rpc.query({
//        model: 'sale.order',
//        method: 'get_top_five_customers',
//        }).then(function(top_five_customers_formatted) {
//        console.log(top_five_customers_formatted, 'ooooooo');
//        let tableHTML = '<table><tr><th>Name</th><th>Vendor</th><th>Buyer</th><th>Total</th><th>Status</th></tr>';
//        tableHTML += '<tbody>';
//            topFiveCustomers.forEach(customer => {
//                tableHTML += `<tr><td>${customer[0]}</td><td>${customer[1]}</td></tr>`;
//            });
//            tableHTML += '</tbody></table>';
//
//            const salesOrdersTable = document.querySelector("#salesOrdersTable");
//            salesOrdersTable.innerHTML = tableHTML;
//        }).catch (error) {
//            console.error('Error fetching top five customers:', error);
//        }
//        // Handle error if necessary
//
//
//    }
  async getTopFiveCustomers() {
  console.log("iiiiiiiiiiii")

const response = await rpc.query({
        model: 'sale.order',
        method: 'get_top_five_customers',
        args: [],
    });

    const topFiveCustomers = response.customers;
 console.log("ppppppp",topFiveCustomers)
 console.log("tttttttt",response)
  const tableRowsHTML = response.map((customer, index) => {
    const serialNumber = index + 1;
    return `<tr><td>${serialNumber}</td><td>${customer[0]}</td><td>${customer[1]}</td></tr>`;
}).join('');
console.log("eeww",tableRowsHTML)
    const tableHTML = `
        <table class="table">
            <thead>
                <tr>
                    <th>SINO</th>
                    <th>Customer Name</th>
                    <th>Total Amount</th>
                </tr>
            </thead>
            <tbody>
                ${tableRowsHTML}
            </tbody>
        </table>
    `;

    const salesOrdersTable = document.querySelector("#salesOrdersTable");
    salesOrdersTable.innerHTML = tableHTML;

}
async calculateLastWeekSalesAmount() {
    console.log("ooooooooooooooooooooooooooooooo");
    try {
        const response = await rpc.query({
            model: 'sale.order',
            method: 'calculate_last_week_sales_amount',
            args: [],
        });
        console.log("Last week's sales amount:", response);

        let formattedAmount;
        if (response === 0) {
            formattedAmount = '$0';
        } else {
            formattedAmount = `$${(response / 1000).toFixed(1)}K`;
        }

        const percentage = response * 0.1;

        const arrowClass = percentage > 0 ? 'success' : 'danger';
        const arrowIcon = percentage > 0 ? 'up' : 'down';
        console.log("formattedAmount:", formattedAmount);
        document.getElementById('LastWeekSales').innerHTML = `
            <div class="h2 fw-bold text-dark" style="font-size: 24px;">
                <i class="fa fa-line-chart"></i>
            </div>
            <div class="h2 fw-bold text-dark" style="font-size: 24px;">${formattedAmount}</div>
            <div class="h3 mt-5">
                <span class="text-${arrowClass}">
                    <span class="me-1 fa fa-arrow-${arrowIcon}"></span>
                    <span>${percentage}%</span>
                </span>
                <span>Last week</span>
            </div>
        `;
    } catch (error) {
        console.error('Error calculating last week\'s sales amount:', error);
    }
}



    async calculateLastMonthSalesAmount() {
        try {
            const response = await rpc.query({
                model: 'sale.order',
                method: 'calculate_last_month_sales_amount',
                args: [],
            });
            console.log("Last month's sales amount:", response);
             const formattedAmount = `$${(response / 1000).toFixed(1)}K`;
            console.log("formattedAmount:", formattedAmount);
            const percentage =  response * 0.1;

            const arrowClass = percentage > 0 ? 'success' : 'danger';
            const arrowIcon = percentage > 0 ? 'up' : 'down';
            document.getElementById('LastMonthSales').innerHTML = `
             <div class="h2 fw-bold text-dark" style="font-size: 24px;">
                <i class="fa fa-calendar-o"></i>
            </div>
            <div class="h2 fw-bold text-dark" style="font-size: 24px;">${formattedAmount}</div>
            <div class="h3 mt-5">
                <span class="text-${arrowClass}">
                    <span class="me-1 fa fa-arrow-${arrowIcon}"/>
                    <span>${percentage}%</span>
                </span>
                <span>Last Month</span>
            </div>
            `;
        } catch (error) {
            console.error('Error calculating last month\'s sales amount:', error);
        }
    }

    async calculateLastYearSalesAmount() {
        try {
            const response = await rpc.query({
                model: 'sale.order',
                method: 'calculate_last_year_sales_amount',
                args: [],
            });
            console.log("Last year's sales amount:", response);
            const formattedAmount = `$${(response / 1000).toFixed(1)}K`;

            console.log("formattedAmount:", formattedAmount);
            const percentage = response * 0.1;

            const arrowClass = percentage > 0 ? 'success' : 'danger';
            const arrowIcon = percentage > 0 ? 'up' : 'down';
            document.getElementById('LastYearSales').innerHTML = `
             <div class="h2 fw-bold text-dark" style="font-size: 24px;">
                <i class="fa fa-calendar"></i>
            </div>
            <div class="h2 fw-bold text-dark" style="font-size: 24px;">${formattedAmount}</div>
            <div class="h3 mt-5">
                <span class="text-${arrowClass}">
                    <span class="me-1 fa fa-arrow-${arrowIcon}"/>
                    <span>${percentage}%</span>
                </span>
                <span>Last Year</span>
            </div>

            `;

        } catch (error) {
            console.error('Error calculating last year\'s sales amount:', error);
        }
    }

    async calculateTotalSalesAmount() {
        try {
            const response = await rpc.query({
                model: 'sale.order',
                method: 'calculate_total_sales_amount',
                args: [],
            });
            console.log("Total sales amount:", response);
            const formattedAmount = `$${(response / 1000).toFixed(1)}K`;
            console.log("formattedAmount:", formattedAmount);
            const percentage =  response * 0.1;

            const arrowClass = percentage > 0 ? 'success' : 'danger';
            const arrowIcon = percentage > 0 ? 'up' : 'down';
            document.getElementById('TotalSales').innerHTML = `
             <div class="h2 fw-bold text-dark" style="font-size: 24px;">
                <i class="fa fa-pie-chart"></i>
            </div>
            <div class="h2 fw-bold text-dark" style="font-size: 24px;">${formattedAmount}</div>
            <div class="h3 mt-5">
                <span class="text-${arrowClass}">
                    <span class="me-1 fa fa-arrow-${arrowIcon}"/>
                    <span>${percentage}%</span>
                </span>
                <span>Total</span>
            </div>

            `;

//
        } catch (error) {
            console.error('Error calculating total sales amount:', error);
        }
    }



}

SalesDashboard.template = "SalesDashboard";

actionRegistry.add("tag_sales_dashboard", SalesDashboard);


/** @odoo-module */

//import { registry } from "@web/core/registry"
//import { loadJS } from "@web/core/assets"
//const { Component, onWillStart, useRef, onMounted } = owl
//
//export class ChartRenderer extends Component {
//    setup(){
//        this.chartRef = useRef("chart")
//        onWillStart(async ()=>{
//            await loadJS("https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.0/chart.umd.min.js")
//        })
//
//        onMounted(()=>this.renderChart())
//    }
//
//    renderChart(){
//        new Chart(this.chartRef.el,
//        {
//          type: this.props.type,
//          data: {
//            labels: [
//                'Red',
//                'Blue',
//                'Yellow'
//              ],
//              datasets: [
//              {
//                label: 'My First Dataset',
//                data: [300, 50, 100],
//                hoverOffset: 4
//              },{
//                label: 'My Second Dataset',
//                data: [100, 70, 150],
//                hoverOffset: 4
//              }]
//          },
//          options: {
//            responsive: true,
//            plugins: {
//              legend: {
//                position: 'bottom',
//              },
//              title: {
//                display: true,
//                text: this.props.title,
//                position: 'bottom',
//              }
//            }
//          },
//        }
//      );
//    }
//}
//
//ChartRenderer.template = "owl.ChartRenderer"
//
