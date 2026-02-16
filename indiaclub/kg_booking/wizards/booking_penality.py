from odoo import models, fields, api, _
from odoo.exceptions import UserError

class BookingPenalityWizard(models.TransientModel):
    _name = 'booking.penality'


    penality_amount = fields.Float(string="Penality Amount")
    booking_id= fields.Many2one('member.approval')
    booking= fields.Char(string='Booking reference')
    member_id = fields.Many2one('res.partner')


    def action_create_penality(self):
        amount = self.env['member.approval'].search([('name','=',self.booking)])
        amount.write({'penality_amount':self.penality_amount})

