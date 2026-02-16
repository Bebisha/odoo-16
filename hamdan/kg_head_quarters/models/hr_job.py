from odoo import fields, models, api, tools, _
from odoo.exceptions import ValidationError


class HRJob(models.Model):
    _inherit = 'hr.job'

    is_hr = fields.Boolean(string="HR")

    def _compute_available_stages_ids(self):
        for rec in self:
            rec.available_stages_ids = [(4, stage.id) for stage in self.env['hr.recruitment.stage'].search([]) if
                                        stage.job_ids and rec.id in stage.job_ids.ids]

    job_stages_ids = fields.One2many('hr.job.stage', 'job_position_id', string="Job stages")
    available_stages_ids = fields.Many2many('hr.recruitment.stage', compute="_compute_available_stages_ids")


class HRJObStages(models.Model):
    _name = 'hr.job.stage'

    job_position_id = fields.Many2one('hr.job')
    stages_id = fields.Many2one('hr.recruitment.stage', string="Stages", required=True)
    interviewer_ids = fields.Many2many('res.users', 'interviewer_ids_rel', string="Interviewers")
    survey_id = fields.Many2one('survey.survey', string="Interview form")

    @api.onchange('stages_id')
    def onchange_stages_id(self):
        return {
            'domain': {
                'stages_id': [
                    ('id', 'in', self.job_position_id._origin.available_stages_ids.ids)

                ]
            }
        }


class HrRecruitmentStage(models.Model):
    _inherit = 'hr.recruitment.stage'

    is_vc_approval_stage = fields.Boolean(default=False, readonly=True)
    is_rejected_stage = fields.Boolean(string="Is Rejected Stage")
    is_offer_letter_stage = fields.Boolean(string="Is Offer Letter Stage")

    @api.constrains('is_rejected_stage')
    def _check_is_walking_customer(self):
        """Function to ensure only one rejected stage is exist"""
        for rec in self:
            count = rec.search_count([('is_rejected_stage', '=', True)])
            if count > 1:
                raise ValidationError(_('Already have a Rejected stage'))

    @api.constrains('is_offer_letter_stage')
    def _check_is_walking_customer(self):
        """Function to ensure only one Offer Letter stage is exist"""
        for rec in self:
            count = rec.search_count([('is_offer_letter_stage', '=', True)])
            if count > 1:
                raise ValidationError(_('Already have a Offer Letter stage'))
