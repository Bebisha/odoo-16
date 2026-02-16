#    Stranbys Info Solution. Ltd.
#    ===========================
#    Copyright (C) 2022-TODAY Stranbys Stranbys Info Solution(<https://www.stranbys.com>)
#    Author: Stranbys Info Solution(<https://www.stranbys.com>)
from odoo import api, fields, models, _

READONLY_STATES = {
    'confirmed': [('readonly', True)]
}


class SalesRevision(models.Model):
    _inherit = 'sale.order'

    revision_id = fields.Many2one('sale.order.revision', string='Revision Group', copy=False)
    revision_number = fields.Char(string='Revision Number', copy=False)
    revision_count = fields.Integer(string='Revisions', compute='_compute_revision_count')
    is_completed = fields.Boolean(string="Completed", default=True)
    revision_reason = fields.Char(string="Revision Reason")

    def _compute_revision_count(self):
        for record in self:
            record.revision_count = len(
                self.env['sale.order'].search([('revision_id', '=', self.revision_id.id), ('state', '=', 'cancel')]))

    def create_new_version(self):
        revision_id = self.revision_id
        self.state = 'cancel'
        if not revision_id:
            vals = {
                'name': self.name,
                'last_code': 0
            }
            revision_id = self.env['sale.order.revision'].create(vals)
            self.write({
                'revision_id': revision_id.id
            })

        # action = self.env.sudo().ref('stranbys_saleorder_revision.action_revision_wizard_sale_order').read()[0]
        # action['context'] = dict(
        #     self.env.context,
        #     default_order_id=self.id,
        #     default_revision_id=revision_id.id,
        #     default_next_code=revision_id.last_code + 1
        # )
        # return action
        # view_id = self.env.ref('stranbys_saleorder_revision.action_revision_wizard_sale_order').id
        # ctx = dict(
        #     # self.env.context,
        #     default_order_id=self.id,
        #     default_revision_id=revision_id.id,
        #     default_next_code=revision_id.last_code + 1
        # )
        # return {
        #     'type': 'ir.actions.act_window',
        #     'name': _('sale Order'),
        #     'res_model': 'sale.order',
        #     # 'res_id': values.id,
        #     'view_type': 'form',
        #     'view_mode': 'form',
        #     'view_id': view_id,
        #     'target': 'current',
        #     'context': {'default_order_id': self.id,
        #                 'default_revision_id': revision_id.id,
        #                 'default_next_code': revision_id.last_code + 1}
        # }

        view_id = self.env.ref('stranbys_saleorder_revision.action_sale_order_revision').id
        return {
            'type': 'ir.actions.act_window',
            'name': _('sale Order'),
            'res_model': 'sale.order.revision.wizard',
            'view_type': 'form',
            'view_mode': 'form',
            'view_id': view_id,
            'target': 'new',
            'context': {'default_order_id': self.id,
                        'default_revision_id': revision_id.id,
                        'default_next_code': revision_id.last_code + 1}
        }

    def action_view_revisions(self):
        sale_orders = self.env['sale.order'].search([('revision_id', '=', self.revision_id.id)])

        result = self.env['ir.actions.act_window']._for_xml_id('stranbys_saleorder_revision.action_view_revised_quote')
        result['domain'] = [('id', 'in', sale_orders.ids), ('state', '=', 'cancel')]
        return result

    def action_confirm(self):
        if self.revision_id:
            sale_orders = self.env['sale.order'].search([('revision_id', '=', self.revision_id.id)])
            for rec in sale_orders:
                if rec.id != self.id:
                    rec.is_completed = False
            self.is_completed = True
        return super(SalesRevision, self).action_confirm()


class SaleOrderGroup(models.Model):
    _name = 'sale.order.revision'

    name = fields.Char(string='Name', required=True)
    last_code = fields.Integer(string='Last Code')
