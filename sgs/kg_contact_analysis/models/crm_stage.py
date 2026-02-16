from odoo import models, fields
from odoo.exceptions import UserError


class KGCRMStageInherit(models.Model):
    _inherit = "crm.stage"

    is_lost = fields.Boolean(string="Is Lost Stage?", default=False)

    def unlink(self):
        active_ids = []
        for rec in self:
            active_ids.append(rec.id)
        stage_id = self.env['crm.stage'].browse(active_ids)
        lost_id = self.env.ref('kg_contact_analysis.stage_lead_lost')
        if lost_id in stage_id:
            raise UserError('You cannot delete a Lost Stage')
        else:
            return super(KGCRMStageInherit, self).unlink()
