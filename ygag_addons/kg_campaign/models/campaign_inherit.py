# -*- encoding: utf-8 -*-
import threading
from odoo import api, fields, models, tools, _
from odoo.fields import Datetime
import ast


class MarketingCampaign(models.Model):
    _inherit = 'marketing.campaign'

    new_contact_ids = fields.Many2many(
        'res.partner', string="New Contacts",
        help="New contacts that match the campaign's filter.", readonly=True)

    is_non_match = fields.Boolean(string="IS Non Match", default=False)

    new_particip_ids = fields.Many2many(
        'crm.lead', string="New Particip",
        help="New contacts that match the campaign's filter.", readonly=True)

    def fetch_campaign(self):
        campaigns = self.search([])
        for campaign in campaigns:
            campaign.is_non_match = False
            processed_participants = set()
            activities_to_execute = set()

            new_domain = ast.literal_eval(campaign.domain) if isinstance(campaign.domain, str) else campaign.domain
            matching_contacts = self.env['res.partner'].search(new_domain)
            participants_data = self.env['marketing.participant'].sudo().search([('campaign_id', '=', campaign.id)])
            participant_ids = participants_data.mapped('res_id')
            participant_id_set = set(participant_ids)
            new_contacts_to_store = self.env['res.partner']

            for contact in matching_contacts:
                if contact.id not in participant_id_set:
                    new_contacts_to_store |= contact
            if new_contacts_to_store:
                campaign.new_contact_ids = new_contacts_to_store
            else:
                campaign.new_contact_ids = [(5,)]

            for line in campaign.marketing_activity_ids:
                action_result = line._action_view_documents_filtered('sent')
                domain = action_result.get('domain', [])
                # if isinstance(action_result, dict):
                #     domain = action_result.get('domain', [])
                # else:
                #     domain = []
                # if not domain or not isinstance(domain, list):
                #     continue
                non_match = self.env[campaign.model_id.model]
                if line.activity_domain:
                    active_domain = ast.literal_eval(line.activity_domain) if isinstance(line.activity_domain,
                                                                                         str) else line.activity_domain
                    filtered_participants = self.env[campaign.model_id.model].search(active_domain)

                    if filtered_participants:
                        if domain:
                            mail_sent_participant = self.env['marketing.participant'].sudo().search(domain)
                            mail_sent_participant_ids = mail_sent_participant.mapped('res_id')
                            for partpnt in filtered_participants:
                                if partpnt.id not in mail_sent_participant_ids and partpnt.id not in processed_participants:
                                    non_match |= partpnt
                                    line.is_activity = True
                                    campaign.is_non_match = True
                                    processed_participants.add(partpnt.id)
                                    activities_to_execute.add(line.id)

            if campaign.is_non_match:
                campaign.execute_activities()

            if len(campaign.new_contact_ids) > 0:
                campaign.action_start_campaign()


class MarketingParticipantInherit(models.Model):
    _inherit = 'marketing.participant'

    activity_id = fields.Many2one(
        'marketing.activity',
        string="Related Activity",
    )


class MarketingActivityInherit(models.Model):
    _inherit = 'marketing.activity'

    is_activity = fields.Boolean(string="IS Activity", default=False)

    def execute(self, domain=None):
        auto_commit = not getattr(threading.current_thread(), 'testing', False)
        all_activity_true = all(rec.is_activity for rec in self)

        trace_domain = [
            ('schedule_date', '<=', Datetime.now()),
            ('state', '=', 'scheduled'),
            ('activity_id', 'in', self.ids),
            ('participant_id.state', '=', 'running'),
        ]
        if all_activity_true:
            trace_domain = [
                ('schedule_date', '<=', Datetime.now()),
                ('activity_id', 'in', self.ids),
            ]
        if domain:
            trace_domain += domain
        trace_to_activities = {
            self.env['marketing.activity'].browse(group['activity_id'][0]):
                self.env['marketing.trace'].browse(group['ids'])
            for group in self.env['marketing.trace'].read_group(
                trace_domain, fields=['ids:array_agg(id)', 'activity_id'], groupby=['activity_id']
            )
        }
        BATCH_SIZE = 500  # same batch size as the MailComposer
        for activity, traces in trace_to_activities.items():
            for traces_batch in (traces[i:i + BATCH_SIZE] for i in range(0, len(traces), BATCH_SIZE)):
                activity.execute_on_traces(traces_batch)
                if auto_commit:
                    self.env.cr.commit()
