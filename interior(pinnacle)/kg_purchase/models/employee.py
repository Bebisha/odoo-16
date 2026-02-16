from odoo import models, fields, exceptions


class Employee(models.Model):
    _inherit = 'hr.employee'

    def unlink(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if not res_user.has_group('kg_purchase.group_employee_user_id'):
            raise exceptions.UserError("You don't have the permission to delete this Employee !")
        return super(Employee, self).unlink()


class Fleet(models.Model):
    _inherit = 'fleet.vehicle'

    def unlink(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if not res_user.has_group('kg_purchase.group_fleet_user_id'):
            raise exceptions.UserError("You don't have the permission to delete this Fleet !")
        return super(Fleet, self).unlink()


class CrmEstimation(models.Model):
    _inherit = 'crm.estimation'

    def unlink(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if not res_user.has_group('kg_purchase.group_estimation_user_id'):
            raise exceptions.UserError("You don't have the permission to delete this Estimation !")
        return super(CrmEstimation, self).unlink()
