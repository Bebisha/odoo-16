from odoo import _, api, fields, models

import logging

from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class ResCorporate(models.Model):
    _inherit = 'res.partner'

    active_child_ids = fields.One2many('res.partner', 'parent_id', string='Contact', domain=[('status', '=', 'active')])
    inactive_child_ids = fields.One2many('res.partner', 'parent_id', string='Contact', domain=[('status', '=', 'sexpire')])


    corporate_type = fields.Selection([('corporate', 'Corporate'),
                                       ('employer', 'Employer'),
                                       ], string='Type',tracking=True)
    corporate_id = fields.Many2one('res.partner', 'Corporate',tracking=True)
    transfer_child_ids = fields.One2many('res.partner', 'parent_id', string='Contact', domain=[('status', '=', 'transfer')],compute='_compute_transfer_child_ids')
    cancel_child_ids = fields.One2many('res.partner', 'parent_id', string='Contact', domain=[('status', '=', 'cancel')])

    employer_partner_id = fields.Many2one('res.partner', "Employer " ,tracking=True)
    corporate_count = fields.Integer('Corporate Count', default=0 ,tracking=True)
    max_no_allowed = fields.Integer(string=' Maximum Nos Allowed',default=5 ,tracking=True)
    history_ids = fields.One2many('corporate.partner.history', 'corporate_id', string='Transfer History', )

    @api.depends('corporate_id')
    def _compute_transfer_child_ids(self):
        for record in self:
            record.transfer_child_ids = self.env['res.partner'].search([
                ('corporate_id', '=', record.id),
                ('status', '=', 'transfer'),
                ('parent_id', '=', False),
            ])




    @api.onchange('corporate_id')
    def onchange_corporate(self):
        if not self.corporate_id:
            return {}

        return {'domain': {'employer_partner_id': [
            ('id', 'in', self.corporate_id.child_ids.ids),
        ]}}

    @api.onchange('corporate_id')
    @api.depends('corporate_id')
    def onchange_corporate_id(self):
        for i in self:
            if i.corporate_id and i.status == 'active':
                i.parent_id = i.corporate_id.id
            else:
                if not i.status == 'active':
                    i.parent_id = False

    @api.onchange('corporate_id')
    def onchange_corporate(self):
        if self.corporate_id:
            corporate = self.env['res.partner'].search(
                [('corporate_id', '=', self.corporate_id.id),('status','=','active')])
            count = len(corporate)
            no_allowed = self.corporate_id.max_no_allowed
            if count > no_allowed:
                raise ValidationError(_("Limit for creating corporate member exceeds"))

    def action_transfer(self):
        return {
            'name': _('Corporate Transfer'),
            'res_model': 'corporate.transfer.wizard',
            'view_mode': 'form',
            'context': {'default_transfer_id': self.id,
                        },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def action_view_transfer(self):
        return {
            'name': ' Corporate Transfer',
            'domain': [('new_corporate_id', '=', self.id), ('state', 'in', ['approve','draft'])],
            'view_mode': 'tree,form',
            'res_model': 'member.corporate.transfer',
            'type': 'ir.actions.act_window',
            'context': {'create': False,
                        }
        }

    @api.model
    def get_default_member_no(self, partner_id):
        if partner_id:
            partner = self.browse(partner_id)
            return {
                'partner_id': partner_id,
                'membership_no': partner.membership_no,
                'partner_name': partner.name if partner.name else ''
            }
        return {}



class CorporateTransferHistory(models.Model):
    _name = 'corporate.partner.history'


    corporate_id = fields.Many2one('res.partner')

    new_member_id = fields.Many2one('res.partner','New member')
    old_member_id = fields.Many2one('res.partner','Transferred member')
    new_member_no = fields.Char('No')
    old_member_no = fields.Char('No')
    transferred_date = fields.Datetime('Transferred Date')


