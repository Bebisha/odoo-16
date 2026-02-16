from odoo import models, fields, api, _


class CRMTeamMember(models.Model):
    _inherit = 'crm.team.member'

    sales_person_ids = fields.One2many('crm.team.member.line', 'sales_person_line_id', string='Branch Line')
