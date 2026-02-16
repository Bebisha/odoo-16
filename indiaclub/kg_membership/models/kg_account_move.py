from odoo import _, api, fields, models
class KGAccountMoveLine(models.Model):
    _inherit = 'account.move.line'
    _order = "sl_no"

    sequence = fields.Integer(compute='_compute_sequence', store=True, readonly=False, precompute=True)
    sl_no = fields.Integer(string='Sequence')
    member_id = fields.Many2one('res.partner','Member')
    member_ids = fields.Many2many('res.partner','rel_member_id' ,string='Members')


    @api.depends('display_type')
    def _compute_sequence(self):
        seq_map = {
            'tax': 0,
            'rounding': 1,
            'payment_term': 2,
        }
        for line in self:
            line.sequence = seq_map.get(line.display_type, 1)