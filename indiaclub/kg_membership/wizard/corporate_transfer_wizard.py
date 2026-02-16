from collections import defaultdict

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class CorporateTransfer(models.TransientModel):
    _name = 'corporate.transfer.wizard'
    _description = 'Corporate Transfer'

    type = fields.Selection([('replace','Replace Member'),('add','Add Member')], string='Type',default='add')
    existing_members_ids = fields.One2many('corporate.partner.line','corporate_line_id',string='Existing Members of this Corporate')
    replace_member_id = fields.Many2one('res.partner',string='Replace With')
    add_member_id = fields.Many2one('res.partner',string='Add Member')
    membership_no = fields.Char(related='add_member_id.membership_no')
    membership_num = fields.Char(related='replace_member_id.membership_no')
    transfer_id = fields.Many2one('res.partner')
    status = fields.Selection([('active', 'Active'),
                               ('transfer', 'Transferred'),
                               ('sexpire', 'Inactive'),
                               ('cancel', 'Cancelled'),
                               ], string='Status',related='add_member_id.status')
    status_1 = fields.Selection([('active', 'Active'),
                               ('transfer', 'Transferred'),
                               ('sexpire', 'Inactive'),
                               ('cancel', 'Cancelled'),
                               ], string='Status',related='replace_member_id.status')




    @api.onchange('type')
    def onchange_type(self):
        self.existing_members_ids = False

        member_vals = []

        for line in self.transfer_id.child_ids:
            member_vals.append(
                    (0, 0, {
                        'partner_id': line,
                        'membership_no':line.membership_no,
                        'status':line.status,

                    }),
                )
        self.existing_members_ids = member_vals


    def action_create_transfer(self):
        if self.type == 'replace':
            selected_partners = []

            for line in self.existing_members_ids:
                if line.is_select:
                    selected_partners.append(line.partner_id)
            if len(selected_partners) > 1:
                raise ValidationError(_("Only one member can be replaced at a time."))
            if not selected_partners:
                raise ValidationError(_("Please select at least one existing member."))
            if not self.replace_member_id:
                raise ValidationError(_("Please choose a member to replace with."))

            for partner in selected_partners:
                member_transfer = self.env['member.corporate.transfer'].create({
                    'member_id': self.replace_member_id.id,
                    'new_member_id': self.replace_member_id.membership_no,
                    'new_corporate_id': self.transfer_id.id,
                    'old_member_id': partner.membership_no,
                    'old_member_name_id': partner.id,
                    'max_nos_allowed':self.transfer_id.max_no_allowed
                })
        else:
            member_transfer = self.env['member.corporate.transfer'].create({
                'member_id': self.add_member_id.id,
                'new_member_id': self.add_member_id.membership_no,
                'new_corporate_id': self.transfer_id.id,
                'max_nos_allowed': self.transfer_id.max_no_allowed

            })



class CorporateTransferLine(models.TransientModel):
    _name = 'corporate.partner.line'
    _description = 'Corporate Transfer Line'

    partner_id = fields.Many2one('res.partner',string="Existing Member")
    # partner_ids = fields.One2many('res.partner',compute='compute_partners')
    corporate_line_id = fields.Many2one('corporate.transfer.wizard')
    is_select = fields.Boolean('Select')
    membership_no = fields.Char(string="Membership No")
    status = fields.Selection([('active', 'Active'),
                               ('transfer', 'Transferred'),
                               ('sexpire', 'Inactive'),
                               ('cancel', 'Cancelled'),
                               ], string='Status')