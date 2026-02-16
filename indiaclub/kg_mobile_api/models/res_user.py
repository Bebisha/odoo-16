import os
from binascii import a2b_base64
from datetime import datetime

from odoo import models, fields, _, api
from odoo.exceptions import UserError, ValidationError
from odoo.http import request


class ResUser(models.Model):
    _inherit = 'res.users'

    # session_id = fields.Char('Session Token')
    allowed_timeout = fields.Integer('Allowed Timeout in Minute', default=1440)
    session_ids = fields.One2many('session.token', 'token_id', string='Session Token')
    
    def change_password_button(self):
        line = self.session_ids.filtered(lambda x:x.status=='active')
        if line:
            line.update({'status':'expired'})
        return super().change_password_button()


class SessionToken(models.Model):
    _name = 'session.token'
    _description = 'Session Token'

    token_id = fields.Many2one('res.users', 'Token Id')
    session_id = fields.Char('Session Id')
    expiration_date = fields.Datetime('Expiration Date')
    active_date = fields.Datetime('Active Date')
    status = fields.Selection([('active', 'Activie'),
                               ('expired', 'Expired')])


class ResPartner(models.Model):
    _inherit = 'res.partner'

    start_image_url = fields.Char(string="Start Reading URL")
    end_image_url = fields.Char(string="End Reading URL")

    image_converted = fields.Boolean(string="Image Converted", default=False)
    conversion_limit = fields.Datetime(string="Conversion Limit")

    @api.onchange('image_1920')
    def convert_image(self):
        dir = os.path.dirname(os.path.realpath(__file__))
        directory = dir.replace("models", "static/profile_images/")
        if not os.path.exists(directory):
            os.makedirs(directory)
        if self.image_1920:
            start_filename = directory + str(self._origin.id) + '_start'
            f = open(start_filename + ".jpg", "wb")
            f.write(a2b_base64(self.image_1920))
            f.close()
            self.write({
                "start_image_url": request.httprequest.host_url + """kg_mobile_api/static/profile_images/""" + str(self._origin.id) +
                                   """_start.jpg"""
            })
        if self.start_image_url:
            self.image_converted = True

    # def image_conversion(self):
    #     dir = os.path.dirname(os.path.realpath(__file__))
    #     directory = dir.replace("models", "static/profile_images")
    #     records = self.env['meter.reading'].search(
    #         [('image_converted', '=', False), ('conversion_limit', '<', datetime.now())], limit=150)
    #     for rec in records:
    #         if rec.start_reading_pic:
    #             start_filename = directory + str(rec.id) + '_start'
    #             f = open(start_filename + ".jpg", "wb")
    #             f.write(a2b_base64(rec.start_reading_pic))
    #             f.close()
    #             rec.write({
    #                 "start_image_url": request.httprequest.host_url + """kg_mobile_api/static/""" +
    #                                    str(rec.id) + """_start.jpg"""
    #             })
    #             if rec.start_image_url:
    #                 rec.start_reading_pic = None
    #
    #         if rec.start_image_url:
    #             rec.image_converted = True
