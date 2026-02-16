odoo.define('kg_sgs_application.TimerWidget', function (require) {
    "use strict";

    const { Component } = owl;
    const { useState } = owl.hooks;
    const { xml } = owl.tags;

    class TimerWidget extends Component {
        static template = 'kg_sgs_application.TimerTemplate';

        constructor() {
            super(...arguments);
            this.state = useState({
                isPlaying: false,
                time: '00:00:00'
            });
        }

        startTimer() {
            this.state.isPlaying = true;
            console.log("Timer started");
        }

        pauseTimer() {
            this.state.isPlaying = false;
            console.log("Timer paused");
        }

        restartTimer() {
            this.state.time = '00:00:00';
            this.state.isPlaying = false;
            console.log("Timer restarted");
        }
    }

    owl.registry.TimerWidget = TimerWidget;

    return TimerWidget;
});
