from odoo import api, models, fields


class PosOrder(models.Model):
    _inherit = "pos.order"

    # @api.depends('session_id')
    # def _compute_branch_id(self):
    #     for rec in self:
    #         if rec.session_id and rec.session_id.config_id:
    #             rec.branch_id = rec.session_id.config_id.branch_id.id
    #         else:
    #             False

    pos_id = fields.Many2one('pos.config', related='session_id.config_id', string='Point of Sale', store=True)
    branches_id = fields.Many2one('res.branch', string="Branch", related="pos_id.branch_id", store=True)
    # branch_id = fields.Many2one('res.branch', string="Branch", compute="_compute_branch_id")
    # branch_id = fields.Many2one('res.branch', string="Branch", related="config_id.branch_id")

    def _prepare_invoice_vals(self):
        vals = super(PosOrder, self)._prepare_invoice_vals()
        vals['is_pos_order'] = True
        line_note_name = False
        payment_term = self.env.ref('account.account_payment_term_immediate')
        vals['invoice_payment_term_id'] = payment_term.id
        vals['desc'] = self.pos_v_name
        for line in vals['invoice_line_ids']:
            if line[2].get('display_type') == 'line_note':
                line_note_name = line[2]['name']
                vals['desc'] = vals['desc'] + line_note_name
        return vals


class PosPayment(models.Model):
    _inherit = "pos.payment"

    pos_id = fields.Many2one('pos.config', related='session_id.config_id', string='Point of Sale', store=True)
    branch_id = fields.Many2one('res.branch', string="Branch", related="pos_id.branch_id",store=True)


class PosSession(models.Model):
    _inherit = "pos.session"

    branch_id = fields.Many2one('res.branch', string="Branch", related="config_id.branch_id", store=True)

