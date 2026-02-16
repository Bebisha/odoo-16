# -*- coding: utf-8 -*-
from collections import defaultdict
from datetime import date

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SupervisorWizard(models.TransientModel):
    _name = 'supervisor.wizard'
    _description = 'Supervisor'

    event_id = fields.Many2one('event.event')
    account_id = fields.Many2one('account.account', string='Account')
    update_account = fields.Boolean(string='Update Account')
    supervisor = fields.Selection([('tarun', 'Tarun Subba'),
                               ('peter', 'Peter'),
                               ('dinesh', 'Dinesh'),
                               ('jodhvir', 'Jodhvir'),
                               ], string='Supervisor', default='', required=True)


    def action_create_invoice(self):
        """ Button action to create invoice from wizard """
        if self.event_id:
            self = self.with_context(bypass_endstage_check=True)
            self.event_id.with_context(bypass_endstage_check=True).write({'supervisor': self.supervisor})
            invoice = self.event_id.action_final_invoice(account=self.account_id)
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'account.move',
                'view_mode': 'form',
                'res_id': invoice,
                'target': 'current',
            }
