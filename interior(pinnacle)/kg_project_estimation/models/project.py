from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class PurchaseOrderInh(models.Model):
    _inherit = 'project.project'

    variation_id = fields.Many2one('crm.estimation', "Variation")
    variation_ids = fields.Many2many('crm.estimation', 'estimation_variation__ids_rel', string="Variation Ids")

    def action_view_itemlines(self):
        """View item lines"""
        action = self.env.ref("kg_crm.action_crm_estimation_preliminaries").sudo().read()[0]
        # line_ids = [line.id for cat_line in self.category_line_ids for line in
        #             (cat_line.item_line_ids + self.variation_category_line_ids.item_line_ids)]
        line_ids = []
        for line in self.category_line_ids:
            line_ids += line.item_line_ids.ids
        for line in self.variation_category_line_ids:
            line_ids += line.item_line_ids.ids
        if not line_ids:
            raise ValidationError(('No items are linked yet...'))
        action.update({'context': {'is_button_visible': True}, 'domain': [('id', 'in', line_ids)]})
        return action

    def create_variation(self):
        if self.estimation_id:
            variation = self.env['crm.estimation'].create({'partner_id': self.estimation_id.partner_id.id,
                                                           'is_variation': True,
                                                           'template_id': self.estimation_id.template_id.id,
                                                           'project_id': self.id})
            # self.variation_id = variation.id
            self.variation_ids = [(4, variation.id)]
            self.estimation_id.variation_count += 1
            if variation.is_variation:
                if variation.name or not variation.name == _('New'):
                    variation.name = self.estimation_id.name + '/V' + str(self.estimation_id.variation_count) or _(
                        'New')

    def action_open_estimation_variation(self):
        return {
            'name': 'Estimation Variation',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'crm.estimation',
            'domain': [('is_variation', '=', True), ('project_id', '=', self.id)],
            'target': 'current'
        }

    def action_purchase_details(self):
        """ action to return purchase details wizard """
        return {
            'name': _('Purchase Details'),
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.details.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_project_id': self.id, 'default_is_purchase_details': True}
        }

    def action_estimation_category(self):
        """ action to return Estimation Category wizard """
        # variation = self.env['estimation.category.line'].search(
        #     [('estimation_id.is_variation', '=', True), ('estimation_id.project_id', '=', self.id)])

        category_query = """
                         SELECT *
                         FROM estimation_category_line
                         WHERE estimation_id IN (
                             SELECT id
                             FROM crm_estimation
                             WHERE is_variation = FALSE
                             AND project_id = %s
                        )
                        """
        self.env.cr.execute(category_query, (self.id,))
        cat_records = self.env.cr.dictfetchall()
        category_ids = [record['id'] for record in cat_records]

        variation_query = """
                          SELECT *
                          FROM estimation_category_line
                          WHERE estimation_id IN (
                              SELECT id
                              FROM crm_estimation
                              WHERE is_variation = TRUE
                              AND project_id = %s
                          )
                          """
        self.env.cr.execute(variation_query, (self.id,))
        var_records = self.env.cr.dictfetchall()
        variation_ids = [record['id'] for record in var_records]

        return {
            'name': _('Estimation'),
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.details.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_project_id': self.id,
                        'default_is_purchase_details': False,
                        'default_category_line_ids': [(6, 0, category_ids)],
                        'default_variation_category_line_ids': [(6, 0, variation_ids)]}
        }
