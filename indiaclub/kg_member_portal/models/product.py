from odoo import _, api, fields, models
from datetime import datetime

from odoo.exceptions import AccessError


class ProductProduct(models.Model):
    _inherit = 'product.product'

    portal_sequence = fields.Integer('Portal Sequence', default=10)
    portal_restrict_modification = fields.Boolean('Restrict  Modify Qty in Portal', default=False,
                                                  help="If enabled, member won't be able to change the quantity when renew membership from portal.")


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    age_from = fields.Integer("Age From")
    age_to = fields.Integer("Age To")
    membership_type_ids = fields.Many2many('member.category')
    membership_type_ids_renew = fields.Many2many('member.category','membership_type_ids_renew_rel','template_id','category_id')

    membership_no_start = fields.Integer(string='Membership No From')
    membership_no_end = fields.Integer(string='Membership No To')
    is_required = fields.Boolean(string='Mandatory')
    qty_restrict_modification = fields.Boolean('Restrict  Modify Qty in Portal', default=False,
                                               help="If enabled, member won't be able to change the quantity when renew membership from portal.")

    is_penalty = fields.Boolean('Is Penalty')
    is_parent = fields.Boolean('Is Parent')
    is_both = fields.Boolean('Is Both')
    is_mnc = fields.Boolean('Is Mnc')


    has_adult_membership = fields.Boolean(
        compute="_compute_has_adult_membership", store=False
    )

    def _compute_has_adult_membership(self):
        for product in self:
            product.has_adult_membership = any(mt.is_adult for mt in product.membership_type_ids_renew)


    # @api.model
    # def create(self, vals):
    #     user = self.env.user
    #     if not (
    #             user.has_group('base.group_system') or
    #             user.has_group('account.group_account_manager')
    #     ):
    #         raise AccessError(_("You do not have permission to create products."))
    #     return super().create(vals)