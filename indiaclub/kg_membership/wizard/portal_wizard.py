from odoo import fields, models, api
from odoo.exceptions import UserError
from odoo.tools.translate import _


class PortalWizard(models.TransientModel):
    """
        A wizard to manage the creation/removal of portal users.
    """

    _inherit = 'portal.wizard'

    def action_grant_access_bulk(self):
        count = 0
        for user in self.user_ids.filtered(lambda l: not l.is_portal and not l.is_internal):
            if count == 100:
                break
            raise UserError(_('Already Sent Check'))
            user.action_grant_access()
            count +=1