from odoo import fields, models, api


class Company(models.Model):
    _inherit = 'account.move'

    @api.depends('partner_id')
    def _compute_is_po_advanced(self):
        for rec in self:
            payment = self.env['account.payment'].sudo().search(
                [('partner_id', '=', rec.partner_id.id),
                 ('company_id', '=', rec.company_id.id),
                 ('check_advance_payment', '=', True)],
                limit=1)
            rec.is_advance_paid = bool(payment)

    is_advance_paid = fields.Boolean(string="Is Advanced", default=False, copy=False, compute='_compute_is_po_advanced')

    def add_allocation(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Add Allocation',
            'view_mode': 'form',
            'res_model': 'add.allocation.wizard',
            'target': 'new',
            'context': {'default_partner_id': self.partner_id.id,
                        'default_company_id': self.company_id.id,
                        'default_move_id': self.id}
        }
