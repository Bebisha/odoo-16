from odoo import api, fields, models,_
from odoo.exceptions import UserError,ValidationError

class PurchaseOrderInh(models.Model):
    _inherit = "purchase.order"

    def button_confirm(self):
        result = super(PurchaseOrderInh, self).button_confirm()
        if self.estimation_id and self.project_rel_id:
            # user_list = []
            # users = self.env['res.users'].search([])
            body = _(
                'Purchase order: %(mag)s for the estimation %(est)s is confirmed.',
                mag=self.name,est=self.estimation_id.name)
            # for user in users:
            #     if user.has_group('project.group_project_manager'):
            #         user_list.append(user)
            # for mngr_user in user_list:
            # prjct = self.env['project.project'].search([('estimation_id','=',self.estimation_id.id)])
            prjct = self.project_rel_id
            prjct.message_post(body=body)
        return result
