from odoo import models


class AccountReport(models.Model):
    _inherit = 'account.report'

    def _init_options_partner(self, options, previous_options=None):
        if not self.filter_partner:
            return
        partners = []
        if previous_options.get('partner_ids'):
            childs = self.env['res.partner'].search([('parent_customer_id', 'in', previous_options.get('partner_ids'))])
            partners = previous_options.get('partner_ids') + childs.ids

        options['partner'] = True
        options['partner_ids'] = list(set(partners)) or []
        options['partner_categories'] = previous_options and previous_options.get('partner_categories') or []
        selected_partner_ids = [int(partner) for partner in options['partner_ids']]
        selected_partners = selected_partner_ids and self.env['res.partner'].browse(selected_partner_ids) or self.env['res.partner']
        options['selected_partner_ids'] = selected_partners.mapped('name')
        selected_partner_category_ids = [int(category) for category in options['partner_categories']]
        selected_partner_categories = selected_partner_category_ids and self.env['res.partner.category'].browse(selected_partner_category_ids) or self.env['res.partner.category']
        options['selected_partner_categories'] = selected_partner_categories.mapped('name')
