odoo.define('kg_sgs_application.TimerWidget', function (require) {
    "use strict";

    const { Component } = owl;
    const { useState } = owl.hooks;
    const { xml } = owl.tags;

    class TimerWidget extends Component {
        static template = 'kg_sgs_application.TimerTemplate'; // Fully qualified template name

        constructor() {
            super(...arguments);
            this.state = useState({
                isPlaying: false,
                time: '00:00:00'
            });
        }

        // Timer start function
        startTimer() {
            this.state.isPlaying = true;
            console.log("Timer started");
        }

        // Timer pause function
        pauseTimer() {
            this.state.isPlaying = false;
            console.log("Timer paused");
        }

        // Restart timer
        restartTimer() {
            this.state.time = '00:00:00';
            this.state.isPlaying = false;
            console.log("Timer restarted");
        }
    }

    // Register widget with Odoo's Owl framework
    owl.registry.TimerWidget = TimerWidget;

    return TimerWidget;
});
