from odoo import models, fields, _, api



class KgNotification(models.Model):
    _name = 'kg.notification'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    _description = 'Kg Notification'

    name = fields.Char('Name')
    state = fields.Selection([
        ('un_read', 'Un Read'),
        ('read', 'Read'),

    ], tracking=True ,default='un_read', string='State')
    type = fields.Selection([
        ('general', 'General Notification'),
        ('user_noti', 'User Notification'),
        ('event_noti', 'Event Notification'),

    ], default='general', string='Notification Type')

    description = fields.Text('Description')

    member_id = fields.Many2one('res.partner','Member')
