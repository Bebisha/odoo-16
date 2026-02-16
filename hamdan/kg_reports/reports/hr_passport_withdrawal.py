# -*- coding: utf-8 -*-

from odoo import models


class PassportWithdrawal(models.Model):
    _inherit = 'hr.passport.withdrawal'

    def check_gm_group(self):
        res = []
        manager_details = {}
        for rec in self:
            if rec.employee_designation_id.is_hr:
                hr = self.env['hr.employee'].search([('job_id', '=', rec.employee_designation_id.id)], limit=1)
                manager_details.update({'hr_manager': hr.name})
            else:
                manager_details.update({'hr_manager':""})

            if rec.company_id:
                gm = self.env.ref('kg_base.hamdan_group_gm')
                count = 0
                for user in gm.users:
                    if user.company_id.id == self.company_id.id and user.state == 'active':
                        count += 1
                        if count == 1:
                            manager_details.update({'divisional_manager': user.name})
            if not manager_details.get('divisional_manager'):
                manager_details.update({'divisional_manager': ""})

        res.append(manager_details)
        return res
