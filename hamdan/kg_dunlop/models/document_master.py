# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class DocumentType(models.Model):
    _name = 'document.type'
    _description = "Documents Type"

    name = fields.Char('Name', required=True)
    is_mandatory = fields.Boolean('is a mandatory document')
    cr = fields.Boolean(string='CR', default=False)


class SponsorDocuments(models.Model):
    _name = 'sponsor.document'
    _description = "Sponsor Documents"

    partner_id = fields.Many2one('res.partner')
    doc_name = fields.Many2one('document.type', 'Document Name', required=True)
    doc_number = fields.Char('Document Number')
    doc_attachment_id = fields.Binary('Attachment')
    doc_expiry_date = fields.Date('Expiry Date')
    is_excluded = fields.Boolean('Override', default=False)
    is_cr = fields.Boolean(related='doc_name.cr')
    override_reason = fields.Text('Remark')
