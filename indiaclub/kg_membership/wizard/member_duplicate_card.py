from odoo import _, api, fields, models
from datetime import datetime


class DuplicateCardWizard(models.TransientModel):
    _name = 'member.duplicate.card.wizard'

    member_id = fields.Char(string='Member')
    issuance_date = fields.Date(string='Issuance Date')
    card_type = fields.Selection([
        ('duplicate', 'Duplicate'),
        ('lost', 'Lost'),
        ('new', 'New'), ], string='Card Type')
    reason = fields.Char(string='Reason')

    def action_open_wizard(self):
        member_wizard = self.create({})
        return member_wizard.action_submit()

    def action_submit(self):
        # wizard = self.env['test.model.wizard'].create({
        #
        #     'test_field': self.name
        # })
        return {

            'name': _('Membership Wizard'),

            'type': 'ir.actions.act_window',

            'res_model': 'member.duplicate.card.wizard',

            'view_mode': 'form',

            # 'res_id': wizard.id,

            'target': 'new'
            }
