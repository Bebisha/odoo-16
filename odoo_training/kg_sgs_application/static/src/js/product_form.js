
odoo.define('kg_sgs_application.product_form', function (require) {
    "use strict";

    var publicWidget = require('web.public.widget');


    publicWidget.registry.ProductForm = publicWidget.Widget.extend({
        selector: '#ProductForm',
        events: {
            'submit': '_onSubmitForm',
            'click .close-button': '_onCloseForm',
//            'change #attachment_group': '_onAttachmentChange',
        },

        start: function () {
            console.log('ProductForm widget started');
            this.tableData = [];
            this._start();
            return this._super.apply(this, arguments);
        },

        _start: function() {
            console.log('_start function called');
            $(document).on('click', 'button.delete-button', this._onDeleteRow.bind(this));
            $(document).on('change', '#attachment_group input[type="file"]', this._onAttachmentChange.bind(this));

        },

        _onSubmitForm: function (event) {
            event.preventDefault();

            const description = this.$('#description').val();
            const brand = this.$('#brand').val();
            const model = this.$('#model').val();
            const reportDate = this.$('#report_date').val();
            const testReport = this.$('#test_report').val();
            const factory = this.$('#factory').val();

            const formData = {
                name: description,
                brand_name: brand,
                model_no: model,
                test_report_date: reportDate,
                test_report: testReport,
                factory: factory
            };

            this.tableData.push(formData);

             this._createProductRecord(formData);
            this._updateTable();





            // Reset the form fields
            this.$el[0].reset();

            // Optionally, close the form popup
            this._onCloseForm();
        },

        _createProductRecord: function (formData) {
            const self = this;
            this._rpc({
                model: 'sgs.product',
                method: 'create',
                args: [formData],
            }).then(function (result) {
                // Optionally, refresh the data or UI
                self._updateTable(); // Assuming _updateTable updates UI
            }).catch(function (error) {
                console.error('Error creating record:', error);
            });
},

        _updateTable: function () {
            const $tbody = $('table#tableproduct tbody');
            if ($tbody.length === 0) {
                console.error('Table body not found.');
                return;
            }

            // Clear existing rows in the tbody
            $tbody.empty();


            // Append all rows from tableData
            this.tableData.forEach((data, index) => {
                const row = `
                   <tr data-index="${index}">
                            <td>
                                ${data.name}
                                <input type="text" hidden="True" name="product_${index}" value="${data.name}" />
                            </td>
                            <td>
                                ${data.brand_name}
                                <input type="text" hidden="True" name="brand_name_${index}" value="${data.brand_name}" />
                            </td>
                            <td>
                                ${data.model_no}
                                <input type="text" hidden="True" name="model_no_${index}" value="${data.model_no}" />
                            </td>
                            <td>
                                ${data.test_report_date}
                                <input type="text" hidden="True" name="test_report_date_${index}" value="${data.test_report_date}" />
                            </td>
                            <td>
                                ${data.test_report}
                                <input type="text" hidden="True" name="test_report_${index}" value="${data.test_report}" />
                            </td>
                            <td>
                                ${data.factory}
                                <input type="text" hidden="True" name="factory_${index}" value="${data.factory}" />
                            </td>
                            <td>
                                <button type="button" class="delete-button" style="border: none; background: none;">
                                    <i class="fa fa-trash" aria-hidden="true"></i>
                                </button>
                            </td>
                        </tr>

                `;
                $tbody.append(row);
            });
        },

        _onDeleteRow: function (event) {
            const $row = $(event.currentTarget).closest('tr');
            const index = $row.data('index');

            // Remove the row from the table
            $row.remove();

            // Remove the data from the tableData array
            this.tableData.splice(index, 1);

            // Reindex the table rows
            this._reindexRows();
        },

        _reindexRows: function () {
            const $tbody = $('table#tableproduct tbody');
            $tbody.find('tr').each((index, row) => {
                $(row).data('index', index);
            });
        },

      _onAttachmentChange: function (event) {
            event.preventDefault();

            const attachment = event.target.files[0];

            // Check the file type
            const fileType = attachment.type;
            const validFileTypes = [
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', // xlsx
                'application/vnd.ms-excel.sheet.macroEnabled.12' // xlsm (for macro-enabled Excel files)
            ];

            if (!validFileTypes.includes(fileType)) {
                alert('Please upload a valid .xlsx file.');
                return;
            }

            if (attachment) {
                this._readXlsxFile(attachment).then((dataArr) => {
                    dataArr.forEach((row) => {
    // Assuming row[3] contains the test report date in 'DD-MM-YYYY' format
                            const testReportDate = row[3]; // Modify as per your actual index for date
                            // Check if testReportDate is a number
                            if (typeof testReportDate === 'number') {
                                // Convert Excel serial date number to JavaScript Date
                                const excelBaseDate = new Date(Date.UTC(1899, 11, 30)); // Adjust to December 30, 1899
                                const date = new Date(excelBaseDate.getTime() + (testReportDate * 86400000)); // Multiply by the number of milliseconds in a day

                                // Format the date as 'YYYY-MM-DD'
                                const formattedDate = date.toISOString().split('T')[0]; // 'YYYY-MM-DD'

                                // Log formatted date for verification
                                console.log("Formatted Test Report Date:", formattedDate);



                            const formData = {
                                name: row[0],
                                brand_name: row[1],
                                model_no: row[2],
                                test_report_date: formattedDate, // Use the formatted date here
                                test_report: row[4],
                                factory: row[5]
                            };

                            // Now send formData to your server or further processing

                        if (Object.values(formData).every(val => val !== undefined)) {
                            this.tableData.push(formData);
                            this._createProductRecord(formData);
                        }
                         };
                    });

//
                    this._updateTable();
                }).catch((error) => {
                    console.error('Error reading xlsx file:', error);
                });
            }
        },



        _readXlsxFile: function (attachment) {
            return new Promise((resolve, reject) => {
                const reader = new FileReader();
                reader.onload = (event) => {
                    const data = event.target.result;
                    const workbook = XLSX.read(data, { type: 'binary' });
                    const sheetName = workbook.SheetNames[0];
                    const worksheet = workbook.Sheets[sheetName];
                    const dataArr = XLSX.utils.sheet_to_json(worksheet, {
                        header: 1,
                        range: XLSX.utils.decode_range("A2:" + worksheet["!ref"].split(":")[1]) // skip first row
                    });
                    resolve(dataArr);
                };
                reader.onerror = (error) => {
                    reject(error);
                };
                reader.readAsBinaryString(attachment);
            });
        },

        _onCloseForm: function () {

            $('#newForm').hide();
        },
    });

    return publicWidget.registry.ProductForm;
});