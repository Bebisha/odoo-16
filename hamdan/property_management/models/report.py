# -*- coding: utf-8 -*-
from odoo import tools
from odoo import api, fields, models

# UnitAnalysis
class UnitAnalysis(models.Model):
    _name = "property.unit.analysis"
    _description = "Unit Analysis"
    _auto = False
    _order = "unit_id ASC"
    
    property_id = fields.Many2one('property.master',string="Property")
    renew_id = fields.Many2one('property.contract',string="Renewed Contract")
    contract_id = fields.Many2one('property.contract', string="Contract")
    floor_id = fields.Many2one('property.floor', string="Floor")
    unit_id = fields.Many2one('property.unit', string="unit")
    state = fields.Selection([('draft', 'Waiting Approval'),('post','Approved'),('progres', 'In Progress'),('close','Closure'),('done', 'Completed'),('cancel', 'Terminated'),], string='Status')
    c_end_date = fields.Date(string="C.Expire Date")
    unit_manager_id = fields.Many2one('res.users',string="Account Manager")
    product_id = fields.Many2one('product.product',string="CRM Product")
    municipality_num =fields.Char(string="Municipality")
    ew_contract_no = fields.Char(string="E & W Contract")
    net_area = fields.Float(string="Net Area")
    common_area = fields.Float(string="Common Area")
    gross_area = fields.Float(string="Gross Area" )
    unit_type_id = fields.Many2one('property.unit.type', string="Unit Type")
    unit_sub_type_id = fields.Many2one('property.unit.sub.type', string="Unit Sub Type")
    unit_view_id = fields.Many2one('property.unit.view', string="Unit View")
    unit_usage_id = fields.Many2one('property.unit.usage', string="Unit Usage")
    partner_id = fields.Many2one('res.partner', string="Partner")
    total_value = fields.Float(string="C.value")

# UnitReport
class UnitReport(models.Model):
    _name = "property.unit.report"
    _description = "Unit Report"
    _auto = False
    _rec_name = 'name'
    _order = "id ASC"
    
    name = fields.Char(string="Name")
    property_id = fields.Many2one('property.master',string="Property")
    unit_cat_id = fields.Many2one('property.unit.category', string="Category")
    floor_id = fields.Many2one('property.floor', string="Floor")
    is_active = fields.Boolean(string="Active")
    unit_manager_id = fields.Many2one('res.users',string="Account Manager")
    product_id = fields.Many2one('product.product',string="CRM Product")
    municipality_num =fields.Char(string="Municipality")
    ew_contract_no = fields.Char(string="E & W Contract")
    net_area = fields.Float(string="Net Area")
    common_area = fields.Float(string="Common Area")
    gross_area = fields.Float(string="Gross Area" )
    unit_type_id = fields.Many2one('property.unit.type', string="Unit Type")
    unit_sub_type_id = fields.Many2one('property.unit.sub.type', string="Unit Sub Type")
    unit_view_id = fields.Many2one('property.unit.view', string="Unit View")
    unit_usage_id = fields.Many2one('property.unit.usage', string="Unit Usage")
    start_date = fields.Date(string="Start Date")
    stop_date = fields.Date(string="Stop Date")
    status = fields.Char(string="Status")
    available_date = fields.Date(string="Available Date")
    tdays = fields.Integer(string="Total")
    rdays = fields.Integer(string="Rented")
    idays = fields.Integer(string="Idle")
    rent = fields.Float(string="Rent")