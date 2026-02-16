odoo.define('your_module.session_timeout', function (require) {
    "use strict";

    var session = require('web.session');
    var framework = require('web.framework');

    // Default timeout in minutes (if the field is not set for the user).
    var defaultTimeoutMinutes = 60;

    // Fetch the allowed_timeout value from the current user's context.
    var allowedTimeoutMinutes = session.user_context.allowed_timeout || defaultTimeoutMinutes;

    // Convert the timeout to milliseconds.
    var allowedTimeout = allowedTimeoutMinutes * 60 * 1000;

    var logoutTimer;
    var warningShown = false;
    var lastActivityTime = new Date().getTime();

    var logout = function () {
        session.rpc("/web/session/destroy", {}).then(function () {
            window.location.href = "/web/login";
        });
    };

    var resetLogoutTimer = function () {
        clearTimeout(logoutTimer);
        logoutTimer = setTimeout(function () {
            if (!warningShown) {
                showWarning();
            } else {
                logout();
            }
        }, allowedTimeout);
    };

    $(document).on('mousemove keypress', function () {
        if (session.user_has_group('base.group_portal')) {
            var currentTime = new Date().getTime();
            if (currentTime - lastActivityTime > allowedTimeout) {
                if (!warningShown) {
                    showWarning();
                }
            } else {
                resetLogoutTimer();
            }
        }
    });

    var showWarning = function () {
        warningShown = true;
        framework.blockUI();
        alert("Your session will timeout due to inactivity.");
        logout();
    };

    resetLogoutTimer();
});
