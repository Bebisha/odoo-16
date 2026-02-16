odoo.define('kg_sgs_application.view_company', function (require) {
    "use strict";

    var rpc = require('web.rpc');
    const publicWidget = require('web.public.widget');

    publicWidget.registry.ViewCompany = publicWidget.Widget.extend({
        selector: '#ViewCompanyButton',
        events: {
            'click': '_onClickViewCompany',
        },

        _onClickViewCompany: function () {
    const partnerDropdown = document.getElementById('partner');
    const selectedPartnerId = partnerDropdown ? partnerDropdown.value : null;
    console.log('Clicked View Company Button');

    if (selectedPartnerId) {
        rpc.query({
            model: 'res.partner',
            method: 'search_read',
            args: [
                [['id', '=', parseInt(selectedPartnerId)]],
                ['name', 'phone', 'email', 'trade_validity', 'trade_validity_no', 'child_ids']
            ],
        }).then(function (partnerData) {
            if (partnerData && partnerData.length > 0) {
                const partner = partnerData[0];

                console.log('Fetched Partner Data:', partner);

                document.getElementById('name').value = partner.name || '';
                document.getElementById('phone').value = partner.phone || '';
                document.getElementById('email').value = partner.email || '';
                document.getElementById('tradelicence_no').value = partner.trade_validity_no || '';
                document.getElementById('tradelicence_validity').value = partner.trade_validity || '';

                const addCustomerSection = document.getElementById('addCustomerSection');
                const formButtons = document.getElementById('formButtons');
                const updateButtons = document.getElementById('updateButtons');
                const customersTableSection = document.getElementById('customersTableSection');
                const customersHeader = document.getElementById('customers_data');
                const companyHeader = document.getElementById('CompanyHeader');

                if (companyHeader) companyHeader.textContent = 'Company Details';
                if (formButtons) formButtons.style.display = 'none';
                if (updateButtons) updateButtons.style.display = 'block';
                if (customersHeader) customersHeader.style.display = 'none';

                document.getElementById("overlay").style.display = "block";

                const popup = document.getElementById('myForm');
                const childIds = partner.child_ids ? [...partner.child_ids] : [];
                console.log('Child IDs from Parent:', childIds);

                if (childIds.length > 0) {
                    rpc.query({
                        model: 'res.partner',
                        method: 'search_read',
                        args: [
                            [['id', 'in', childIds]],
                            ['id', 'name', 'phone', 'email']
                        ],
                    }).then(function (childData) {
                        console.log('Fetched Child Records:', childData);

                        const childRecordsTable = document.getElementById('childRecordsTable');
                        childRecordsTable.innerHTML = '';

                        if (childData && childData.length > 0) {
                            childData.forEach(function (child) {
                                const row = document.createElement('tr');
                                row.setAttribute('data-child-id', child.id);

                                const nameCell = document.createElement('td');
                                nameCell.textContent = child.name || 'N/A';
                                nameCell.setAttribute('contenteditable', true);
                                row.appendChild(nameCell);

                                const phoneCell = document.createElement('td');
                                phoneCell.textContent = child.phone || 'N/A';
                                phoneCell.setAttribute('contenteditable', true);
                                row.appendChild(phoneCell);

                                const emailCell = document.createElement('td');
                                emailCell.textContent = child.email || 'N/A';
                                emailCell.setAttribute('contenteditable', true);
                                row.appendChild(emailCell);

                                const deleteCell = document.createElement('td');
                                const deleteButton = document.createElement('button');
                                deleteButton.innerHTML = '🗑';
                                deleteButton.style.color = 'red';
                                deleteButton.onclick = function () {
                                    const confirmDelete = confirm('Are you sure you want to delete this record?');
                                    if (confirmDelete) {
                                        rpc.query({
                                            model: 'res.partner',
                                            method: 'unlink',
                                            args: [[child.id]]
                                        }).then(function () {
                                            console.log(`Child record with ID ${child.id} deleted.`);
                                            row.remove();
                                            const index = childIds.indexOf(child.id);
                                            if (index > -1) {
                                                childIds.splice(index, 1);
                                            }
                                        }).catch(function (error) {
                                            console.error('Error deleting child record:', error);
                                        });
                                    }
                                };
                                deleteCell.appendChild(deleteButton);
                                row.appendChild(deleteCell);

                                childRecordsTable.appendChild(row);
                            });

                            customersTableSection.style.display = 'block';
                            customersHeader.style.display = 'block';
                        } else {
                            customersTableSection.style.display = 'none';
                            customersHeader.style.display = 'none';
                        }
                    }).catch(function (error) {
                        console.error('Error fetching child data:', error);
                    });
                } else {
                    console.warn('No child records found for this partner.');
                    customersTableSection.style.display = 'none';
                    customersHeader.style.display = 'none';
                }

                if (popup) popup.style.display = 'block';
            }
        }).catch(function (error) {
            console.error('Error fetching partner details:', error);
        });
    } else {
        alert('Please select a partner first.');
    }
}
,
    });
window.odooEventHandler = function () {
    console.log('Update button clicked');

    const partnerDropdown = document.getElementById('partner');
    const selectedPartnerId = partnerDropdown ? partnerDropdown.value : null;

    if (selectedPartnerId) {
        console.log('Selected Partner ID:', selectedPartnerId);

        const name = document.getElementById('name').value || '';
        const phone = document.getElementById('phone').value || '';
        const email = document.getElementById('email').value || '';
        const tradeLicenseNo = document.getElementById('tradelicence_no').value || '';
        const tradeValidity = document.getElementById('tradelicence_validity').value || '';
        const childRecordsTable = document.getElementById('childRecordsTable');

        let childIds = [];
        let childUpdates = [];
        let newChildrenData = [];

        if (childRecordsTable) {
            const rows = childRecordsTable.getElementsByTagName('tr');
            for (let row of rows) {
                const childId = row.getAttribute('data-child-id');
                const childName = row.cells[0].querySelector('input')?.value.trim() || row.cells[0].textContent.trim();
                const childPhone = row.cells[1].querySelector('input')?.value.trim() || row.cells[1].textContent.trim();
                const childEmail = row.cells[2].querySelector('input')?.value.trim() || row.cells[2].textContent.trim();

                if (childId) {
                    childIds.push(parseInt(childId));
                    childUpdates.push({
                        id: parseInt(childId),
                        name: childName,
                        phone: childPhone,
                        email: childEmail
                    });
                } else {
                    newChildrenData.push({
                        name: childName,
                        phone: childPhone,
                        email: childEmail
                    });
                }
            }
        }

        console.log('Extracted Child IDs for Update:', childIds);
        console.log('Child Records with Updated Data:', childUpdates);
        console.log('New Children to be Created:', newChildrenData);

        let createNewChildPromises = newChildrenData.map(childData => {
            return rpc.query({
                model: 'res.partner',
                method: 'create',
                args: [{
                    'name': childData.name,
                    'phone': childData.phone,
                    'email': childData.email,
                    'parent_id': selectedPartnerId
                }]
            }).then(function (res) {
                console.log(`New Child ${res.id} created successfully!`);
                childIds.push(res.id);
            }).catch(function (error) {
                console.error('Error creating new child record:', error);
            });
        });

        Promise.all(createNewChildPromises).then(function () {
            const allChildIds = [...childIds];
            const updateData = {
                'name': name,
                'phone': phone,
                'email': email,
                'trade_validity_no': tradeLicenseNo,
                'trade_validity': tradeValidity
            };

            if (childIds.length > 0) {
                updateData['child_ids'] = [(6, 0, childIds)];
            }

            rpc.query({
                model: 'res.partner',
                method: 'write',
                args: [[parseInt(selectedPartnerId)], updateData],
            }).then(function (result) {
                console.log('Partner updated successfully:', result);

                childUpdates.forEach(function (child) {
                    rpc.query({
                        model: 'res.partner',
                        method: 'write',
                        args: [[child.id], {
                            'name': child.name,
                            'phone': child.phone,
                            'email': child.email
                        }]
                    }).then(function (res) {
                        console.log(`Child ${child.id} updated successfully!`, res);
                    }).catch(function (error) {
                        console.error(`Error updating child ${child.id}:`, error);
                    });
                });

                let partnerSelect = $('#partner');

                rpc.query({
                    model: 'res.partner',
                    method: 'search_read',
                    args: [
                        [['active', '=', true]],
                        ['id', 'name']
                    ]
                }).then(function(partners) {
                    partnerSelect.empty();

                    partners.forEach(function(partner) {
                        let option = $('<option></option>').attr('value', partner.id).text(partner.name);
                        partnerSelect.append(option);
                    });

                    partnerSelect.val(parseInt(selectedPartnerId));

                    partnerSelect.trigger('change');

                    alert('Partner and children records updated successfully!');
                }).catch(function(error) {
                    console.error('Error refreshing partner data:', error);
                    alert('Error refreshing partner dropdown!');
                });

            }).catch(function (error) {
                console.error('Error updating partner:', error);
                alert('Error updating partner!');
            });
        }).catch(function (error) {
            console.error('Error creating new child records:', error);
            alert('Error creating new child records!');
        });

    } else {
        console.log('No partner selected');
        alert('Please select a partner to update.');
    }
};

return publicWidget.registry.ViewCompany;



    function removeRow(button) {
        button.closest('tr').remove();
    }

    return publicWidget.registry.ViewCompany;
});