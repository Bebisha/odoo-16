from odoo import models, fields, api
from odoo import exceptions, _
from odoo.exceptions import Warning


class CashFlowNew(models.TransientModel):
    _name = 'booking.cancel'
    _description = 'Booking cancellation wizard'

    reason = fields.Text(string="Reason", required=True)
    booking_id = fields.Many2one('property.booking', string="Booking")

    def confirm(self):
        """Confirm  the cancellation of the booking"""
        if self.booking_id:
            remarks = self.reason
            self.booking_id.write({'state': 'cancel', 'cancellation_reason': remarks})
            if self.booking_id.unit_ids:
                for rec in self.booking_id.unit_ids:
                    rec.write({'state': 'vacant'})
