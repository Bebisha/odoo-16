from odoo import models, fields, exceptions


class ProjectProject(models.Model):
    _inherit = 'project.project'

    # project_approval_line_ids = fields.One2many('project.approval.line', 'project_id', ondelete='cascade', copy=False)
    is_internal = fields.Boolean(default=False, copy=False)

    def unlink(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if not res_user.has_group('kg_purchase.group_project_user_id'):
            raise exceptions.UserError("You don't have the permission to delete this Project !")
        return super(ProjectProject, self).unlink()


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def unlink(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if not res_user.has_group('kg_purchase.group_quotation_user_id'):
            raise exceptions.UserError("You don't have the permission to delete this Sale Order !")
        return super(SaleOrder, self).unlink()
