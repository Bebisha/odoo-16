/** @odoo-module **/

import { TaxTotalsComponent } from "@account/components/tax_totals/tax_totals";
import { formatMonetary } from "@web/views/fields/formatters";
import { patch } from "@web/core/utils/patch";

patch(TaxTotalsComponent.prototype, "my_custom_patch", {
    formatData() {
        const props = this.props;  // <-- use this.props
        let totals = JSON.parse(JSON.stringify(props.value));
        const currencyFmtOpts = {
            currencyId: props.record.data.currency_id && props.record.data.currency_id[0],
        };
        console.log(props, "patched tax totals");

        let amount_untaxed = totals.amount_untaxed;
        let amount_tax = 0;
        let subtotals = [];

        for (let subtotal_title of totals.subtotals_order) {
            let amount_total = amount_untaxed + amount_tax;
            subtotals.push({
                name: subtotal_title,
                amount: amount_total,
                formatted_amount: formatMonetary(amount_total, currencyFmtOpts),
            });

            let group = totals.groups_by_subtotal[subtotal_title];
            for (let i in group) {
                amount_tax += group[i].tax_group_amount;
            }
        }

        totals.subtotals = subtotals;

        let rounding_amount = (totals.display_rounding && totals.rounding_amount) || 0;
        let amount_total = amount_untaxed + amount_tax + rounding_amount;

        totals.amount_total = amount_total;
        if (Math.round(Math.abs(amount_total)) == 0.0){
           totals.formatted_amount_total = formatMonetary(Math.round(amount_total), currencyFmtOpts);
        }else{
            totals.formatted_amount_total = formatMonetary(amount_total, currencyFmtOpts);
        }


        for (let group_name of Object.keys(totals.groups_by_subtotal)) {
            let group = totals.groups_by_subtotal[group_name];
            for (let key in group) {
                group[key].formatted_tax_group_amount = formatMonetary(
                    group[key].tax_group_amount,
                    currencyFmtOpts
                );
                group[key].formatted_tax_group_base_amount = formatMonetary(
                    group[key].tax_group_base_amount,
                    currencyFmtOpts
                );
            }
        }

        this.totals = totals;
    },
});
