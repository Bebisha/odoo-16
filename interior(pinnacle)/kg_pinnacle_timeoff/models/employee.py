# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class InhEmployee(models.Model):
    _inherit = 'hr.employee'
    _description = 'Inherit Leave Type'

    religion = fields.Selection(
        [('islam', 'Islam'), ('hindu', 'Hindu'), ('christian', 'Christian'), ('other', 'Other')])
    is_hajj_performed = fields.Boolean(default=False)
    grade_id = fields.Many2one('hr.payroll.structure.type', related='contract_id.structure_type_id', )
    second_approver = fields.Many2many('res.users', string='Second Approver',
                                       domain=lambda self: [
                                           ('groups_id', 'in', self.env.ref('hr_holidays.group_hr_holidays_user').id)])

    # is_allow = fields.Boolean()

    class HrEmployeePublic(models.Model):
        _inherit = 'hr.employee.public'

        second_approver = fields.Many2many('res.users', string='Second Approver', related="employee_id.second_approver",
                                           domain=lambda self: [
                                               ('groups_id', 'in',
                                                self.env.ref('hr_holidays.group_hr_holidays_user').id)])
