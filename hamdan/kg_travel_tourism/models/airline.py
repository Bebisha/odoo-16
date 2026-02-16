# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class Airline(models.Model):
    _name = "airline"
    _description = "Airline"

    name = fields.Char('Name')


class BusTransporter(models.Model):
    _name = "bus.transporter"
    _description = "Bus"

    name = fields.Char('Name')
