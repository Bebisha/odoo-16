# -*- coding: utf-8 -*-

from odoo import models, api


class MainUnitCollection(models.AbstractModel):
    _name = 'report.property_management.main_unit_collection_template'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['main.unit.collection.wizard'].browse(docids)
        return {
            'docs': docs,
            'data': data,
        }
