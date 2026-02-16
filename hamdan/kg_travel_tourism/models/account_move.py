from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    enquiry_id = fields.Many2one('sale.enquiry', string="Enquiry", help="Enquiry linked with sale order")
    ticket_type = fields.Selection(related='enquiry_id.ticket_type')
    is_travel_tourism = fields.Boolean('IsTravelTourism', compute='compute_is_travel_tourism', help="IsTravelTourism",
                                       store=True)
    invoice_bill_vat_id = fields.Many2one('account.tax', string='Invoice Bill Vat')
    is_credit_customer = fields.Boolean(related='partner_id.is_credit_customer', default=False)
    ref = fields.Char(string='Reference', copy=False, tracking=True, states={'posted': [('readonly', True)]})
    sale_id = fields.Many2one('sale.order')
    cash_deposit_id = fields.Many2one("cash.deposit", ondelete="cascade")


    def action_post(self):
        res = super(AccountMove, self).action_post()
        for rec in self:
            for line in rec.invoice_line_ids:
                if not line.ticket_reference and self.enquiry_id and self.enquiry_id.ticket_type != 'rental':
                    raise UserError(_("Please Update the ticket reference"))
        return res

    @api.onchange('invoice_bill_vat_id', 'invoice_line_ids')
    def onchange_invoice_bill_vat_id(self):
        for rec in self.invoice_line_ids:
            if self.invoice_bill_vat_id:
                rec.tax_ids = [(6, 0, self.invoice_bill_vat_id.ids)]

    @api.depends('company_id')
    def compute_is_travel_tourism(self):
        """Function to determine whether company is travel & tourism"""
        for rec in self:
            rec.is_travel_tourism = False
            if rec.company_id.travel_tourism:
                rec.is_travel_tourism = True


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    @api.model
    def default_get(self, default_fields):
        res = super(AccountMoveLine, self).default_get(default_fields)
        enquiry_id = False
        if self._context.get('enquiry_id'):
            enquiry_id = self._context.get('enquiry_id')
        res.update({'enquiry_id': enquiry_id})
        return res

    enquiry_id = fields.Many2one('sale.enquiry', readonly=False, string="Enquiry",
                                 help="Enquiry linked with sale order")
    flight_ticket_id = fields.Many2one('flight.ticket', string="Flight", help='Details of flight tickets')
    bus_ticket_id = fields.Many2one('bus.ticket', string="Bus", help='Details of bus tickets')
    ticket_reference = fields.Char("Ticket Reference", help="Reference of ticket cancellation")
    rental_id = fields.Many2one('rental.order', string='Rental Order')
    rental_vehicle_no = fields.Char('Vehicle Reg.')
