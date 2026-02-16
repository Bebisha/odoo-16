from odoo import fields, models, _, api


class DeliveryNoteReport(models.AbstractModel):
    _name = 'report.kg_dunlop.delivery_note_report'
    _description = 'Delivery Note Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        """ Retrieve data for generating a report."""
        doc = self.env['sale.order'].browse(docids)
        # transfer = doc.env['stock.picking'].search([('id', '=', doc.picking_ids.id)])
        data = []

        return {
            'docs': doc,
            'data': data,
            # 'transfer': transfer

        }
