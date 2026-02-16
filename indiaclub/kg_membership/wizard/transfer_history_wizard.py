from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.tools.image import image_data_uri


class TransferHistoryWizard(models.TransientModel):
    """Transfer History wizard."""

    _name = 'transfer.history.report.wizard'
    _description = 'Report Wizard'

    date_from = fields.Date()
    date_to = fields.Date()
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.company,
                                 string='Company')
    current_user = fields.Many2one('res.users', default=lambda self: self.env.user)

    def button_transfer_history_report(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))


        query = """SELECT 
                       p.name as new_member_name,
                       res_p.name as transfer_by,
                       member_corporate_transfer.name as corporate_name,
                       member_corporate_transfer.old_member_id as old_member_id,
                       member_corporate_transfer.old_member_name as old_member_name,
                       member_corporate_transfer.new_member_id as new_member_id,
                       member_corporate_transfer.remarks as remarks,
                       CAST(member_corporate_transfer.date AS DATE) as transfer_date 
                   FROM  member_corporate_transfer
                   INNER JOIN res_users u ON member_corporate_transfer.transfer_by = u.id   
                   INNER JOIN res_partner p ON member_corporate_transfer.member_id = p.id 
                   INNER JOIN res_partner res_p ON u.partner_id = res_p.id
                   WHERE member_corporate_transfer.date <= '%s'
                   AND member_corporate_transfer.date >= '%s';""" % (self.date_to, self.date_from)

        self.env.cr.execute(query)
        vals = self.env.cr.dictfetchall()

        if not vals:
            raise ValidationError(_('No data in this date range'))

        data = {
            'company_id': self.company_id.name,
            'logo': self.company_id.logo and image_data_uri(self.company_id.logo),
            'date_from': self.date_from,
            'date_to': self.date_to,
            'current_user': self.current_user.name,
            'values': vals
        }

        return self.env.ref('kg_membership.action_transfer_history_report').with_context(
            landscape=False).report_action(self, data=data)
