odoo.define('kg_sgs_application.timeline', function (require) {
    "use strict";

    const ajax = require('web.ajax');

    // Use jQuery's document ready function
    $(document).ready(function() {
    console.log('entereddddddddd')
        // Get the application ID from the hidden input field
        const applicationId = $('#application').val();

        if (!applicationId) {
            console.error('Application ID not found');
            return;
        }

        console.log('applicationId:', applicationId);

        // Fetch timeline data using Odoo's AJAX request
        ajax.jsonRpc(`/application/timeline/data`, 'call', { application_id: applicationId })
    .then(function (data) {
        const timeline = document.getElementById('timeline');
        data.forEach((event, index) => {
            const timelineClass = index % 2 === 0 ? 'timeline-left' : 'timeline-right';
            const timelineItem = `
                <li class="${timelineClass}">
                    <h5>${event.name}</h5>
                    <p>${event.description}</p>
                    <small>${event.date}</small>
                </li>
            `;
            timeline.innerHTML += timelineItem;
        });
    })
    .catch(function (error) {
        console.error('Error fetching timeline data:', error);
    });

    });
});
