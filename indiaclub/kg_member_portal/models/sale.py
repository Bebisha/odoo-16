from odoo import _, api, fields, models,_
from datetime import datetime, timedelta


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    renewal_id = fields.Many2one('membership.renewal', store=True)
    dep_renewal_id = fields.Many2one('dependent.renewal', store=True)
    back_renewal_id = fields.Many2one('membership.renewal', store=True)

    is_portal = fields.Boolean('Portal' ,default=False)

    def get_portal_url_renewal(self, suffix=None, report_type=None, download=None, query_string=None, anchor=None):
        """
            Get a portal url for this model, including access_token.
            The associated route must handle the flags for them to have any effect.
            - suffix: string to append to the url, before the query string
            - report_type: report_type query string, often one of: html, pdf, text
            - download: set the download query string to true
            - query_string: additional query string
            - anchor: string to append after the anchor #
        """
        print(query_string,'query_string')
        self.ensure_one()
        access_url=self.access_url
        url = self.access_url + '/renewal_id/%s?access_token=%s%s%s%s%s' % (
            suffix if suffix else '',
            self._portal_ensure_token(),
            '&report_type=%s' % report_type if report_type else '',
            '&download=true' if download else '',
            query_string if query_string else '',
            '#%s' % anchor if anchor else ''
        )
        # jj
        print(url,'urllllllllllllllllllllllllllllllll')
        return url

    def cancel_orders(self):
        orders = self.env['membership.renewal'].search([])
        now = datetime.now()
        time_24_hours_ago = now - timedelta(hours=24)

        for rec in orders:
            if rec.sale_id and rec.sale_id.invoice_status != 'invoiced':
                sale_date_order = fields.Datetime.from_string(rec.sale_id.date_order)
                if sale_date_order < time_24_hours_ago:
                    rec.sale_id.action_cancel()

    def action_confirm(self):
        for order in self:
            if order.state == 'draft' and order.renewal_id and not order.is_portal:
                return {
                    'type': 'ir.actions.act_window',
                    'res_model': 'sale.order.confirmation.wizard',
                    'view_mode': 'form',
                    'view_type': 'form',
                    'target': 'new',
                    'context': {
                        'default_message': 'Confirm this quotation while renewal is in progress?'
                    }
                }

        return super(SaleOrder, self).action_confirm()

