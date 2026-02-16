/** @odoo-module */

import { AnalyticDistribution } from '@analytic/components/analytic_distribution/analytic_distribution';
import { patch } from '@web/core/utils/patch';
var rpc = require('web.rpc');

patch(AnalyticDistribution.prototype, 'analytic_distribution_amount_widget.AnalyticDistributionAmountWidget', {
    /**
    * @override
    */

    async formatData(nextProps) {
        const data = nextProps.value;
        var amount_total = this.props.record.data.price_subtotal;
        const analytic_account_ids = [...new Set(Object.keys(data).map((id) => parseInt(id)))];
        const records = analytic_account_ids.length ? await this.fetchAnalyticAccounts([["id", "in", analytic_account_ids]]) : [];
        let widgetData = Object.assign({}, ...this.allPlans.map((plan) => ({[plan.id]: {...plan, distribution: []}})));
        records.map((record) => {
            if (!widgetData[record.root_plan_id[0]]) {
                // plans might not have been retrieved
                widgetData[record.root_plan_id[0]] = { distribution: [] }
            }
            widgetData[record.root_plan_id[0]].distribution.push({
                analytic_account_id: record.id,
                percentage: data[record.id],
                amount: data[record.id + "_amount"] ? data[record.id + "_amount"] : amount_total,
                id: this.nextId++,
                group_id: record.root_plan_id[0],
                analytic_account_name: record.display_name,
                color: record.color,
            });
        });

        this.state.list = widgetData;
        if (records.length < Object.keys(data).length) {
            // analytic accounts were not found for some keys in the json data, they may have been deleted
            // save the json without them
            this.save();
        }
    },

    async amountChanged(dist_tag, ev) {
        dist_tag.amount = this.parse(ev.target.value);
        var amountRemainder = this.amountRemainderByGroup(dist_tag.group_id);
        if (dist_tag.amount < 0 || isNaN(dist_tag.amount) || dist_tag.amount == "" || amountRemainder == 0) {
            dist_tag.amount = this.amountRemainderByGroup(dist_tag.group_id);
            dist_tag.percentage = (dist_tag.amount * 100) / this.props.record.data.price_subtotal;
        }
        if (dist_tag.amount > this.props.record.data.price_subtotal){
            dist_tag.amount = this.props.record.data.price_subtotal;
            dist_tag.percentage = (dist_tag.amount * 100) / this.props.record.data.price_subtotal;
        }
        if (dist_tag.amount > 0) {
            dist_tag.percentage = (dist_tag.amount * 100) / this.props.record.data.price_subtotal;
        }
        if (this.amountRemainderByGroup(dist_tag.group_id)) {
            this.setFocusSelector(`#plan_${dist_tag.group_id} .incomplete .o_analytic_account_name`);
        }
        this.autoFill();
    },

    amountRemainderByGroup(id) {
        return Math.min(this.props.record.data.price_subtotal - this.amountSumByGroup(id), this.props.record.data.price_subtotal);
    },

    amountSumByGroup(group_id) {
        var total_sum = 0;
        this.listReadyByGroup(group_id).map((dist_tag) => {
            total_sum += parseFloat(dist_tag.amount);
        });
        if (total_sum > this.props.record.data.price_subtotal) {
            total_sum = this.props.record.data.price_subtotal;
        }
        return total_sum;
    },

    get listForJson() {
        let res = {};
        this.listReady.map(({analytic_account_id, percentage}) => {
            res[parseInt(analytic_account_id)] = percentage;
        });
        this.listReady.map(({analytic_account_id, amount}) => {
            res[analytic_account_id + "_amount"] = amount;
        });
        return res;
    },

    newTag(group_id) {
        return {
            id: this.nextId++,
            group_id: group_id,
            analytic_account_id: null,
            analytic_account_name: "",
            percentage: this.remainderByGroup(group_id),
            amount: this.amountRemainderByGroup(group_id),
            color: this.list[group_id].color,
        }
    },

    async percentageChanged(dist_tag, ev) {
        dist_tag.percentage = this.parse(ev.target.value);
        dist_tag.amount = (dist_tag.percentage * this.props.record.data.price_subtotal) / 100;
        if (this.remainderByGroup(dist_tag.group_id)) {
            this.setFocusSelector(`#plan_${dist_tag.group_id} .incomplete .o_analytic_account_name`);
        }
        this.autoFill();
    }

});
