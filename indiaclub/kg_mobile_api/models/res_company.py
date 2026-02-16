import os
from binascii import a2b_base64
from datetime import datetime

from odoo import models, fields, _, api
from odoo.exceptions import UserError, ValidationError
from odoo.http import request
import uuid


class ResCompany(models.Model):
    _inherit = 'res.company'

    banner_image1 = fields.Image(string="Banner Image 1")
    banner_image_url1 = fields.Char(string="Banner Image URL 1")
    title_1 = fields.Char('Title 1')
    desc_1 = fields.Text('Description 1')
    date_1 = fields.Date('Date 1')
    banner_image2 = fields.Image(string="Banner Image 2")
    banner_image_url2 = fields.Char(string="Banner Image URL 2")
    title_2 = fields.Char('Title 2')
    desc_2 = fields.Text('Description 2')
    date_2 = fields.Date('Date 2')
    banner_image3 = fields.Image(string="Banner Image 3")
    banner_image_url3 = fields.Char(string="Banner Image URL 3")
    title_3 = fields.Char('Title 3')
    desc_3 = fields.Text('Description 3')
    date_3 = fields.Date('Date 3')
    banner_image4 = fields.Image(string="Banner Image 4")
    banner_image_url4 = fields.Char(string="Banner Image URL 4")
    title_4 = fields.Char('Title 4')
    desc_4 = fields.Text('Description 4')
    date_4 = fields.Date('Date 4')



    @api.depends('banner_image1')
    @api.onchange('banner_image1')
    def convert_image1(self):
        unique = str(uuid.uuid4())
        dir = os.path.dirname(os.path.realpath(__file__))
        directory = dir.replace("models", "static/banners/")
        if not os.path.exists(directory):
            os.makedirs(directory)
        if self.banner_image1:
            banner_filename = directory + str(self._origin.id) + unique + '_banner1'
            f = open(banner_filename + ".jpg", "wb")
            f.write(a2b_base64(self.banner_image1))
            f.close()
            self.write({
                "banner_image_url1": request.httprequest.host_url + """kg_mobile_api/static/banners/""" + str(
                    self._origin.id) + unique +
                                     """_banner1.jpg"""
            })
        else:
            self.banner_image_url1 = False

    @api.depends('banner_image2')
    @api.onchange('banner_image2')
    def convert_image2(self):
        unique = str(uuid.uuid4())
        dir = os.path.dirname(os.path.realpath(__file__))
        directory = dir.replace("models", "static/banners/")
        if not os.path.exists(directory):
            os.makedirs(directory)
        if self.banner_image2:
            banner_filename = directory + str(self._origin.id) + unique + '_banner2'
            f = open(banner_filename + ".jpg", "wb")
            f.write(a2b_base64(self.banner_image2))
            f.close()
            self.write({
                "banner_image_url2": request.httprequest.host_url + """kg_mobile_api/static/banners/""" + str(
                    self._origin.id) + unique +
                                     """_banner2.jpg"""
            })
        else:
            self.banner_image_url2 = False

    @api.depends('banner_image3')
    @api.onchange('banner_image3')
    def convert_image3(self):
        unique = str(uuid.uuid4())
        dir = os.path.dirname(os.path.realpath(__file__))
        directory = dir.replace("models", "static/banners/")
        if not os.path.exists(directory):
            os.makedirs(directory)
        if self.banner_image3:
            banner_filename = directory + str(self._origin.id) + unique + '_banner3'
            f = open(banner_filename + ".jpg", "wb")
            f.write(a2b_base64(self.banner_image3))
            f.close()
            self.write({
                "banner_image_url3": request.httprequest.host_url + """kg_mobile_api/static/banners/""" + str(
                    self._origin.id) + unique +
                                     """_banner3.jpg"""
            })
        else:
            self.banner_image_url3 = False

    @api.depends('banner_image4')
    @api.onchange('banner_image4')
    def convert_image4(self):
        unique = str(uuid.uuid4())
        dir = os.path.dirname(os.path.realpath(__file__))
        directory = dir.replace("models", "static/banners/")
        if not os.path.exists(directory):
            os.makedirs(directory)
        if self.banner_image4:
            banner_filename = directory + str(self._origin.id) + unique + '_banner4'
            f = open(banner_filename + ".jpg", "wb")
            f.write(a2b_base64(self.banner_image4))
            f.close()
            self.write({
                "banner_image_url4": request.httprequest.host_url + """kg_mobile_api/static/banners/""" + str(
                    self._origin.id) + unique +
                                     """_banner4.jpg"""
            })
        else:
            self.banner_image_url4 = False
