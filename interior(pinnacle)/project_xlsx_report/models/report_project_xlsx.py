
from odoo import models

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class ProjectXlsxReport(models.Model):
    _inherit = "project.project"

    def xlsx_print(self):
        return {
            'name': 'Print Xlsx',
            'type': 'ir.actions.act_window',
            'res_model': 'project.xlsx_report',
            'view_mode': 'form',
            'target': 'new',
        }
