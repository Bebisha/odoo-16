from odoo import models, fields, exceptions


class Document(models.Model):
    _inherit = 'documents.document'

    def unlink(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if not res_user.has_group('kg_purchase.group_document_user_id'):
            raise exceptions.UserError("You don't have the permission to delete this Document !")
        return super(Document, self).unlink()