from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class KGTrainingSlots(models.Model):
    _name = 'kg.training.slots'
    _description = 'Training Slots'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string='Slot', compute='get_slot', store=True, default='', required=True, tracking=True)
    company_id = fields.Many2one(comodel_name='res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    time_from = fields.Char(string='Time From')
    time_to = fields.Char(string='Time To')
    from_time = fields.Float(string='Time From')
    to_time = fields.Float(string='Time To')

    @api.depends('from_time', 'to_time')
    def get_slot(self):
        for rec in self:
            if rec.from_time and rec.to_time:
                if rec.from_time > rec.to_time:
                    raise ValidationError(_('Start Time must be less than End Time'))
                else:
                    s1 = str('{0:02.0f}:{1:02.0f}'.format(*divmod(rec.from_time * 60, 60)))
                    s2 = str('{0:02.0f}:{1:02.0f}'.format(*divmod(rec.to_time * 60, 60)))
                    rec.name = str(s1) + '-' + str(s2)

    @api.constrains('name')
    def _constrains_name(self):
        for rec in self:
            if rec.name:
                name_id = self.env['kg.training.slots'].search([('name', '=', rec.name)])
                if len(name_id) > 1:
                    raise UserError(_('Already There This Slot!'))
