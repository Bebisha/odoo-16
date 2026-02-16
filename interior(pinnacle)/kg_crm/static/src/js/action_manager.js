/** @odoo-module */

import { registry } from "@web/core/registry";
import { download } from "@web/core/network/download";
import framework from 'web.framework';
import session from 'web.session';

registry.category("ir.actions.report handlers").add("report_project_xlsx", async (action) => {
    if (action.report_type === 'report_project_xlsx') {
        framework.blockUI();
        var def = $.Deferred();
        session.get_file({
            url: '/registration/sheet',
            data: action.data,
            success: def.resolve.bind(def),
            error: (error) => this.call('crash_manager', 'rpc_error', error),
            complete: framework.unblockUI,
        });
        return def;
    }
console.log("AAAAAAA")
});

