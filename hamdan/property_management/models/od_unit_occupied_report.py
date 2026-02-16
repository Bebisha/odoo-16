# -*- coding: utf-8 -*-
import re
import odoo
from odoo import SUPERUSER_ID
from odoo import models, fields, api
from odoo import exceptions, _
from odoo.exceptions import Warning
import odoo.addons.decimal_precision as dp
from odoo.exceptions import UserError


class od_unit_occupied_report(models.Model):
    _name = 'od.unit.occupied.report'
    _description = "Unit Occupied Report"

    partner_id = fields.Many2one('res.partner', 'Customer')
    unit_id = fields.Many2one('property.unit', 'Unit')
    annual_rent = fields.Float(string='Annual Rent')
    expiry_date = fields.Date(string="Expiry Date")
    last_year_rent = fields.Float(string='Last Year Rent')
    property_id = fields.Many2one('property.master', 'Property')
    expired_days = fields.Float(string='Expiry Days')
    expired_days_rent = fields.Float(string='Expiry Days Rent')


class od_unit_available_report(models.Model):
    _name = 'od.unit.available.report'
    _description = "Unit Available Report"

    unit_id = fields.Many2one('property.unit', 'Unit')
    unit_rent = fields.Float(string='Unit Rent')
    vacant_date = fields.Date(string="Expiry Date")
    previous_rent = fields.Float(string='Last Year Rent')
    vacant_days = fields.Float(string='Vacant Days')
    vacant_days_rent = fields.Float(string='Vacant Days Rent')
    property_id = fields.Many2one('property.master', 'Property')
    cont_id = fields.Many2one('property.contract', string='Contract')
    status = fields.Char(string='State')
    partner_id = fields.Many2one('res.partner', 'Customer')
    is_active = fields.Boolean(string="Active")


class od_unit_vaccant_report(models.Model):
    _name = 'od.unit.vaccant.report'
    _description = "Unit Vacant Report "

    unit_id = fields.Many2one('property.unit', 'Unit')
    unit_rent = fields.Float(string='Unit Rent')
    vacant_date = fields.Date(string="Expiry Date")
    previous_rent = fields.Float(string='Last Year Rent')
    vacant_days = fields.Float(string='Vacant Days')
    vacant_days_rent = fields.Float(string='Vacant Days Rent')
    property_id = fields.Many2one('property.master', 'Property')
    cont_id = fields.Many2one('property.contract', string='Contract')
    status = fields.Char(string='State')
    partner_id = fields.Many2one('res.partner', 'Customer')


class od_unit_overstay_report(models.Model):
    _name = 'od.unit.overstay.report'
    _description = "Unit Overstay Report"

    unit_id = fields.Many2one('property.unit', 'Unit')
    unit_rent = fields.Float(string='Unit Rent')
    vacant_date = fields.Date(string="Expiry Date")
    previous_rent = fields.Float(string='Last Year Rent')
    vacant_days = fields.Float(string='Vacant Days')
    vacant_days_rent = fields.Float(string='Vacant Days Rent')
    property_id = fields.Many2one('property.master', 'Property')
    cont_id = fields.Many2one('property.contract', string='Contract')
    status = fields.Char(string='State')
    partner_id = fields.Many2one('res.partner', 'Customer')
