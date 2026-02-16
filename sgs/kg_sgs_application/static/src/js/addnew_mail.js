odoo.define('kg_sgs_application.email_handling', function (require) {
    "use strict";

    $(document).ready(function () {
        function closeEmailForm() {
            $('#emailPopup').hide();
        }

        function addEmailToInput(event) {
            event.preventDefault();
            const newEmail = $('#email_new').val();
            if (newEmail) {
                const secondaryEmailInput = $('#secondary_email_input');
                let existingEmails = secondaryEmailInput.val();

                secondaryEmailInput.val(existingEmails ? `${existingEmails}, ${newEmail}` : newEmail);

                closeEmailForm();
            }
        }

        $('#emailForm').on('submit', addEmailToInput);

               const templateSelect = $('#template');
        const descriptionField = $('#description_field');


        function updateDescription() {
            const selectedOption = templateSelect.find(':selected');
            const description = selectedOption.data('description') || '';


            descriptionField.html(description)


        }

        templateSelect.on('change', updateDescription);

        updateDescription();
    });


    document.addEventListener('DOMContentLoaded', function() {
    function updateDescriptionInput() {
        const descriptionField = document.getElementById('description_field_1');
        const descriptionInput = document.getElementById('description_input');

        if (descriptionField && descriptionInput) {
            descriptionInput.value = descriptionField.textContent.trim();
        } else {
            console.error('Elements not found:', {
                descriptionField: !!descriptionField,
                descriptionInput: !!descriptionInput
            });
        }
    }

    const form = document.getElementById('CheckForm');
    if (form) {
        form.addEventListener('submit', function(event) {
            updateDescriptionInput();
        });
    } else {
        console.error('Form element not found.');
    }
});





});
