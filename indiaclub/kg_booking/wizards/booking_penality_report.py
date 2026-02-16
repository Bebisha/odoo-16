from odoo import models, fields, api, _
from odoo.exceptions import UserError

class BookingPenalityWizrd(models.TransientModel):
    _name = 'booking.penality.report.wizard'

    name = fields.Char(string='Name')
    search_type = fields.Selection([
        ('no','Membership No'),
        ('name','Partner')
        ],string='Search By')
    membership_no= fields.Char(string='Membership No')
    member_id = fields.Many2one('res.partner',string='Partners')

    def action_create_report_penality(self):
        domain = [('penality_amount','>',0)]
        if self.membership_no:
            domain.append(('membership_no', '=', self.membership_no))
        if self.member_id:
            domain.append(('member_id', '=', self.member_id.id))

        booking = self.env['member.approval'].search(domain)
        if len(booking)==1:
            return {
                'name': "Members with penality",
                # 'view_type': 'form',
                'view_mode': 'tree',
                'view_id': self.env.ref('kg_booking.booking_approval_tree_penality').id,
                'res_model': 'member.approval',
                'type': 'ir.actions.act_window',
                'create': 'False',
                'domain': domain,

            }
        else:
            for rec in booking:
                return {
                    'name': "Members with penality",
                    # 'view_type': 'form',
                    'view_mode': 'tree',
                    'view_id': booking.env.ref('kg_booking.booking_approval_tree_penality').id,
                    'res_model': 'member.approval',
                    'type': 'ir.actions.act_window',
                    'create': 'False',
                    'domain': domain,

                }


