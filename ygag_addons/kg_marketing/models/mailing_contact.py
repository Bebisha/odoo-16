# -*- coding: utf-8 -*-
from odoo import api, fields, models


class MailingContact(models.Model):
    _inherit = 'mailing.contact'

    name = fields.Char(required=True, string='Name', help="Name of the contact")
    email = fields.Char(required=True, string='Email',
                        help="Email address of the contact")
    drip_count = fields.Integer(string="Drip Count",
                                help="Number of count of drips send",
                                compute="_compute_drip_count")

    @api.model
    def create(self, vals_list):
        res = super().create(vals_list)
        mailing_list = self.env['mailing.list'].browse(
            self.env.context.get('active_id'))
        if mailing_list.mail_contact:
            mail_template = self.env.ref(
                'odoo_drip_email_marketing.mail_list_subscription_email_template')
            attachments = mailing_list.template_id.attachment_ids
            attachment_data = [
                (6, 0, [attachment.id for attachment in attachments])]
            mail_template.send_mail(mailing_list.id, force_send=True,
                                    email_values={
                                        'attachment_ids': attachment_data,
                                        'email_to': res.email
                                    })
        return res

    def get_drip_history(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Drip History',
            'view_mode': 'tree,form',
            'res_model': 'drip.mailing.history',
            'domain': [('contact_id', '=', self.id)],
            'context': "{'create': False, 'edit':True}"
        }

    @api.model
    def _compute_drip_count(self):
        for record in self:
            count = record.env['drip.mailing.history'].search_count(
                [('contact_id', '=', record.id)])
            record.drip_count = count
