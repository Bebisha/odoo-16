from odoo import models, fields, api, _
from odoo.exceptions import UserError

class BookingReportWizard(models.TransientModel):
    _name = 'booking.report'

    name = fields.Char(string='Name')
    game_id = fields.Many2one('sports.activity',string='Sports')
    court_id = fields.Many2one('sports.court',string='Courts')
    membership_no = fields.Char(string='Membership No')
    booking_no = fields.Char(string='Booking No')
    date_from = fields.Date(string='Date of Booking from')
    date_to = fields.Date(string='To')
    status = fields.Selection([
        ('pending','Pending'),
        ('approve','Approved'),
        ('cancel','Cancelled')
    ],string='Status')

    def action_create_report(self):
        domain =[]
        if self.game_id:
            domain.append(('sports_activity','=',self.game_id.id))
        if self.court_id:
            domain.append(('court_id','=',self.court_id.id))
        if self.membership_no:
            domain.append(('membership_no','=',self.membership_no))
        if self.booking_no:
            domain.append(('name','=',self.booking_no))
        if self.date_from :
            domain.append(("date_from", ">=", self.date_from))
        if self.date_to:
            domain.append(("date_to", "<=", self.date_to))



        booking = self.env['member.approval'].search(domain)
        return {
            'name': "Court Booking List",
            # 'view_type': 'form',
            'view_mode': "tree",
            'view_id': self.env.ref('kg_booking.booking_approval_trees').id,
            'res_model': 'member.approval',
            'type': 'ir.actions.act_window',
            'create': 'False',
            'domain': domain,
        }