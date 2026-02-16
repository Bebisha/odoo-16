

from odoo import api, fields, models, _
from odoo.exceptions import UserError,ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from datetime import date, datetime


class CrmEstimationInherit(models.Model):
    _inherit = "crm.estimation"
