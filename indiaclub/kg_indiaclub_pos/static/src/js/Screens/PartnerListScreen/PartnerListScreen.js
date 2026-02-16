odoo.define('kg_indiaclub_pos.PartnerListScreen', function(require) {
    'use strict';

    const PartnerListScreen = require('point_of_sale.PartnerListScreen');
    const Registries = require('point_of_sale.Registries');
    const session = require('web.session');

    const KGPartnerListScreen = PartnerListScreen =>
        class extends PartnerListScreen {
            async getNewPartners() {
            let domain = [];
            const limit = 30;
            if(this.state.query) {
                domain = ['&',['status', '=', 'active'], '|', '|', ["name", "ilike", this.state.query + "%"],
                               ["parent_name", "ilike", this.state.query + "%"],["membership_no", "ilike", this.state.query + "%"]];
            }
            const result = await this.env.services.rpc(
                {
                    model: 'pos.session',
                    method: 'get_pos_ui_res_partner_by_params',
                    args: [
                        [odoo.pos_session_id],
                        {
                            domain,
                            limit: limit,
                            offset: this.state.currentOffset,
                        },
                    ],
                    context: this.env.session.user_context,
                },
                {
                    timeout: 3000,
                    shadow: true,
                }
            );
            return result;
        }
        };

    Registries.Component.extend(PartnerListScreen, KGPartnerListScreen);

    return PartnerListScreen;
});
