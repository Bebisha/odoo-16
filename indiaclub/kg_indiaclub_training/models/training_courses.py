from odoo import models, fields, api, _
from odoo.exceptions import UserError


class KGTrainingCourses(models.Model):
    _name = 'kg.training.courses'
    _description = 'Training Courses'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string='Course', tracking=True)
    company_name = fields.Many2one('res.company', default=lambda self: self.env.user.company_id, string='Company')

    @api.constrains('name')
    def _constrains_name(self):
        for rec in self:
            if rec.name:
                name_id = self.env['kg.training.courses'].search([('name', '=', rec.name)])
                if len(name_id) > 1:
                    raise UserError(_('Training Courses Should Be Unique'))
