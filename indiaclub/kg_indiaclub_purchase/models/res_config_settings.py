from ast import literal_eval

from odoo import models, fields, api


class PurchaseOrderConfiguring(models.TransientModel):
    _inherit = 'res.config.settings'

    purchase_manager_ids = fields.Many2many('res.users', 'po_finance_rel', string='Purchase Manager')
    finance_manager_ids = fields.Many2many('res.users', 'po_operations_rel', string='Finance Manager')
    ceo_ids = fields.Many2many('res.users', 'po_manager_director_rel', string="Chief Executive Officer")
    fnb_ids = fields.Many2many('res.users', string="FNB")
    # show_digital_sign_po = fields.Boolean(
    #     config_parameter='kg_indiaclub_purchase.show_digital_sign_po')
    # enable_options_po = fields.Boolean(
    #     config_parameter='kg_indiaclub_purchase.enable_options_po')
    # confirm_sign_po = fields.Boolean(
    #     config_parameter='kg_indiaclub_purchase.confirm_sign_po')

    def set_values(self):
        res = super(PurchaseOrderConfiguring, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('kg_indiaclub_purchase.purchase_manager_ids', self.purchase_manager_ids.ids)
        self.env['ir.config_parameter'].sudo().set_param('kg_indiaclub_purchase.finance_manager_ids',
                                                         self.finance_manager_ids.ids)
        self.env['ir.config_parameter'].sudo().set_param('kg_indiaclub_purchase.ceo_ids', self.ceo_ids.ids)
        self.env['ir.config_parameter'].sudo().set_param('kg_indiaclub_purchase.fnb_ids', self.fnb_ids.ids)
        return res

    def get_values(self):
        sup = super(PurchaseOrderConfiguring, self).get_values()
        with_user = self.env['ir.config_parameter'].sudo()
        purchase_manager = with_user.get_param('kg_indiaclub_purchase.purchase_manager_ids')
        finance_manager = with_user.get_param('kg_indiaclub_purchase.finance_manager_ids')
        ceo_partner = with_user.get_param('kg_indiaclub_purchase.ceo_ids')
        fnb_partner = with_user.get_param('kg_indiaclub_purchase.fnb_ids')
        sup.update(purchase_manager_ids=[(6, 0, literal_eval(purchase_manager))] if purchase_manager else [],
                   finance_manager_ids=[(6, 0, literal_eval(finance_manager))] if finance_manager else [],
                   ceo_ids=[(6, 0, literal_eval(ceo_partner))] if ceo_partner else [],
                   fnb_ids=[(6, 0, literal_eval(fnb_partner))] if fnb_partner else [],
                   )
        return sup
