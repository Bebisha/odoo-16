# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2024-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Shonima(<https://www.cybrosys.com>)
#
#    You can modify it under the terms of the GNU AFFERO
#    GENERAL PUBLIC LICENSE (AGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU AFFERO GENERAL PUBLIC LICENSE (AGPL v3) for more details.
#
#    You should have received a copy of the GNU AFFERO GENERAL PUBLIC LICENSE
#    (AGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################
from odoo import fields, models, api
from odoo import api, fields, models
import requests
import logging
import base64
from odoo import models, api, _, fields
from collections import defaultdict
from odoo.exceptions import AccessError

_logger = logging.getLogger(__name__)

class ImageFromURLMixin:
    def get_image_from_url(self, url):
        """
        :return: Returns a base64 encoded string.
        """
        data = ""
        try:
            # Python 2
            # data = requests.get(url.strip()).content.encode("base64").replace("\n", "")
            # Python 3
            data = base64.b64encode(requests.get(url.strip()).content).replace(b"\n", b"")
        except Exception as e:
            _logger.warning("Can't load the image from URL %s" % url)
            logging.exception(e)
        return data



class SaleOrder(models.Model):
    """Inherited sale. order class to add a new field for attachments"""
    _inherit = 'sale.order'

    attachment_ids = fields.Many2many(
        comodel_name='ir.attachment',
        string="Attachments", help="Add Multiple attachment file")

    username_char = fields.Char()
    attachment_binary = fields.Binary('Binary Attch')

    class IrAttachment(models.Model):
        _inherit = "ir.attachment"

        # override
        @api.model
        def check(self, mode, values=None):
            """ Restricts the access to an ir.attachment, according to referred mode """
            if self.env.is_superuser():
                return True
            # Always require an internal user (aka, employee) to access to a attachment
            if not (self.env.is_admin() or self.env.user.has_group('base.group_user')):
                raise AccessError(
                    _("Sorry, you are not allowed to access this document."))
            # collect the records to check (by model)
            model_ids = defaultdict(set)  # {model_name: set(ids)}
            if self:
                # DLE P173: `test_01_portal_attachment`
                self.env['ir.attachment'].flush(['res_model', 'res_id', 'create_uid', 'public', 'res_field'])
                self._cr.execute(
                    'SELECT res_model, res_id, create_uid, public, res_field FROM ir_attachment WHERE id IN %s',
                    [tuple(self.ids)])
                for res_model, res_id, create_uid, public, res_field in self._cr.fetchall():
                    if public and mode == 'read':
                        continue
                    if not (res_model and res_id):
                        continue
                    model_ids[res_model].add(res_id)
            if values and values.get('res_model') and values.get('res_id'):
                model_ids[values['res_model']].add(values['res_id'])

            # check access rights on the records
            for res_model, res_ids in model_ids.items():
                # ignore attachments that are not attached to a resource anymore
                # when checking access rights (resource was deleted but attachment
                # was not)
                if res_model not in self.env:
                    continue
                if res_model == 'res.users' and len(res_ids) == 1 and self.env.uid == list(res_ids)[0]:
                    # by default a user cannot write on itself, despite the list of writeable fields
                    # e.g. in the case of a user inserting an image into his image signature
                    # we need to bypass this check which would needlessly throw us away
                    continue
                records = self.env[res_model].browse(res_ids).exists()
                # For related models, check if we can write to the model, as unlinking
                # and creating attachments can be seen as an update to the model
                access_mode = 'write' if mode in ('create', 'unlink') else mode
                records.check_access_rights(access_mode)
                records.check_access_rule(access_mode)

        @api.model
        def read_as_sudo(self, domain=None, fields=None):
            return self.sudo().search_read(domain, fields)

    #
    # attachment_urls = fields.Char(
    #     string="Attachment URLs",
    #     compute='_compute_attachment_urls',
    #     store=True,
    #     help="Comma-separated URLs of the attachments"
    # )
    # create_image = fields.Binary(string="Image", compute='_compute_image', readonly=False, store=True)
    #
    #
    # @api.depends("attachment_urls")
    # def _compute_image(self):
    #     for record in self:
    #         image = None
    #         if record.attachment_urls:
    #             image = self.get_image_from_url(record.attachment_urls)
    #             self.check_access_rule(image)
    #         record.update({"create_image": image, })
    #
    # def action_preview_image(self):
    #     self.ensure_one()
    #     if self.create_image:
    #         return {
    #             'type': 'ir.actions.act_url',
    #             'url': '/web/image/%s/create_image' % self.id,
    #             'target': 'new',
    #         }
    #     else:
    #         return {
    #             'type': 'ir.actions.act_window_message',
    #             'title': 'No Image',
    #             'message': 'No image found to preview.',
    #             'button_text': 'Close',
    #         }
    #
    # @api.model
    # def get_image_url(self, record_id):
    #     record = self.browse(record_id)
    #     if record.create_image:
    #         return '/web/image/%s/create_image' % record_id
    #     return None

class IrAttachment(models.Model):
    _inherit = "res.partner"

    attachment_ids = fields.Many2many('ir.attachment',string="attachments")

    class IrAttachment(models.Model):
        _inherit = "ir.attachment"

        # override
        @api.model
        def check(self, mode, values=None):
            """ Restricts the access to an ir.attachment, according to referred mode """
            if self.env.is_superuser():
                return True
            # Always require an internal user (aka, employee) to access to a attachment
            if not (self.env.is_admin() or self.env.user.has_group('base.group_user')):
                raise AccessError(
                    _("Sorry, you are not allowed to access this document."))
            # collect the records to check (by model)
            model_ids = defaultdict(set)  # {model_name: set(ids)}
            if self:
                # DLE P173: `test_01_portal_attachment`
                self.env['ir.attachment'].flush(['res_model', 'res_id', 'create_uid', 'public', 'res_field'])
                self._cr.execute(
                    'SELECT res_model, res_id, create_uid, public, res_field FROM ir_attachment WHERE id IN %s',
                    [tuple(self.ids)])
                for res_model, res_id, create_uid, public, res_field in self._cr.fetchall():
                    if public and mode == 'read':
                        continue
                    if not (res_model and res_id):
                        continue
                    model_ids[res_model].add(res_id)
            if values and values.get('res_model') and values.get('res_id'):
                model_ids[values['res_model']].add(values['res_id'])

            # check access rights on the records
            for res_model, res_ids in model_ids.items():
                # ignore attachments that are not attached to a resource anymore
                # when checking access rights (resource was deleted but attachment
                # was not)
                if res_model not in self.env:
                    continue
                if res_model == 'res.users' and len(res_ids) == 1 and self.env.uid == list(res_ids)[0]:
                    # by default a user cannot write on itself, despite the list of writeable fields
                    # e.g. in the case of a user inserting an image into his image signature
                    # we need to bypass this check which would needlessly throw us away
                    continue
                records = self.env[res_model].browse(res_ids).exists()
                # For related models, check if we can write to the model, as unlinking
                # and creating attachments can be seen as an update to the model
                access_mode = 'write' if mode in ('create', 'unlink') else mode
                records.check_access_rights(access_mode)
                records.check_access_rule(access_mode)

        @api.model
        def read_as_sudo(self, domain=None, fields=None):
            return self.sudo().search_read(domain, fields)
