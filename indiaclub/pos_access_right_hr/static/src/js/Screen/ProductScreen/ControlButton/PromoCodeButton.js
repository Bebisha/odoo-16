/** @odoo-module **/

import { PromoCodeButton } from "@pos_loyalty/js/ControlButtons/PromoCodeButton";
import { patch } from "@web/core/utils/patch";
import { useListener } from "@web/core/utils/hooks";

const _superSetup = PromoCodeButton.prototype.setup;

patch(PromoCodeButton.prototype, "my_custom_patch_hr", {
    setup() {
        _superSetup.call(this);
        useListener('click', this.onClick);

    },

     get disablePromoCode() {
        const pos = this.env.pos;


        if (!pos.config.module_pos_hr) {
            return false;
        }

        const cashier = pos.get_cashier();
        const cashierId = cashier?.id || pos.pos_session?.employee_id?.[0];

        const sessionAccess = pos.session_access?.find(
            access => access.employee_id?.[0] === cashierId || access.id === cashierId
        );
        const shouldDisable = !!sessionAccess?.disable_promo_code;
        return shouldDisable;
    }
});
