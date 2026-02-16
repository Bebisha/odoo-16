odoo.define('kg_sgs_application.product_form', function (require) {
    "use strict";

    var publicWidget = require('web.public.widget');

    publicWidget.registry.ProductForm = publicWidget.Widget.extend({
        selector: '#ProductForm',
        events: {
            'submit': '_onSubmitForm',
            'click .close-button': '_onCloseForm',
        },
        start: function () {
            console.log('ProductForm widget started');
                this.tableData = this._initializeExistingProducts();
            this._start();
            return this._super.apply(this, arguments);
        },
       _initializeExistingProducts: function () {
    const existingProducts = [];
    $('#data-body tr').each(function (index, row) {
        const $row = $(row);
        const standardCode = $row.find('td:nth-child(10)').text();
        console.log(standardCode.trim(), 'standardCode');
        existingProducts.push({
            sl_no: index + 1,
            brand_name: $row.find('td:nth-child(2)').text(),
            model_no: $row.find('td:nth-child(3)').text(),
            dimension_size: $row.find('td:nth-child(4)').text(),
            barcode: $row.find('td:nth-child(5)').text(),
            name: $row.find('td:nth-child(6)').text(),
            test_report_date: $row.find('td:nth-child(7)').text(),
            test_report: $row.find('td:nth-child(8)').text(),
            standard: standardCode,
            factory: $row.find('td:nth-child(9)').text(),
            country_name: $row.find('td:nth-child(11)').text(),
            standard_names: [standardCode.trim()],
        });

        const $hiddenButton = $row.find('.hidden-button');
        console.log($row,'jjjjjjjjjjjjjjjjjjj')
//        if ($hiddenButton.length) {
//            $hiddenButton.click();
//        }
    });

    return existingProducts;
},

        _start: function() {
            console.log('_start function called');
            $(document).on('click', 'button.delete-button', this._onDeleteRow.bind(this));
            $(document).on('click', 'button.edit-button', this._onEditRow.bind(this)); // Add this line
            $(document).on('change', '#attachment_product', this._onAttachmentChange.bind(this));
        },
        _onSubmitForm: function (event) {
    event.preventDefault();


    const description = this.$('#description').val();
    const brand = this.$('#brand').val();
    const model = this.$('#model').val();
    const reportDate = this.$('#report_date').val();
    const testReport = this.$('#test_report').val();
    const factory = this.$('#factory').val();
    const dimension = this.$('#dimension').val();
    const barcode = this.$('#barcode').val();
    const country = parseInt(this.$('#country_of_origin').val(), 10);

    const standardIds = this.$('#standard_ids').val() || [];
    console.log('standard',standard_ids)
    const standardNames = this.$('#standard_ids option:selected').map(function () {
        return $(this).text();
    }).get();
    console.log(standardNames,'standardNames')

    const reportDateObj = new Date(reportDate);
    const currentDate = new Date();

    if (reportDateObj > currentDate) {
        alert('The test report date cannot be in the future. Please enter a valid date.');
        return;
    }

    const formData = {
        name: description,
        brand_name: brand,
        model_no: model,
        test_report_date: reportDate,
        test_report: testReport,
        standard_ids: standardIds,
        standard_names: standardNames,
        factory: factory,
        dimension_size: dimension,
        barcode: barcode,
        country_id: country,
    };

    this._getCountryName(country).then((countryName) => {
        formData.country_name = countryName || " ";
        this.tableData.push(formData);
        this._updateTable();

        this.$el[0].reset();
        this._onCloseForm();
    });
},

_createProductRecord: function (formData) {
    const self = this;
    if (!self.alertShown) {
        self.alertShown = false;
    }
    console.log('Creating product record:', formData);
    this._rpc({
        model: 'sgs.product',
        method: 'create',
        args: [formData],
    }).then(function (result) {
            console.log(result,'result')

    }).catch(function (error) {
        console.error('Error creating record:', error);
    });
},
        _getCountryName: function (country) {
            return this._rpc({
                model: 'res.country',
                method: 'read',
                args: [[country], ['name']],
            }).then(function (result) {
                if (result && result.length > 0) {
                    return result[0].name;
                }
                return null;
            }).catch(function (error) {
                console.error('Error fetching country name:', error);
                return null;
            });

        },
_updateTable: function () {
    const $tbody = $('table#tableproduct tbody');
    $tbody.empty();
    console.log("tableData", this.tableData);

    this.tableData.forEach((data, index) => {
        const serialNumber = index + 1;

        const standardsDisplay = data.standard_names ? data.standard_names.join(', ') : '';
        const standardsInputValue = data.standard_ids ? data.standard_ids.join(',') : '';
        if (data.standard_names) {
            console.log('hi');
        }

        const newRowHTML = `
            <tr data-index="${index}">
                <td style="text-align: center;">${serialNumber}</td>
                <td>${data.brand_name}<input type="hidden" name="brand_name_${index}" value="${data.brand_name}" /></td>
                <td>${data.model_no}<input type="hidden" name="model_no_${index}" value="${data.model_no}" /></td>
                <td>${data.dimension_size}<input type="hidden" name="dimension_size_${index}" value="${data.dimension_size}" /></td>
                <td>${data.barcode}<input type="hidden" name="barcode_${index}" value="${data.barcode}" /></td>
                <td>${data.name}<input type="hidden" name="product_${index}" value="${data.name}" /></td>
                <td>${data.test_report_date}<input type="hidden" name="test_report_date_${index}" value="${data.test_report_date}" /></td>
                <td>${data.test_report}<input type="hidden" name="test_report_${index}" value="${data.test_report}" /></td>
                <td>${data.factory}<input type="hidden" name="factory_${index}" value="${data.factory}" /></td>

                <td>${standardsDisplay}
                    <input type="hidden" name="standard_ids_${index}" value="${standardsInputValue}" />
                    <input type="hidden" name="standard_names_dis_${index}" value="${standardsDisplay}" />
                </td>
                <td>${data.country_name}<input type="hidden" name="country_id_${index}" value="${data.country_id}" /></td>
                <td style="text-align:center;">
                    <button type="button" style="border: none; background: none; cursor: pointer;" class="edit-button"><i class="fa fa-edit"></i></button>
                    <button type="button" style="border: none; background: none; cursor: pointer;" class="delete-button"><i class="fa fa-trash"></i></button>
                    <button type="button" class="hidden-button" style="display:none;" id="hidden_button_${index}">Hidden</button>
                </td>
            </tr>
        `;

        $tbody.append(newRowHTML);

        // Click the hidden button
        $(`#hidden_button_${index}`).click();
    });
},



       _onEditRow: function (event) {

    const $row = $(event.currentTarget).closest('tr');
    const index = $row.data('index');
    const productData = this.tableData[index];

    $('#edit_description').val(productData.name);
    $('#edit_brand').val(productData.brand_name);
    $('#edit_model').val(productData.model_no);
    $('#edit_report_date').val(productData.test_report_date);
    $('#edit_test_report').val(productData.test_report);
    $('#edit_factory').val(productData.factory);
    $('#edit_dimension').val(productData.dimension_size);
    $('#edit_barcode').val(productData.barcode);
    $('#edit_country').val(productData.country_id);

    // Set multiple values in select2
    $('#edit_standard_ids').val(productData.standard_ids).trigger('change');

    $('#editForm').show();
    $('#updateButton').css('display', 'none');


    $('#editProductForm').off('submit').on('submit', (e) => {
        e.preventDefault();
        this._updateProductRecord(index);
    });
}
,

_updateProductRecord: function (index) {
console.log('updateeeeeeeeeeeeeeee')
    const standardIds = $('#edit_standard_ids').val() || [];
    const standardNames = $('#edit_standard_ids option:selected').map(function () {
        return $(this).text();
    }).get();
    console.log(standardIds,'standardIds')
    console.log(standardNames,'standardNames')

    const updatedData = {
        name: $('#edit_description').val(),
        brand_name: $('#edit_brand').val(),
        model_no: $('#edit_model').val(),
        test_report_date: $('#edit_report_date').val(),
        test_report: $('#edit_test_report').val(),
        standard_ids: standardIds,
        standard_names: standardNames,
        factory: $('#edit_factory').val(),
        dimension_size: $('#edit_dimension').val(),
        barcode: $('#edit_barcode').val(),
        country_id: $('#edit_country').val(),
        country_name: $('#edit_country option:selected').text(),
    };


    this.tableData[index] = updatedData;
    this._updateTable();
    this._onCloseEditForm();
}
,
_onCloseEditForm: function () {
    $('#editForm').css('display', 'none');
    $('#editProductForm')[0].reset();
},
        _onDeleteRow: function (event) {
            const $row = $(event.currentTarget).closest('tr');
            const index = $row.data('index');
            this.tableData.splice(index, 1);
            this._updateTable();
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

        const fileType = attachment.type;
        const validFileTypes = [
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.ms-excel.sheet.macroEnabled.12'
        ];

    if (!validFileTypes.includes(fileType)) {
        alert('Please upload a valid .xlsx file.');
        return;
    }

  if (attachment) {
          this.tableData = [];

    this._readXlsxFile(attachment).then((dataArr) => {
        const countryNames = dataArr.map(row => row[9]).filter(Boolean);
        const standardNames = dataArr.map(row => row[8]).filter(Boolean);

        this._fetchCountryIds(countryNames).then((countryMapping) => {
            this._fetchStandardIds(standardNames).then((standardMapping) => {
                if (!standardMapping) return;
                const validFormDataList = [];

                dataArr.forEach((row) => {
                    const testReportDate = row[5];
                    let formattedDate = null;
                    if (typeof testReportDate === 'number') {
                        const excelBaseDate = new Date(Date.UTC(1899, 11, 30));
                        const date = new Date(excelBaseDate.getTime() + (testReportDate * 86400000));
                        formattedDate = date.toISOString().split('T')[0]; // Format date as 'YYYY-MM-DD'
                    }
                    const countryName = row[9];
                    const countryId = parseInt(countryMapping[countryName], 10) || 0; // Default to 0 if countryId is invalid
                    const standardName = row[8];
                    console.log('pppppppppppppp',countryId)


                    const formData = {
                       name: row[4] || '',
                        brand_name: row[0] || '',
                        model_no: row[1] || '',
                        test_report_date: formattedDate,
                        test_report: row[6] || '',
                        factory: row[7] || '',
                        dimension_size: row[2] || '',
                        barcode: row[3] || '',
                        country_name: countryName || '',
                        country_id: countryId || '',
                        standard_names: [standardName] || '',
//                        standard_ids: [[6, 0, standardId]]

                    };
                    this._rpc({
                        model: 'sgs.application',
                        method: 'get_standard_by_name',
                        args: [standardName],
                    }).then((standards) => {
                        console.log(`Response forddddd ${standardName}:`, standards);

                        if (standards) {
                             const ids = standards.map(item => item.id);
                             const name = standards.map(item => item.name);
                             console.log("ids",ids)
                             console.log("nameeee",name)
//                              standardId = ids;
                              formData['standard_ids']= ids
//                              this._rpc({
//                        model: 'sgs.product',
//                        method: 'update_standard',
//                        args: [standardId],
//                    }).then((standards) => {
//                        console.log(`Response forffffffff ${standardName}:`, standards);
//
//                        if (standards) {
////                             const ids = standards.map(item => item.id);
////                             console.log("ids",ids)
////                              standardId = ids;
                        }
////                        return null;
//                    })
//                        }
//                        return null;
                    })
                    console.log('from',formData)
//                    const standardId = ;
//                    console.log("formData", formData )
//

//                    this._rpc({
//                        model: 'sgs.product',
//                        method: 'update_standard',
//                        args: [standardId],
//                    }).then((standards) => {
//                        console.log(`Response for ${standardName}:`, standards);
//
//                        if (standards) {
////                             const ids = standards.map(item => item.id);
////                             console.log("ids",ids)
////                              standardId = ids;
//                        }
////                        return null;
//                    })

//                    const formData = {
//                       name: row[4] || '',
//                        brand_name: row[0] || '',
//                        model_no: row[1] || '',
//                        test_report_date: formattedDate,
//                        test_report: row[6] || '',
//                        factory: row[9] || '',
//                        dimension_size: row[2] || '',
//                        barcode: row[3] || '',
//                        country_name: countryName || '',
//                        country_id: countryId || '',
//                        standard_name: standardName || '',
//                        standard_id: standardId || ''
//                    };

                    if (Object.values(formData).some(value => value !== '' && value !== null)) {
                        this.tableData.push(formData);
                        validFormDataList.push(formData);


//                        this._createProductRecord(formData);
                    }
                });

                if (validFormDataList.length > 0) {
                    this._updateTable();
                } else {
                    alert('No valid data was found in the file. Please check the file content and try again.');
                }
            }).catch((error) => {
                console.error('Error fetching standard ids:', error);
            });
        }).catch((error) => {
            console.error('Error fetching country ids:', error);
        });
    }).catch((error) => {
        console.error('Error reading the file:', error);
    });
}
},

_fetchCountryIds: function (countryNames) {
    console.log('Input country names:', countryNames);

    const countryPromises = countryNames.map(countryName => {
        console.log(countryName, 'countryName,,,,,');
        return this._rpc({
            model: 'sgs.application',
            method: 'get_country_by_name',
            args: [countryName],
        }).then((countries) => {
            return countries;
        }).catch((error) => {
            console.error('Error fetching country ID for:', countryName, error);
            return false;
        });
    });

    return Promise.all(countryPromises).then((results) => {
        const countryMapping = {};
        countryNames.forEach((countryName, index) => {
            const country = results[index];
            if (country) {
                countryMapping[countryName] = country.id;
            } else {
                countryMapping[countryName] = false;
            }
        });

        console.log('Final country mapping:', countryMapping);
        return countryMapping;
    }).catch((error) => {
        console.error('Error in fetching country IDs:', error);
        return {};
    });
},
_fetchStandardIds: function (standardNames) {
    console.log('Input standard names:', standardNames);
    const standardPromises = standardNames.map(standardName => {
        console.log('Fetching standard for name:', standardName);
        return this._rpc({
            model: 'sgs.application',
            method: 'get_standard_by_name',
            args: [standardName],
        }).then((standards) => {
            console.log(`Response for ${standardName}:`, standards);

            if (standards && standards.length) {
                return standards.map(item => item.id);
            }
            return null;
        }).catch((error) => {
            console.error('Error fetching standard ID for:', standardName, error);
            return null;
        });
    });

    return Promise.all(standardPromises).then((results) => {
        const standardMapping = {};
        let missingStandards = [];

        standardNames.forEach((standardName, index) => {
            const standard = results[index];
            if (standard && standard.length) {
                standardMapping[standardName] = standard;
            } else {
                missingStandards.push(standardName);
            }
        });

        if (missingStandards.length) {
            alert(
                "The following standards are not found in the system:\n" +
                missingStandards.join(", ") +
                "\n\nPlease add them first before uploading."
            );
            return null; // special value meaning "stop"
        }

        console.log('Final standard mapping:', standardMapping);
        return standardMapping;
    });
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
                range: XLSX.utils.decode_range("A2:" + worksheet["!ref"].split(":")[1])
            });

            // Filter out rows where every cell is null/empty
            const filteredDataArr = dataArr.filter(row =>
                row.some(cell => cell !== null && cell !== undefined && cell !== '')
            );

            resolve(filteredDataArr);
        };
        reader.onerror = (error) => {
            reject(error);
        };
        reader.readAsBinaryString(attachment);
    });
},


       _onCloseForm: function () {
    // Hide the form
    $('#newForm').hide();

    // Clear the standard_ids select field
    $('#standard_ids').val([]).trigger('change');
}


    });

    return publicWidget.registry.ProductForm;
});
