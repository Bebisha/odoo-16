# -*- coding: utf-8 -*-
# This module and its content is copyright of Technaureus Info Solutions Pvt. Ltd.
# - © Technaureus Info Solutions Pvt. Ltd 2020. All rights reserved.

from odoo import models, fields


class PosOrderReport(models.Model):
    _inherit = "report.pos.order"

    salesperson = fields.Char(
         string='Salesperson', readonly=True)

    def _select(self):
        return super(PosOrderReport, self)._select() + ',s.salesperson AS salesperson'

    def _group_by(self):
        return super(PosOrderReport, self)._group_by() + ',s.salesperson'
