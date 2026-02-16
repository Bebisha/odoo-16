from odoo import _, api, fields, models, exceptions
from odoo.exceptions import ValidationError


class KGSaleOrder(models.Model):
    _inherit = 'sale.order'

    payment_id = fields.Many2one('account.payment')
    dep_renewal_id = fields.Many2one('dependent.renewal', store=True)


    @api.model
    def create(self, vals):
        partner_id = vals.get('partner_id')
        if partner_id:
            partner = self.env['res.partner'].browse(partner_id)
            # Block if customer is 'cancel' and user is NOT in system admin group
            if partner.status == 'cancel' and not self.env.user.has_group('base.group_system'):
                raise ValidationError("You cannot create a Sale Order for a Cancelled Member")
        return super(KGSaleOrder, self).create(vals)


    def create_payment(self):
        return {
            'name': _('Register Payment'),
            'res_model': 'kg.payment.register',
            'view_mode': 'form',
            'context': {'default_sale_id': self.id,
                        'default_partner_id': self.partner_id.id,
                        'default_amount': self.amount_total,
                        'default_ref': self.name,

                        },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def get_payment(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Payments',
            'view_mode': 'form',
            'res_model': 'account.payment',
            'res_id': self.payment_id.id,
            'views': [(False, 'form')],
            # 'domain': [('id', '=', self.subscript_id)],
            'context': "{'create': False}"
        }

    def action_cancel(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if not res_user.has_group('sales_team.group_sale_manager'):
            raise exceptions.UserError("You don't have the permission to cancel this Sale Order!")
        return super(KGSaleOrder, self).action_cancel()


class KGSaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    member_id = fields.Many2one('res.partner')
    member_ids = fields.Many2many('res.partner', 'rel_member', string='Members')
