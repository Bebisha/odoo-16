import json
from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class YggCreditOrder(models.Model):
    _name = 'ygg.credit.order'
