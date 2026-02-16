odoo.define('kg_sgs_application.template_import_application', function (require) {
    "use strict";

    function handleFileChange(event) {
        const file = event.target.files[0];
        if (!file) return;

        const maxSize = 100 * 1024 * 1024; // 100 MB
        if (file.size > maxSize) {
            alert('File size exceeds the 100 MB limit.');
            return;
        }

        const fileExtension = file.name.split('.').pop().toLowerCase();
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

            const jsonData = XLSX.utils.sheet_to_json(worksheet, { header: 1 });
            const maxRows = 2000;  // Define maximum number of rows
            const maxColumns = 50; // Define maximum number of columns

            if (jsonData.length > maxRows) {
                alert('File contains too many rows. The limit is ' + maxRows + ' rows.');
                return;
            }

            const numColumns = jsonData[0] ? jsonData[0].length : 0;
            const numRows = jsonData.length;
            if (numColumns > maxColumns) {
                alert('File contains too many columns. The limit is ' + maxColumns + ' columns.');
                return;
            }

            const tbody = document.getElementById('table-body');
            if (!tbody) {
                console.error('Table body element not found.');
                return;
            }
            tbody.innerHTML = '';

            const columnNames = [
                 'brand', 'modelno','dimension','barcode','product', 'testreportdate', 'testreport', 'factory', 'standards',
                  'country',

            ];

            const headers = jsonData[0] || [];

            let serialNumber = 1;
            const occurrenceTracker = {};

//            console.log(jsonData.slice(1).forEach((row, rowIndex) ,"jsonData.slice(1).forEach((row, rowIndex) ")
            jsonData.slice(1).forEach((row, rowIndex) => {
                console.log(row, "row");
                const isRowEmpty = row.every(cell => cell === null || cell === undefined || cell === '');
                console.log(isRowEmpty,"isRowEmpty")
                if (isRowEmpty) {
                    return;
                }

                const tr = document.createElement('tr');
                console.log(tr,"tr")

                const slNoTd = document.createElement('td');
                console.log(slNoTd,"slNoTd")
                slNoTd.style.border = '1px solid #ddd';
                slNoTd.style.padding = '8px';
                slNoTd.style.textAlign = 'center';

                if (row[0] !== undefined && row[0] !== '') {
                console.log(row[0],"row[0]")
                    slNoTd.textContent = serialNumber++;
                } else {
                    slNoTd.textContent = '';
                }

                tr.appendChild(slNoTd);
                console.log(tr,"tr")
                for (let colIndex = 0; colIndex < numColumns; colIndex++) {
                    console.log(row[colIndex],"row[colIndex]")
                    const cell = row[colIndex] !== undefined ? row[colIndex] : '';
                    const td = document.createElement('td');

                    const rowNumber = slNoTd.textContent ? serialNumber - 1 : 'no_sl_no';
                    const tdId = `td_row_${rowNumber}_col_${colIndex}`;
                    console.log(tdId,"tdId")
                    td.id = tdId;
                    td.style.border = '1px solid #ddd';
                    td.style.padding = '8px';

                    if (columnNames[colIndex] === 'testreportdate' && typeof cell === 'number') {
                       console.log()
                        const date = XLSX.SSF.parse_date_code(cell);
                        console.log(date,"date")
                        td.textContent = `${date.d}-${date.m}-${date.y}`;
                    } else {
                        td.textContent = cell || '';
                         console.log(td,"else")
                    }

                    const input = document.createElement('input');
                    console.log(input,"input")
                    input.type = 'hidden';
                    input.value = cell || '';

                    let columnName = columnNames[colIndex] || `unknown_col_${colIndex}`;
                    if (rowNumber === 'no_sl_no') {
                        console.log("rowNumber",rowNumber)
                        if (!occurrenceTracker[columnName]) {
                            occurrenceTracker[columnName] = 1;
                        } else {
                            console.log(  occurrenceTracker[columnName],"  occurrenceTracker[columnName]")
                            occurrenceTracker[columnName] += 1;
                        }

                        const lastIndex = occurrenceTracker[columnName];
                        console.log(lastIndex,"lastIndex")
                        const previousIndex = lastIndex > 1 ? `${lastIndex - 1}` : `${lastIndex}`;
                        console.log(previousIndex,"previousIndex")
                        columnName = `${columnName}_${previousIndex}.${lastIndex - previousIndex.length + 1}`;

                    } else {
                        columnName = `${columnName}_${rowNumber}`;
                    }

                    input.name = columnName;

                    td.appendChild(input);
                    console.log(td,"td")
                    tr.appendChild(td);
                    console.log(tr,"tr")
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
                console.log(tr,"tr")
                tbody.appendChild(tr);
                console.log(tbody,"tbody")
            });
        };

        reader.readAsArrayBuffer(file);
    }

    $(document).ready(function () {
        const fileUpload = document.getElementById('file-upload-create');

        if (fileUpload) {
            fileUpload.addEventListener('change', handleFileChange);
        }
    });

    return {
        handleFileChange: handleFileChange,
    };
});
