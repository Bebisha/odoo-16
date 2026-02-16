import pytz

from datetime import datetime

from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class SelectEcomOrder(models.TransientModel):
    _name = 'select.ecom.order'
    _description = 'Select Ecom Orders'

    def _get_default_date_from(self):
        user_tz = self.env.user.tz
        local_zone = pytz.timezone(user_tz)
        start_date = fields.Datetime.from_string(datetime.now().replace(hour=0, minute=0, second=0, microsecond=0))
        display_date_result = datetime.strftime(local_zone.localize(datetime.strptime(str(start_date), DEFAULT_SERVER_DATETIME_FORMAT)).astimezone(
                pytz.utc), "%Y-%m-%d %H:%M:%S")
        return display_date_result

    def _get_default_date_to(self):
        user_tz = self.env.user.tz
        local_zone = pytz.timezone(user_tz)
        start_date = fields.Datetime.from_string(datetime.now().replace(hour=23, minute=59, second=59, microsecond=0))
        display_date_result = datetime.strftime(local_zone.localize(datetime.strptime(str(start_date), DEFAULT_SERVER_DATETIME_FORMAT)).astimezone(
                pytz.utc), "%Y-%m-%d %H:%M:%S")
        return display_date_result

    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)
    ecom_bulk_id = fields.Many2one('ecom.bulk.pay')
    ecom_order_ids = fields.Many2many('ecom.orders', domain="[('payment_generated', '=', False), ('order_status', '=', 'accounted')]")

    def action_unselect(self):
        self.ecom_order_ids.write({'select_order': False})
        return {
            'type': 'ir.actions.act_window',
            'name': 'Select Ecom Orders to Pay',
            'view_mode': 'form',
            'res_model': 'select.ecom.order',
            'target': 'new',
            'context': {
                'default_ecom_bulk_id': self.ecom_bulk_id.id,
                'default_date_from': self.date_from,
                'default_date_to': self.date_to,
                'default_ecom_order_ids': self.ecom_order_ids.ids,
            }
        }

    @api.onchange('date_to', 'date_from')
    def onchange_dates(self):
        exist_lines = self.ecom_bulk_id.ecom_order_ids
        domain = [('payment_generated', '=', False), ('order_status', '=', 'accounted')]
        if self.date_from:
            domain.append(('sold_on', '>=', self.date_from))
            # domain.append(('date_placed', '>=', self.date_from))
        if self.date_to:
            domain.append(('sold_on', '<=', self.date_to))
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise UserError(_("End date should be greater than start date!"))
            ecom_orders = self.env['ecom.orders'].search(domain)
            # if not ecom_orders:
            #     raise UserError(_("There is no records to show."))
            ecom_orders.select_order = True
            self.ecom_order_ids = ecom_orders.filtered(lambda x: x.ecom_payment_gateway_id.settlement_id and x.id not in exist_lines.ids).ids

    def action_add(self):
        selected_orders = self.ecom_order_ids.filtered(lambda x: x.select_order)
        self.ecom_bulk_id.ecom_order_ids |= selected_orders
