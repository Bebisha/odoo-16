/** @odoo-module **/
import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
var qweb = core.qweb;

const SystrayWidget = Widget.extend({
    template: 'IconSystrayDropdown',
    events: {
        'click .o-dropdown': '_onClick',
    },
    init: function (parent, options) {
        this._super.apply(this, arguments);
        this._onClickOutsideBound = this._onClickOutside.bind(this);
    }
    start: function () {
        this._super.apply(this, arguments);
        $(document).on('click', this._onClickOutsideBound);
    },
    destroy: function () {
        this._super.apply(this, arguments);
        $(document).off('click', this._onClickOutsideBound);
    },
    _onClick: function(ev) {
        var self = this;
        let dropBox = $(ev.currentTarget.parentElement).find('#systray_notif');
        dropBox.toggle();
        $('.systray_notification').html((qweb.render("SystrayDetails")));
        ev.stopPropagation();
    },
    _onClickOutside: function(ev) {
        var dropBox = this.$('#systray_notif');
        if (!dropBox.is(ev.target) && dropBox.has(ev.target).length === 0) {
            dropBox.hide();
        }
    },
});

SystrayMenu.Items.push(SystrayWidget);
export default SystrayWidget;








//odoo.define('js_training.systray_icon', function (require) {
//    "use strict";
//
//    var SystrayMenu = require('web.SystrayMenu');
//    var Widget = require('web.Widget');
//
//    var SystrayIcon = Widget.extend({
//        template: 'SystrayIcon',
//
//        start: function () {
//            this.$('.toggle-icon').click(this._onClick.bind(this));
//            $(document).on('click', this._onOutsideClick.bind(this));
//            return this._super.apply(this, arguments);
//        },
//
//        _onClick: function (event) {
//
//            event.stopPropagation();
//            var $dropdown = this.$('.dropdown-content');
//            $dropdown.text('Icon clicked!').fadeIn('slow');
//        },
//
//        _onOutsideClick: function (event) {
//            var $dropdown = this.$('.dropdown-content');
//            if (!$dropdown.is(event.target) && $dropdown.has(event.target).length === 0) {
//                $dropdown.fadeOut('slow');
//            }
//        },
//    });
//
//    SystrayMenu.Items.push(SystrayIcon);
//
//    return SystrayIcon;
//});















///** @odoo-module **/
//import { registry } from "@web/core/registry";
//import { useService } from "@web/core/utils/hooks";
//import { Component } from "@odoo/owl";
//class SystrayIcon extends Component {
// setup() {
//   super.setup(...arguments);
//   this.action = useService("action");
//   this.textValue = "";
// }
// _onClick() {
//    // Set the text value to be displayed
//    this.textValue = "Clicked!"; // Update text value when clicked
//  }
//}
//
//}
//SystrayIcon.template = "systray_icon";
//export const systrayItem = {
// Component: SystrayIcon,
//};
//registry.category("systray").add("SystrayIcon", systrayItem,);