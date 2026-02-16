odoo.define('kg_sgs_application.email_handling', function (require) {
    "use strict";

    $(document).ready(function () {
        // Function to close the email popup form
        function closeEmailForm() {
            $('#emailPopup').hide();
        }

        // Function to add email from the popup to the secondary email input
        function addEmailToInput(event) {
            event.preventDefault(); // Prevent form submission
            console.log('entered');

            const newEmail = $('#email_new').val(); // Get the new email value
            console.log(newEmail, 'new');

            if (newEmail) {
                const secondaryEmailInput = $('#secondary_email_input');
                let existingEmails = secondaryEmailInput.val();

                // Append the new email to the existing values, separated by a comma if not empty
                secondaryEmailInput.val(existingEmails ? `${existingEmails}, ${newEmail}` : newEmail);

                closeEmailForm(); // Close the popup form
            }
        }

        $('#emailForm').on('submit', addEmailToInput);

               const templateSelect = $('#template');
        const descriptionField = $('#description_field');


        function updateDescription() {
            const selectedOption = templateSelect.find(':selected');
            const description = selectedOption.data('description') || '';

            console.log(descriptionField,'llllllllllllllllll')
            descriptionField.html(description)


        }

        templateSelect.on('change', updateDescription);

        updateDescription();
    });


    document.addEventListener('DOMContentLoaded', function() {
    function updateDescriptionInput() {
        const descriptionField = document.getElementById('description_field_1');
        const descriptionInput = document.getElementById('description_input');

        console.log('Form is being submitted');

        if (descriptionField && descriptionInput) {
            // Get the content from the description field and set it to the hidden input
            descriptionInput.value = descriptionField.textContent.trim();
            console.log('Updated description input value:', descriptionInput.value);
        } else {
            console.error('Elements not found:', {
                descriptionField: !!descriptionField,
                descriptionInput: !!descriptionInput
            });
        }
    }

    // Get the form element
    const form = document.getElementById('CheckForm');
    if (form) {
        // Add event listener for form submission
        form.addEventListener('submit', function(event) {
            console.log('Submit event listener triggered');
            updateDescriptionInput();
        });
    } else {
        console.error('Form element not found.');
    }
});





});
