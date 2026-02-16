odoo.define('kg_supplier_audit.CapaGraphDashBoard1', function(require) {
    'use strict';
    console.log("sdxasdsad")
    var AbstractAction = require('web.AbstractAction');
    var ajax = require('web.ajax');
    var core = require('web.core');
    var rpc = require('web.rpc');
    var session = require('web.session');
    var web_client = require('web.web_client');
    var _t = core._t;
    var QWeb = core.qweb;
    var self = this;
    var ActionMenu = AbstractAction.extend({
        contentTemplate: 'CapaGraphDashBoard',

        events: {
            'click #printChart': '_printChart',
        },

        _printChart: async function (ev) {
            var canvas = document.getElementById("canvas");
            var pie_canvas = document.getElementById("pie_canvas");
            var section_status_body = document.getElementById("section_status_body");
            var win = window.open();
            var section_vals = this.section_vals;

            await Promise.all([
                loadImage("/kg_supplier_audit/static/src/img/SGS_logo.png", win.document.body),
                loadImage("/kg_supplier_audit/static/src/img/green1.png", win.document.body),
                loadImage("/kg_supplier_audit/static/src/img/red.png", win.document.body),
                loadImage("/kg_supplier_audit/static/src/img/orange.png", win.document.body),
                loadImage("/kg_supplier_audit/static/src/img/grey.png", win.document.body),
                loadImage(canvas.toDataURL()),
                loadImage(pie_canvas.toDataURL())
            ]);

            var tbody_tr = '';
            _.forEach(section_vals['section_vals'], function (x) {
                var statusImageSrc = "";
                if (x['status'] == 'success') {
                    statusImageSrc = "/kg_supplier_audit/static/src/img/green1.png";
                } else if (x['status'] == 'failed') {
                    statusImageSrc = "/kg_supplier_audit/static/src/img/red.png";
                }
                else if (x['status'] == 'partial') {
                    statusImageSrc = "/kg_supplier_audit/static/src/img/orange.png";
                }
                else {
                    statusImageSrc = "/kg_supplier_audit/static/src/img/grey.png";
                }
                tbody_tr += '<tr><td style="font-size:12px;text-align:left;border-top:none;border-left:none;border-right:none;border-bottom:1px solid #ddd;"><span class="text-center">' + x['section'] + '</span></td>' + '<td style="font-size:12px;text-align:center;border-top:none;border-left:none;border-right:none;border-bottom:1px solid #ddd;"><img width="20px;" src="' + statusImageSrc + '"/></td></tr>';
            });

            var content = "<img style='text-align:right;' width='150' hspace='10' src='/kg_supplier_audit/static/src/img/SGS_logo.png'/><br><span>Audit No: " + this.audit_name + "</span><br><br><span>Pass Mark: " + this.pass_mark + "</span><br><br><span>Total Achieved: " + this.score_out_of_100 + "%</span><br><br><span>Final Assessment: " + this.final_assessment + "</span><br/><br/><img src='" + pie_canvas.toDataURL() + "'/><br/><span><b>A:</b> " + this.number_vals[0] + "</span><span>, </span><span><b>B:</b> " + this.number_vals[1] + "</span><span>, </span><span><b>C:</b> " + this.number_vals[2] + "</span><span>, </span><span><b>D:</b> " + this.number_vals[3] + "</span><span>, </span><span><b>Critical:</b> " + this.number_vals[4] + "</span><span>, </span>";
            content += '<br/><br/><div class="col-md-4" id="section_status_body"><div><br/><div style="background-color:#643063;"><h3><b>SECTIONAL CHANGE</b></h3></div><div><table class="table table-bordered table-striped" width="100%"><thead class="section_table"><tr><th class="text-left section_table" style="text-align:left;"><b>SECTION</b></th><th style="text-align:center;"><b>STATUS</b></th></tr></thead><tbody id="section_status_table" style="background-color:#f1f5ef;">' + tbody_tr + '</tbody></table></div></div></div>';
            content += "<br><img src='" + canvas.toDataURL() + "'/>";
            win.document.write(content);
            win.print();
        },

        init: function (parent, action) {
            this._super.apply(this, arguments);
            this.audit_id = action.audit_id
            this.audit_name = action.audit_name
            this.pass_mark = action.pass_mark
            this.score_out_of_100 = action.score_out_of_100
            this.final_assessment = action.final_assessment
            this.number_vals = action.number_vals
            this.section_vals = action.section_vals

            rpc.query({
                model: "audit.checklist.line",
                method: "view_capa_pie",
                args: [this.audit_id],
            }).then(function(result) {
                    var pie_ctx = document.getElementById("pie_canvas").getContext('2d');
                    var numbers = result.numbers;
                    var labels = result.ratings;

                    if (window.bu_pie != undefined)
                        window.bu_pie.destroy();
                    window.bu_pie = new Chart(pie_ctx, {
                        type: 'pie',
                        tooltipFillColor: "rgba(51, 51, 51, 0.55)",
                        data: {
                            labels: labels,
                            datasets: [{
                                data: numbers,
                                backgroundColor: ["green", "yellow", "orange", "red", "black", "grey"],
                                hoverBackgroundColor: ["green", "yellow", "orange", "red", "black", "grey"]
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            title: {
                                display: true,
                                text: 'Number of Non-Conformity Pie Chart'
                            },
                            legend: {
                                display: true,
                                position: 'right'
                            },
                            plugins: {
                                datalabels: {
                                    display: true,
                                    color: 'black'
                                }
                            }
                        }
                    });

                })

            rpc.query({
                model: "supplier.audit",
                method: "view_section_graph",
                args: [this.audit_id],
            }).then(function(result) {
                    var ctx = document.getElementById("canvas").getContext('2d');
                    var labels = result.labels;
                    var datasets = result.datasets;
                    if (window.myCharts != undefined)
                        window.myCharts.destroy();

                    window.myCharts = new Chart(ctx, {
                        type: 'horizontalBar',
                        data: {
                            labels: labels,
                            datasets: datasets
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            legend: {
                                position: 'bottom',
                                display: false,
                            },
                            title: {
                                display: true,
                                text: 'Section wise Non-Conformity Report'
                            },
                            scales: {
                                xAxes: [{
                                    stacked: true
                                }],
                                yAxes: [{
                                    stacked: true
                                }]
                            }
                        }
                    });
                })
            rpc.query({
                model: "supplier.audit",
                method: "view_section_status",
                args: [this.audit_id],
            }).then(function(result) {
                    var section_vals = result.section_vals;
                    console.log("section_vals", section_vals)
                    $('#section_status_table').show();
                    $('#section_status_table').empty();
                    _.forEach(section_vals, function (x) {
$('#section_status_table').append('<tr><td style="font-size:12px;text-align:left;border-top:none;border-left:none;border-right:none;border-bottom:1px solid #ddd;"><span>' + x['section'] + '</span></td>' + '<td style="font-size:12px;text-align:center;border-top:none;border-left:none;border-right:none;border-bottom:1px solid #ddd;"><i class="fa fa-circle ' + (x['status'] == 'success' ? 'text-success fa-lg' : (x['status'] == 'failed' ? 'text-danger fa-lg' : (x['status'] == 'partial' ? 'text-warning fa-lg' : 'text-muted fa-lg'))) + '"></i></td>' + '</tr>');
                    });
                })
        },
    });

    function loadImage(src, target) {
        return new Promise((resolve, reject) => {
            var img = new Image();
            img.onload = function() {
//                target.appendChild(img);
                resolve();
            };
            img.onerror = function() {
                reject(new Error('Failed to load image: ' + src));
            };
            img.src = src;
        });
    }

    core.action_registry.add('capa_report_graph', ActionMenu);
});
