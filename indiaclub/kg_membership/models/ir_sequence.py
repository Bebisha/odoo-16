from odoo import models, fields

class IrSequenceInherit(models.Model):
    _name= 'ir.sequence'
    _inherit = ['ir.sequence', 'mail.thread', 'mail.activity.mixin']

    number_next_actual = fields.Integer(compute='_get_number_next_actual', inverse='_set_number_next_actual',
                                        string='Actual Next Number',tracking=True,
                                        help="Next number that will be used. This number can be incremented "
                                             "frequently so the displayed value might already be obsolete")