from odoo import api, fields, models,_
from odoo.exceptions import UserError,ValidationError

class StockPickingInh(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        result = super(StockPickingInh, self).button_validate()
        if self.purchase_id and self.purchase_id.estimation_id:
            if result == True:
                user_list = []
                users = self.env['res.users'].search([])
                body = _(
                    'Item is received from the %(vendor)s for the purchase order: %(mag)s ',
                    mag=self.purchase_id.name,vendor=self.partner_id.name)
                for user in users:
                    if user.has_group('project.group_project_manager'):
                        user_list.append(user)
                for mngr_user in user_list:
                    prjct = self.env['project.project'].search([('estimation_id','=',self.purchase_id.estimation_id.id)])
                    act = prjct.activity_schedule('kg_pinnacle_project.notify_delivery_project', note=body, user_id=mngr_user.id)
        return result