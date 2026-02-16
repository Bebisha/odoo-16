odoo.define('kg_sgs_application.template_update_application', function (require) {
    "use strict";

    function handleFileChangeUpdate(event) {
        const file = event.target.files[0];
        if (!file) return;

        // Check if the file is an Excel file
        const fileExtension = file.name.split('.').pop().toLowerCase();
        console.log('File extension:', fileExtension); // Debug file extension
        if (fileExtension !== 'xlsx') {
            alert('Please upload a file with the .xlsx extension.');
            return;
        }

        const reader = new FileReader();

        reader.onload = function (e) {
            const data = new Uint8Array(e.target.result);
            const workbook = XLSX.read(data, { type: 'array' });

            const firstSheetName = workbook.SheetNames[0];
            const worksheet = workbook.Sheets[firstSheetName];
            console.log('Sheet name:', firstSheetName); // Debug sheet name

            const jsonData = XLSX.utils.sheet_to_json(worksheet, { header: 1 });
            console.log('JSON Data:', jsonData); // Debug JSON data

            const tbody = document.getElementById('table-body'); // Update ID here
            console.log('Table body element:', tbody); // Debug table body element
            if (!tbody) {
                console.error('Table body element not found.');
                return;
            }
            tbody.innerHTML = '';

            // Define the column headers corresponding to your data
            const columnNames = [
                'reference', 'company', 'customer', 'service', 'section',
                'prodcategory', 'subcategory','payment','slno', 'product', 'brand',
                'modelno', 'testreportdate', 'testreport', 'factory'
            ];

            const headers = jsonData[0] || [];
            console.log('Headers:', headers); // Debug headers
            const numColumns = headers.length;
            console.log('Number of Columns:', numColumns); // Debug number of columns

            let serialNumber = 1;
            const occurrenceTracker = {};

            jsonData.slice(1).forEach((row, rowIndex) => {
                const tr = document.createElement('tr');

                const slNoTd = document.createElement('td');
                slNoTd.style.border = '1px solid #ddd';
                slNoTd.style.padding = '8px';
                slNoTd.style.textAlign = 'center';

                if (row[0] !== undefined && row[0] !== '') {
                    slNoTd.textContent = serialNumber++;
                } else {
                    slNoTd.textContent = '';
                }

                tr.appendChild(slNoTd);

                for (let colIndex = 0; colIndex < numColumns; colIndex++) {
                    const cell = row[colIndex] !== undefined ? row[colIndex] : '';
                    const td = document.createElement('td');

                    const rowNumber = slNoTd.textContent ? serialNumber - 1 : 'no_sl_no';
                    const tdId = `td_row_${rowNumber}_col_${colIndex}`;
                    td.id = tdId;
                    td.style.border = '1px solid #ddd';
                    td.style.padding = '8px';
                    td.textContent = cell || '';

                    const input = document.createElement('input');
                    input.type = 'hidden';
                    input.value = cell || '';

                    let columnName = columnNames[colIndex] || `unknown_col_${colIndex}`;
                    if (rowNumber === 'no_sl_no') {
                        if (!occurrenceTracker[columnName]) {
                            occurrenceTracker[columnName] = 1;
                        } else {
                            occurrenceTracker[columnName] += 1;
                        }

                        const lastIndex = occurrenceTracker[columnName];
                        console.log('Occurrence Tracker:', occurrenceTracker);
                        console.log('Last Index:', lastIndex);
                        const previousIndex = lastIndex > 1 ? `${lastIndex - 1}` : `${lastIndex}`;
                        columnName = `${columnName}_${previousIndex}.${lastIndex - previousIndex.length + 1}`;

                    } else {
                        columnName = `${columnName}_${rowNumber}`;
                    }

                    input.name = columnName;
                    console.log('Column Name:', columnName);

                    td.appendChild(input);
                    tr.appendChild(td);
                }

                const deleteTd = document.createElement('td');
                deleteTd.style.border = '1px solid white';
                deleteTd.style.padding = '8px';
                deleteTd.style.textAlign = 'center';

                const deleteIcon = document.createElement('i');
                deleteIcon.className = 'fa fa-trash';
                deleteIcon.style.color = '#181C14';
                deleteIcon.style.cursor = 'pointer';
                deleteIcon.style.fontSize = '16px';

                deleteIcon.addEventListener('click', function () {
                    tr.remove();
                });

                deleteTd.appendChild(deleteIcon);
                tr.appendChild(deleteTd);

                tbody.appendChild(tr);
            });
        };

        reader.readAsArrayBuffer(file);
    }

    $(document).ready(function () {
        const fileUploadUpdate = document.getElementById('file-upload-update');
        console.log('File upload element:', fileUploadUpdate);

        if (fileUploadUpdate) {
            fileUploadUpdate.addEventListener('change', handleFileChangeUpdate);
        }
    });

    return {
        handleFileChangeUpdate: handleFileChangeUpdate,
    };
});
