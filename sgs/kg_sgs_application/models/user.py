# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class Partner(models.Model):
    _inherit = 'res.users'

    product_category_ids = fields.Many2many('sgs.product.category', string='Product Category')
    kg_engineer = fields.Selection([ ('ce_engineer','Conformity Engineer'), ('senior_ce','Senior Conformity Engineer')])


    def write(self, vals):
        user_id = self._origin.id
        res = super(Partner, self).write(vals)
        if 'kg_engineer' in vals:
            conformity_engineer_group = self.env.ref('kg_sgs_application.application_engineer_access')
            senior_conformity_engineer_group = self.env.ref('kg_sgs_application.application_senior_engineer_access')
            for rec in self:
                if conformity_engineer_group:
                    conformity_engineer_group.write({
                        'users': [(3, user_id)]
                    })
                if senior_conformity_engineer_group:
                    senior_conformity_engineer_group.write({
                        'users': [(3, user_id)]
                    })

                if vals['kg_engineer'] == 'ce_engineer':
                    conformity_engineer_group.write({
                        'users': [(4, user_id)]
                    })
                elif vals['kg_engineer'] == 'senior_ce':
                    senior_conformity_engineer_group.write({
                        'users': [(4, user_id)]
                    })
                    conformity_engineer_group.write({
                        'users': [(3, user_id)]
                    })
        return res

    @api.model
    def create(self, vals):
        res = super(Partner, self).create(vals)
        user_id = res.id
        if 'kg_engineer' in vals:
            conformity_engineer_group = self.env.ref('kg_sgs_application.application_engineer_access')
            senior_conformity_engineer_group = self.env.ref('kg_sgs_application.application_senior_engineer_access')
            if conformity_engineer_group:
                conformity_engineer_group.write({
                    'users': [(3, user_id)]  # Ensure the user is removed first
                })
            if senior_conformity_engineer_group:
                senior_conformity_engineer_group.write({
                    'users': [(3, user_id)]
                })
            if vals['kg_engineer'] == 'ce_engineer':
                conformity_engineer_group.write({
                    'users': [(4, user_id)]
                })
            elif vals['kg_engineer'] == 'senior_ce':
                senior_conformity_engineer_group.write({
                    'users': [(4, user_id)]
                })
                conformity_engineer_group.write({
                    'users': [(3, user_id)]
                })
        return res


class WebsiteMenu(models.Model):
   _inherit = 'website.menu'


   def _compute_visible(self):
       """Compute menu invisible"""
       super()._compute_visible()
       for menu in self:
           if not menu.is_visible:
               return
           if menu.name == 'All Application' :
             if not self.env.user.user_has_groups(
                   'kg_sgs_application.application_senior_engineer_access'):
                menu.is_visible = False
             else:
               menu.is_visible = True
