from odoo import api, fields, models, _
from odoo.exceptions import UserError


class EntryBatchPost(models.TransientModel):
    _name = 'entry.batch.post'
    _description = 'Entry batch Post'

    date_from = fields.Datetime(string="Date From", required=False)
    date_to = fields.Datetime(string="Date To", required=False)
    move_ids = fields.Many2many('account.move')

    @api.onchange('date_to')
    def action_fetch(self):
        domain = [('state', '=', 'draft')]
        if self.date_from:
            domain.append(('date', '>=', self.date_from))

        if self.date_to:
            domain.append(('date', '<=', self.date_to))
        if self.date_from or self.date_to:
            moves = self.env['account.move'].search(domain)
            if not moves:
                raise UserError(_("There is no records to show."))
            self.move_ids = moves.ids

    def action_post(self):
        self.move_ids.action_post()
