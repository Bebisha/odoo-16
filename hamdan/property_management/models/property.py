# -*- coding: utf-8 -*-
import urllib

from odoo import models, fields, api, _, tools
from odoo.exceptions import UserError, ValidationError
from datetime import timedelta, tzinfo, time, date, datetime
from random import randint

from odoo.modules import get_module_resource


class PropertyImage(models.Model):
    _name = 'property.image'
    _description = "Property Image"
    _inherit = ['image.mixin']
    _order = 'sequence, id'

    name = fields.Char("Name", required=True)
    sequence = fields.Integer(default=10, index=True)
    image_1920 = fields.Image(required=True)
    property_id = fields.Many2one('property.master', "Property", index=True, ondelete='cascade')
    can_image_1024_be_zoomed = fields.Boolean("Can Image 1024 be zoomed", compute='_compute_can_image_1024_be_zoomed',
                                              store=True)

    @api.depends('image_1920', 'image_1024')
    def _compute_can_image_1024_be_zoomed(self):
        for image in self:
            image.can_image_1024_be_zoomed = image.image_1920 and tools.is_image_size_above(image.image_1920,
                                                                                            image.image_1024)

    @api.model_create_multi
    def create(self, vals_list):
        context_without_template = self.with_context(
            {k: v for k, v in self.env.context.items() if k != 'default_property_id'})
        normal_vals = []
        variant_vals_list = []
        # product_tmpl_id
        for vals in vals_list:
            if vals.get('property_id') and 'default_property_id' in self.env.context:
                variant_vals_list.append(vals)
            else:
                normal_vals.append(vals)

        return super().create(normal_vals) + super(PropertyImage, context_without_template).create(variant_vals_list)


class PropertyTags(models.Model):
    _name = 'property.tag'
    _description = 'Property Tags - These tags can be used on website to find property by sector, or ...'

    def _get_default_color(self):
        return randint(1, 11)

    name = fields.Char(string='Tag Name', required=True, translate=True)
    color = fields.Integer(string='Color Index', default=_get_default_color)
    parent_id = fields.Many2one('property.tag', string='Parent Category', index=True, ondelete='cascade')
    child_ids = fields.One2many('property.tag', 'parent_id', string='Child Tags')
    active = fields.Boolean(default=True, help="The active field allows you to hide the category without removing it.")
    parent_path = fields.Char(index=True)
    property_ids = fields.Many2many('property.master', column1='tag_id', column2='property_id', string='Properties')


class PropertyMaster(models.Model):
    _name = 'property.master'
    _description = "Property Master"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    def _default_tags(self):
        return self.env['property.tag'].browse(self._context.get('tag_id'))

    @api.onchange('tot_sqft', 'com_area')
    def _area_onchange(self):
        if self.tot_sqft > 0 and self.com_area > 0:
            self.net_area = self.tot_sqft - self.com_area
        else:
            self.net_area = self.tot_sqft

    @api.onchange('state_id')
    def _state_onchange(self):
        if self.state_id:
            self.country_id = self.state_id.country_id.id

    def _compute_units(self):
        for obj in self:
            if obj.unit_line:
                obj.units_count = self.env['property.unit'].search_count([('property_id', '=', obj.id)])
                obj.vacant_units = self.env['property.unit'].search_count(
                    [('property_id', '=', obj.id), ('state', 'in', ['draft', 'vacant'])])
            else:
                obj.units_count = 0
                obj.vacant_units = 0

    tag_id = fields.Many2many('property.tag', column1='property_id', column2='tag_id', string='Tags',
                              default=_default_tags)
    property_image_ids = fields.One2many('property.image', 'property_id', string="Images")
    active = fields.Boolean(default=True, help="The active field allows you to hide the property without removing it.")
    name = fields.Char(string="Name", required=True, index=True)
    state = fields.Selection([('open', 'Open'), ('close', 'Close'), ('cancel', 'Canceled'), ], string='Status',
                             readonly=True, copy=False, index=True, default='open')
    company_id = fields.Many2one('res.company', string='Company', required=True, readonly=True,
                                 default=lambda self: self.env.company)
    prop_type_id = fields.Many2one('property.type', string="Property Type")
    land_id = fields.Many2one('property.land', ondelete='cascade', string="Land", related="project_id.land_id", store=True)
    company_id = fields.Many2one(related='land_id.company_id', readonly=True, store=True)
    plot_id = fields.Many2one('property.plot', ondelete='cascade', string="Plot")
    plot_no = fields.Char(string="Plot No.", related='plot_id.code')
    street = fields.Char(string="Location", related='project_id.street')
    street2 = fields.Char(string="Location", related='project_id.street2')
    pb_zip = fields.Char(string="Zip", change_default=True, related='project_id.zip')
    city = fields.Char(string="City", related='project_id.city')
    state_id = fields.Many2one("res.country.state", string="State", ondelete='restrict',
                               related='project_id.state_id')
    country_id = fields.Many2one('res.country', string="Country", ondelete='restrict', related='project_id.country_id')
    email = fields.Char(string="Email")
    phone = fields.Char(string="Phone")
    fax = fields.Char(string="Fax")
    mobile = fields.Char(string="Mobile")
    geo_lat = fields.Char(string="Latitude", help="Geo Location Latitude")
    geo_lon = fields.Char(string="Longitude", help="Geo Location Longitude")
    tot_sqft = fields.Float(string="Total SQFT", required="1")
    com_area = fields.Float(string="Others (SQFT)", required="1")
    net_area = fields.Float(string="Net Area")
    plot = fields.Char(string="Plot")
    community_id = fields.Many2one('property.community', string="Community")
    floors_count = fields.Integer(string="Floor", required=True)
    owner_id = fields.Many2one('res.partner', string="Owner", required=False, help="Land Lord Name")
    agent_id = fields.Many2one('res.partner', string="Agent", help="Land Lord Agent Name")
    unit_line = fields.One2many('property.unit', 'property_id', 'Units')
    # unit_field = fields.Many2many('property.unit', string='Units')
    # related_field = fields.Char(string='Related Field', related='unit_field.related_field')
    facility_line = fields.One2many('property.facility.line', 'property_id', 'Facilities')
    attachment_line = fields.One2many('property.attachment', 'property_id', string="Attachments")
    property_asset_line = fields.One2many('asset.history', 'property_id', string="Asset Lines")
    image = fields.Binary("Photo", attachment=True,
                          help="This field holds the image used as photo for the employee, limited to 1024x1024px.")
    image_medium = fields.Binary("Medium-sized photo", attachment=True,
                                 help="Medium-sized photo of the employee. It is automatically " \
                                      "resized as a 128x128px image, with aspect ratio preserved. " \
                                      "Use this field in form views or some kanban views.")
    image_small = fields.Binary("Small-sized photo", attachment=True,
                                help="Small-sized photo of the employee. It is automatically " \
                                     "resized as a 64x64px image, with aspect ratio preserved. " \
                                     "Use this field anywhere a small image is required.")
    ref = fields.Char('Reference')
    description = fields.Text('Description')
    latitude = fields.Float('Latitude', digits=(16, 5))
    longitude = fields.Float('Longitude', digits=(16, 5))
    address_url = fields.Char(compute='_compute_address_url')

    maintenance_ids = fields.One2many('property.maintenance', 'property_id', string='Maintenance')
    units_count = fields.Integer(string="Total Units", compute='_compute_units')
    vacant_units = fields.Integer(string="Vacant Units", compute='_compute_units')
    constructed_date = fields.Date(string="Constructed Date")
    property_amenities_line_ids = fields.One2many('property.amenities.lines', 'property_amenities_line_id',
                                                  string='Amenities')
    # orchid_cc_id = fields.Many2one('orchid.account.cost.center',string="Cost Center")
    electricity_meter = fields.Float('Electricity Meter')
    water_meter = fields.Float('Water Meter')
    no_of_floors = fields.Integer('No. of Floors')
    no_of_lifts = fields.Integer('No. of Lifts')
    no_of_units = fields.Integer('No. of Units', compute="_get_no_of_units", readonly=True)
    progress = fields.Integer(string="Occupied Units", compute='_compute_progress')
    electricity_acc_no = fields.Char(string="Electricity Account No.")
    water_acc_no = fields.Char(string="Water Account No.")
    project_id = fields.Many2one('property.project', string="Project")
    code = fields.Char('Code', required=True)
    floor_ids = fields.Many2many('floor.master', string="Floors")
    floor_name_id = fields.Many2one('floor.master', string="Floors Name")
    unit_names = fields.Char(compute='_compute_unit_names', string='Unit Names', store=True)
    monthly_rent = fields.Float(string='Monthly Income', compute='_compute_monthly_rent', store=True)
    market_value = fields.Float(string="Total Units Market Value", compute='compute_market_unit_value')
    # monthly_income = fields.Integer(string="Monthly Income")
    no_contracts = fields.Integer(string="No. of Contracts", compute='compute_contract_count')
    dp_no = fields.Integer(string="DP No")
    property_location = fields.Many2one('stock.location', string="Property Location",copy=False)
    income_account_id = fields.Many2one('account.account', string="Income Account")


    def compute_market_unit_value(self):
        for record in self:
            record.market_value = sum(record.unit_line.mapped('monthly_rent'))

    def create_property_location(self):
        for rec in self:
            if not rec.property_location:
                params = self.env['ir.config_parameter'].sudo()
                property_location_id = params.get_param('property_location_id', default=False)
                property_location = self.env['stock.location'].create({
                    'name': rec.name,
                    'location_id': property_location_id,
                    'usage': 'inventory',
                    'is_property': True
                })
                rec.property_location = property_location.id

    @api.model
    def create(self, vals_list):
        res = super(PropertyMaster, self).create(vals_list)
        res.create_property_location()
        return res

    def compute_contract_count(self):
        for rec in self:
            rec.no_contracts = False
            contract_count = self.env['property.contract'].search_count([('build_id', '=', rec.id)])
            rec.no_contracts = contract_count

    @api.depends('unit_line')
    def _compute_unit_names(self):
        for record in self:
            unit_names = ", ".join(record.unit_line.mapped('name'))
            record.unit_names = unit_names

    @api.depends('unit_line')
    def _compute_monthly_rent(self):
        for record in self:
            record.monthly_rent = sum(unit.monthly_rent for unit in record.unit_line)

    @api.depends('unit_line')
    def _compute_unit_names(self):
        for record in self:
            unit_names = ", ".join(record.unit_line.mapped('name'))
            record.unit_names = unit_names

    @api.depends('unit_line')
    def _compute_monthly_rent(self):
        for record in self:
            record.monthly_rent = sum(unit.monthly_rent for unit in record.unit_line)

    @api.onchange('vacant_units')
    def _compute_progress(self):
        total_unit = self.env['property.unit'].search_count([])
        for rec in self:
            occupied_units = self.env['property.unit'].search_count(
                [('property_id', '=', rec.id), ('state', 'not in', ['draft', 'vacant'])])
            if occupied_units < int(total_unit / 2):
                progress = 25
            if occupied_units == int(total_unit / 2):
                progress = 50
            elif occupied_units > int(total_unit / 2):
                progress = 75
            elif occupied_units == total_unit:
                progress = 100
            elif occupied_units == 0:
                progress = 0
            rec.progress = progress

    def action_view_units(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Units',
            'res_model': 'property.unit',
            'view_mode': 'kanban,tree,form',
            'domain': [('property_id', '=', self.id)],
            'context': "{'create': False, 'search_default_group_by_state': True}"
        }

    def _compute_address_url(self):
        for obj in self:
            a = [obj._get_country_name(), obj._get_state_name(), obj.city,
                 obj.street, ]
            obj.address_url = 'https://www.google.com/maps/search/{}' \
                              ''.format(', '.join([x for x in a if x]))

    def _get_country_name(self):
        self.ensure_one()
        return self.country_id.name or ''

    def action_close(self):
        if any(x == 'occupied' for x in self.unit_line.mapped('state')):
            raise UserError("Can't close the property - There are running Contracts for the Units in this Property")
        else:
            self.write({'state': 'close'})
            for rec in self.unit_line:
                rec.write({'state': 'close'})

    def action_reset(self):
        for rec in self.unit_line:
            if rec.state == 'close':
                rec.write({
                    'state': 'vacant'
                })
        self.write({'state': 'open'})

    def _get_state_name(self):
        self.ensure_one()
        return self.state_id.name or ''

    def _get_default_image(self, cr, uid, context=None):
        image_path = get_module_resource('hr', 'static/src/img', 'default_image.png')
        return tools.image_resize_image_big(open(image_path, 'rb').read().encode('base64'))

    # Geo Map view
    def action_map_view(self):
        url = self.address_url
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': url,
        }

    defaults = {
        'active': 1,
        'image': _get_default_image,
        'color': 0,
    }

    @api.model
    def _geo_localize(self, street='', zip='', city='', state='', country=''):
        geo_obj = self.env['base.geocoder']
        search = geo_obj.geo_query_address(street=street, zip=zip, city=city, state=state, country=country)
        result = geo_obj.geo_find(search, force_country=country)
        if result is None:
            search = geo_obj.geo_query_address(city=city, state=state, country=country)
            result = geo_obj.geo_find(search, force_country=country)
        return result

    def geo_localize(self):
        # We need country names in English below
        for data in self.with_context(lang='en_US'):
            result = self._geo_localize(data.street,
                                        data.pb_zip,
                                        data.city,
                                        data.state_id.name,
                                        data.country_id.name)

            if result:
                data.write({
                    'geo_lat': result[0],
                    'geo_lon': result[1]
                })
        return True

    @api.depends('unit_line')
    def _get_no_of_units(self):
        self.no_of_units = len(self.unit_line)


# Property Facility
class PropertyFacilityLine(models.Model):
    _name = 'property.facility.line'
    _description = "Property Facility Line"

    name = fields.Char(string="Name", required=True)
    facility_id = fields.Many2one('property.facilities', string="Facility", required=True)
    remarks = fields.Text(string="Remarks")
    property_id = fields.Many2one('property.master', ondelete='cascade', string="Property")


# Property Attachment
class PropertyAttachment(models.Model):
    _name = 'property.attachment'
    _description = "Property Attachment"

    name = fields.Char(string="Name", required=True)
    attachment_type_id = fields.Many2one('property.attachment.type', string="Type", required=True)
    attachment = fields.Binary(string="Attachment")
    remarks = fields.Text(string="Remarks")
    property_id = fields.Many2one('property.master', ondelete='cascade', string="Property")


class PropertyLand(models.Model):
    _name = 'property.land'
    _description = "Property Land"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Name", required="1")
    code = fields.Char(string="Serial no")
    area = fields.Char(string="Plot Area m2")
    company_id = fields.Many2one('res.company', string='Company', required=True, readonly=True,
                                 default=lambda self: self.env.company)
    municipality_no = fields.Char(string="Land Reference")
    map_no = fields.Char("Map no")
    schematic_map_no = fields.Char("Schematic Map no")
    plot_no = fields.Char("Plot no")
    sq_no = fields.Char("Sq no")
    way_no = fields.Char("Way no")
    street = fields.Char(string="Street", required=True)
    street2 = fields.Char('Street2', required=False, )
    latitude = fields.Char(string="Latitude")
    longitude = fields.Char(string="Longitude")
    pb_zip = fields.Char(string="Zip")
    city = fields.Char(string="City", required=True)
    state_id = fields.Many2one("res.country.state", string="State", required=True, ondelete='restrict')
    country_id = fields.Many2one('res.country', string="Country", ondelete='restrict')
    image = fields.Binary("Photo", attachment=True,
                          help="This field holds the image used as photo for the land, limited to 1024x1024px.")
    property_ids = fields.One2many('property.master', 'land_id')
    project_ids = fields.One2many('property.project', 'land_id', string="Projects")
    attachment_line = fields.One2many('property.unit.attachment', 'land_id', string="Attachment")
    partner_id = fields.Many2one('res.partner', string='Owner')
    _sql_constraints = [('code_uniq', 'unique(muncipality_no)', 'Plot Reference must be unique...!'), ]
    address_url = fields.Char(compute='_compute_address_url')
    market_value = fields.Float('Market Value')
    annual_rent = fields.Float('Annual Rent',compute='compute_annual_rent')
    no_of_projects = fields.Integer('No. of Projects', compute='compute_project_properties_units')
    no_of_properties = fields.Integer('No. of Properties', compute='compute_project_properties_units')
    no_of_units = fields.Integer('No. of Units', compute='compute_project_properties_units')
    land_type = fields.Char(string="Land Type")

    def compute_annual_rent(self):
        for rec in self:
            rec.annual_rent=False
            rec.annual_rent = sum(rec.project_ids.mapped('annual_rent'))
    def compute_project_properties_units(self):
        for rec in self:
            rec.no_of_projects = False
            rec.no_of_properties = False
            rec.no_of_units = False
            rec.no_of_projects = len(rec.project_ids)
            rec.no_of_properties = len(rec.project_ids.mapped('property_ids'))
            rec.no_of_units = len(rec.project_ids.mapped('property_ids').mapped('unit_line'))

    def _get_default_image(self, cr, uid, context=None):
        image_path = get_module_resource('hr', 'static/src/img', 'default_image.png')
        return tools.image_resize_image_big(open(image_path, 'rb').read().encode('base64'))

    def action_map_view(self):
        url = self.address_url
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': url,
        }

    defaults = {
        'active': 1,
        'image': _get_default_image,
        'color': 0,
    }

    def _get_state_name(self):
        self.ensure_one()
        return self.state_id.name or ''

    def _get_country_name(self):
        self.ensure_one()
        return self.country_id.name or ''

    def _compute_address_url(self):
        for obj in self:
            a = [obj._get_country_name(), obj._get_state_name(), obj.city,
                 obj.street, ]
            obj.address_url = 'https://www.google.com/maps/search/{}' \
                              ''.format(', '.join([x for x in a if x]))

    @api.model
    def _geo_localize(self, street='', zip='', city='', state='', country=''):
        geo_obj = self.env['base.geocoder']
        search = geo_obj.geo_query_address(street=street, zip=zip, city=city, state=state, country=country)
        result = geo_obj.geo_find(search, force_country=country)
        if result is None:
            search = geo_obj.geo_query_address(city=city, state=state, country=country)
            result = geo_obj.geo_find(search, force_country=country)
        return result

    def geo_localize(self):
        # We need country names in English below
        for data in self.with_context(lang='en_US'):
            result = self._geo_localize(data.street,
                                        data.pb_zip,
                                        data.city,
                                        data.state_id.name,
                                        data.country_id.name)

            if result:
                data.write({
                    'latitude': result[0],
                    'longitude': result[1]
                })
        return True

    @api.onchange('state_id')
    def _state_onchange(self):
        if self.state_id:
            self.country_id = self.state_id.country_id.id


class PropertyPlot(models.Model):
    _name = 'property.plot'
    _description = "Property Plot"

    name = fields.Char(string="Plot Name", required="1")
    code = fields.Char(string="Code")
    area = fields.Char(string="Area (m²)")
    municipality_no = fields.Char(string="Plot Reference")
    land_id = fields.Many2one('property.land', ondelete='cascade', string="Land")
    map_no = fields.Integer('Map No.')
    schemation_map_no = fields.Integer('Schemation Map No.')
    plot_no = fields.Integer('Plot No.')
    sq_no = fields.Integer('Sq No.')
    plot_area = fields.Char('Plot Area (m2)')
    street_name = fields.Char('Street Name')
    property_ids = fields.One2many('property.master', 'plot_id', readonly=False)

    _sql_constraints = [('code_uniq', 'unique(municipality_no)', 'Plot Reference must be unique...!'), ]

    def name_get(self):
        result = []
        for record in self:
            name = record.name
            if record.code:
                name = '{}  {}'.format(record.code, name)
            result.append((record.id, name))
        return result


class PropertyProjects(models.Model):
    _name = 'property.project'
    _description = "Projects"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Project", required="1")
    short_code = fields.Char(string="Code", required="1")
    land_id = fields.Many2one('property.land', string='Land')
    company_id = fields.Many2one(related='land_id.company_id', readonly=True, store=True)
    street = fields.Char('Street', readonly=False, store=True, related='land_id.street')
    street2 = fields.Char('Street2', readonly=False, store=True, related='land_id.street')
    zip = fields.Char('Zip', change_default=True, readonly=False, store=True, related='land_id.pb_zip')
    city = fields.Char('City', readonly=False, store=True, related='land_id.city')
    state_id = fields.Many2one(
        "res.country.state", string='State', readonly=False, store=True,
        domain="[('country_id', '=?', country_id)]", related='land_id.state_id')
    country_id = fields.Many2one(
        'res.country', string='Country', readonly=False, store=True, related='land_id.country_id')
    property_ids = fields.One2many('property.master', 'project_id', string="Properties")
    property_count = fields.Char('No. of Properties', compute="_compute_count")
    unit_count = fields.Char('No. of Units', compute="_compute_count")
    image = fields.Binary("Photo", attachment=True,
                          help="This field holds the image used as photo for the project, limited to 1024x1024px.")
    attachment_line = fields.One2many('property.project.attachment', 'project_id', string="Attachment")
    project_names = fields.Char(string='Unit Names', compute='_compute_project_names', store=True)
    occupied_project = fields.Integer(string="Occupied Project")
    market_value = fields.Float(string="Market Value", compute='compute_market_value')
    annual_rent = fields.Float(string="Annual Rent", compute='compute_annual_rent')
    contract_count = fields.Integer(string="Contract Count", compute='compute_contract_count')
    project_location = fields.Many2one('stock.location', string="Project Location",copy=False)

    def create_project_location(self):
        for rec in self:
            if not rec.project_location:
                params = self.env['ir.config_parameter'].sudo()
                property_location_id = params.get_param('property_location_id', default=False)
                project_location = self.env['stock.location'].create({
                    'name': rec.name,
                    'location_id': property_location_id,
                    'usage': 'inventory',
                    'is_property': True
                })
                rec.project_location = project_location.id

    @api.model
    def create(self, vals_list):
        res = super(PropertyProjects, self).create(vals_list)
        res.create_project_location()
        return res

    def compute_market_value(self):
        for rec in self:
            rec.market_value = sum(rec.property_ids.mapped('market_value'))

    def compute_annual_rent(self):
        for rec in self:
            rec.annual_rent = (sum(rec.property_ids.mapped('monthly_rent'))) * 12

    def compute_contract_count(self):
        for rec in self:
            rec.contract_count = False
            contract_count = self.env['property.contract'].search_count([('build_id.project_id', '=', rec.id)])
            rec.contract_count = contract_count

    @api.depends('property_ids')
    def _compute_project_names(self):
        for record in self:
            project_names = ", ".join(rec.name for rec in record.property_ids)
            record.project_names = project_names

    def _compute_count(self):
        for rec in self:
            count = 0
            for property in rec.property_ids:
                count += len(property.unit_line)
            rec.unit_count = count
            rec.property_count = len(rec.property_ids)


class PropertyProjectAttachment(models.Model):
    _name = 'property.project.attachment'
    _description = "Property Attachment"

    name = fields.Char(string="Name", required=True)
    attachment_type_id = fields.Many2one('property.attachment.type', string="Type", required=True)
    attachment = fields.Binary(string="Attachment")
    remarks = fields.Text(string="Remarks")
    project_id = fields.Many2one('property.project', ondelete='cascade', string="Project")


# Community
class PropertyCommunity(models.Model):
    _name = 'property.community'
    _description = "Property Community"

    name = fields.Char(string="Name", required="1")
    code = fields.Char(string="Code", required="1")
    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]


# Property Type
class PropertyType(models.Model):
    _name = 'property.type'
    _description = "Property Type"

    name = fields.Char(string="Name", required="1")
    code = fields.Char(string="Code", required="1")
    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]


# Floor Master
class propertyFloor(models.Model):
    _name = 'property.floor'
    _description = "Property Floor"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    @api.onchange('gross_area', 'com_area')
    def _onchange_floor_area(self):
        self.net_area = self.gross_area - self.com_area

    name = fields.Char(string="Name", required=True)
    code = fields.Char('code', required=True)
    level = fields.Char(string="Level", required=True)
    property_id = fields.Many2one('property.master', required=True, string="Property")
    gross_area = fields.Float(string="Total SQFT", required="1")
    com_area = fields.Float(string="Others (SQFT)", required="1")
    net_area = fields.Float(string="Net Area")
    unit_count = fields.Integer(string="No of Units", required="1")
    facility_line = fields.One2many('property.floor.facility.line', 'floor_id', 'Facilities')
    unit_line_id = fields.One2many('property.unit', 'floor_id', 'Units')


# Floor Facility
class PropertyFloorFacilityLine(models.Model):
    _name = 'property.floor.facility.line'
    _description = "Floor Facility Line"

    name = fields.Char(string="Name", required=True)
    facility_id = fields.Many2one('property.facilities', string="Facility", required=True)
    remarks = fields.Text(string="Remarks")
    floor_id = fields.Many2one('property.floor', ondelete='cascade', string="Floor")
    floor_name_id = fields.Many2one('floor.master', ondelete='cascade', string="Floor Name")


# Unit Master
class PropertyUnit(models.Model):
    _name = 'property.unit'
    _description = "Property Unit"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    state = fields.Selection([
        ('draft', 'Draft'),
        ('vacant', 'Vacant'),
        ('occupied', 'Occupied'),
        ('maintenance', 'Under Maintenance'),
        ('close', 'Closed')
    ], string='Status', readonly=True, default='draft')
    electricity_meter = fields.Selection(selection=[('water_meter', 'Water Meter'),
                                                    ('telec_omtel_number', 'Telec omtel number')])
    water_meter_number = fields.Char(string='Water Meter Number')
    db_number_internet = fields.Char(string='DB Number for Internet')
    destination_location_id = fields.Many2one('stock.location', string="Destination Location")
    unit_location = fields.Many2one('stock.location', "Unit Location",copy=False)

    def action_show_contract(self):
        action = self.env.ref('property_management.property_contract_action').read()[0]
        unit_id = self.id
        contract_ids = []
        unit_lines_in_contract = self.env['property.cont.unit'].search([('unit_id', '=', unit_id)])
        for line in unit_lines_in_contract:
            contract_ids.append(line.cont_id and line.cont_id.id)
            domain = []
        if not contract_ids:
            raise ValidationError("no contract found")
        domain.append(('id', 'in', contract_ids))
        action['domain'] = domain
        return action

    def create_property_unit_location(self):
        for rec in self:
            if not rec.unit_location:
                property_unit_location_id = rec.property_id.property_location
                property_unit_location = self.env['stock.location'].create({
                    'name': rec.name,
                    'location_id': property_unit_location_id.id,
                    'usage': 'inventory',
                    'is_property': True
                })
                rec.unit_location = property_unit_location.id

    def name_get(self):
        result = []
        for record in self:
            name = record.name
            if record.name:
                name = "%s/%s/%s" % (record.project_id.short_code, record.property_id.code, record.name)
            result.append((record.id, name))
        return result

    @api.model_create_multi
    def create(self, vals_list):
        res = super(PropertyUnit, self).create(vals_list)
        for vals in vals_list:
            unit_name = res.display_name
            product_pool = self.env['product.product']
            prod_val = {'name': unit_name,
                        'type': 'service',
                        'purchase_ok': False,
                        }
            product = product_pool.create(prod_val)
            res.product_id = product.id
        res.create_property_unit_location()
        return res

    def write(self, values):
        if values:
            if values.get('name'):
                new_name = values.get('name')
                if self.product_id:
                    self.product_id.name = new_name
        return super(PropertyUnit, self).write(values)

    @api.depends('start_date', 'stop_date')
    def _get_avail_date(self):
        for data in self:
            unit_id = data.id
            start_date = data.start_date
            stop_date = data.stop_date
            contract_line_obj = self.env['property.cont.unit']
            contract_line = contract_line_obj.search([('unit_id', '=', unit_id)])
            maxdate = date.today()
            for unit in contract_line:
                date1 = unit.cont_id and unit.cont_id.date_stop
                maxdate = max(date1, maxdate)
            if stop_date:
                data.available_date = False
            if start_date and maxdate:
                if maxdate > start_date and not stop_date:
                    data.available_date = maxdate
                else:
                    data.available_date = start_date
            else:
                data.available_date = start_date

    @api.depends('unit_contract_line.name', 'unit_contract_line', 'name')
    def _get_remarks(self):
        self.expiry_remarks = 'Not Used In Contracts'
        line = self.unit_contract_line
        if not line:
            self.expiry_remarks = 'Not Used In Contracts'
        dates = []
        for li in line:
            self.expiry_remarks = 'No Contract InProgress'
            if li.cont_id.state not in ('draft', 'post', 'cancel'):
                dates.append(li.cont_id.date_stop)
        if dates:
            self.expiry_remarks = 'Unit is not Available up to ' + str(max(dates))

    @api.onchange('floor_id')
    def _onchange_floor(self):
        if self.gross_area == 0 and self.floor_id.gross_area > 0 and self.floor_id.unit_count > 0:
            self.gross_area = self.floor_id.gross_area / self.floor_id.unit_count
        if self.common_area == 0 and self.floor_id.com_area > 0 and self.floor_id.unit_count > 0:
            self.common_area = self.floor_id.com_area / self.floor_id.unit_count

    @api.onchange('gross_area', 'common_area')
    def _onchange_unit_area(self):
        self.net_area = self.gross_area + self.common_area

    name = fields.Char(string="Name", required="1")
    expiry_remarks = fields.Char(string="Ex.Remarks", compute="_get_remarks", store=True)
    property_id = fields.Many2one('property.master', string="Property")
    current_rent = fields.Float(string="Current Rent", compute='_compute_annual_rent')
    annual_rent = fields.Float(string="Annual Rent", readonly="1", compute='_compute_monthly_rent')
    monthly_rent = fields.Float(string="Monthly Rent")
    unit_cat_id = fields.Many2one('property.unit.category', string="Category")
    floor_id = fields.Many2one('property.floor', string="Floor")
    unit_manager_id = fields.Many2one('res.users', string="Account Manager")
    product_id = fields.Many2one('product.product', string="CRM Product", readonly="1")
    municipality_num = fields.Char(string="Municipality")
    ew_contract_no = fields.Char(string="E & W Contract")
    gross_area = fields.Float(string="Gross Area")
    common_area = fields.Float(string="Balcony")
    net_area = fields.Float(string="Net Area")
    unit_type_id = fields.Many2one('property.unit.type', string="Unit Type")
    unit_sub_type_id = fields.Many2one('property.unit.sub.type', string="Unit Sub Type")
    room_type = fields.Many2one('room.type', string="Room Type")
    unit_view_id = fields.Many2one('property.unit.view', string="Unit View")
    unit_usage_id = fields.Many2one('property.unit.usage', string="Unit Usage")
    start_date = fields.Date(string="Start Date", help="Date - Unit First Available for Rent Out")
    stop_date = fields.Date(string="Stop Date", help="Date - Unit Discontnue from Renting Out")
    available_date = fields.Date(string="Available Date", compute="_get_avail_date")
    rent_line = fields.One2many('unit.rent.line', 'unit_id', string="List Rent")
    facility_line = fields.One2many('unit.facility.line', 'unit_id', string="Facility")
    attachment_line = fields.One2many('property.unit.attachment', 'unit_id', string="Attachment")
    unit_contract_line = fields.One2many('property.cont.unit', 'unit_id', string="Contract Unit Line")
    unit_asset_line = fields.One2many('asset.history', 'unit_id', string="Asset Lines")
    unit_complaint_line = fields.One2many('property.maintenance', 'unit_id', string="Complaint Lines")
    image = fields.Binary("Photo", attachment=True, related='product_id.image_1920',
                          help="This field holds the image used as photo for the employee, limited to 1024x1024px.")
    image_medium = fields.Binary("Medium-sized photo", attachment=True,
                                 help="Medium-sized photo of the employee. It is automatically " \
                                      "resized as a 128x128px image, with aspect ratio preserved. " \
                                      "Use this field in form views or some kanban views.")
    image_small = fields.Binary("Small-sized photo", attachment=True,
                                help="Small-sized photo of the employee. It is automatically " \
                                     "resized as a 64x64px image, with aspect ratio preserved. " \
                                     "Use this field anywhere a small image is required.")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)

    property_category = fields.Many2one('property.category')
    property_subcategory = fields.Many2one('property.subcategory')
    electricity_acc_no = fields.Char(string="Electricity Account NO.")
    water_acc_no = fields.Char(string="Water Account NO.")
    internet_acc_no = fields.Char(string="Internet Account NO.")
    active = fields.Boolean(string="Active", default=True)
    project_id = fields.Many2one('property.project', string="Project", related='property_id.project_id',
                                 readonly=True)
    land_id = fields.Many2one('property.land', string="Land", related='project_id.land_id',
                              readonly=True)
    company_id = fields.Many2one(related='land_id.company_id', readonly=True, store=True)
    facility_ids = fields.Many2many('property.facilities', string="Facilities")
    contract_line = fields.One2many('history.of.contract', 'contract_unit_id', string="Contract")
    floor_name_id = fields.Many2one('floor.master', string="Floor Name",
                                    domain="[('id', 'in', sub_floor_ids)]")
    sub_floor_ids = fields.Many2many(related='property_id.floor_ids', string="Sub Floor", readonly=True)
    furnished = fields.Selection(selection=[('furnished', 'Furnished'), ('unfurnished', 'Unfurnished')])
    constructed_date = fields.Date('Constructed Date')
    income_account_id = fields.Many2one('account.account', string="Income Account", related='property_id.income_account_id')


    @api.depends('monthly_rent')
    def _compute_monthly_rent(self):
        for rec in self:
            rec.annual_rent = False
            if rec.monthly_rent:
                rec.annual_rent = 12 * rec.monthly_rent

    def _compute_annual_rent(self):
        for record in self:
            contract_lines = self.env['property.cont.unit'].search([('unit_id', '=', self.id)])
            if contract_lines:
                for rec in contract_lines:
                    if rec.cont_id.state == 'progres':
                        record.current_rent = rec.list_rent
                    else:
                        record.current_rent = 0
            else:
                record.current_rent = 0

    def _get_default_image(self, cr, uid, context=None):
        image_path = get_module_resource('hr', 'static/src/img', 'default_image.png')
        return tools.image_resize_image_big(open(image_path, 'rb').read().encode('base64'))

    defaults = {
        'image': _get_default_image,
    }

    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]

    def button_confirm(self):
        """Button to confirm"""
        self.write({'state': 'vacant'})


# Unit List Rent
class UnitRentLine(models.Model):
    _name = 'unit.rent.line'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Unit Rent Line"

    name = fields.Char(string="Remarks")
    duration = fields.Selection([('mt', 'Monthly'), ('yr', 'Yearly'), ], string='Period', index=True, required=True,
                                default='yr')
    rent = fields.Float(string=" Rent")
    sqft = fields.Float(string="SQFT Rent")
    total_amount = fields.Float(string="Total Amt")
    payed_amount = fields.Float(string="Payed Amt", compute='compute_total_amount')
    balance_amount = fields.Float(string="Balance Amt", compute='compute_total_amount')
    unit_id = fields.Many2one('property.unit', ondelete='cascade', string="Unit")
    customer_id = fields.Many2one('res.partner', string="Customer")
    cont_id = fields.Many2one('property.contract', string="Contract")
    date_from = fields.Date(string="Date From", tracking=True, required=True)
    date_to = fields.Date(string="Date To", tracking=True, required=True)

    @api.depends('cont_id', 'total_amount')
    def compute_total_amount(self):
        for data in self:
            amount = 0.00
            for payment in data.cont_id.payment_line:
                if payment.kg_state == 'posted' and payment.type == 'payment':
                    if not payment.rev_move_id:
                        amount += payment.amount
                    if payment.rev_move_id and payment.sub_move_id:
                        amount += payment.amount
            data.payed_amount = amount
            data.balance_amount = data.total_amount - data.payed_amount

    @api.onchange('rent', 'sqft')
    def onchange_rent(self):
        if self.rent > 0 and self.sqft > 0:
            raise ValidationError("Monthly Rent OR SQFT Rent can't set Together!!!!")

        # Unit Facility


class UnitFacilityLine(models.Model):
    _name = 'unit.facility.line'
    _description = "Unit Facility Line"

    name = fields.Char(string="Name", required=True)
    facility_id = fields.Many2one('property.facilities', string="Facility", required=True)
    remarks = fields.Text(string="Remarks")
    unit_id = fields.Many2one('property.unit', ondelete='cascade', string="Unit")


# Unit Attachment
class PropertyUnitAttachment(models.Model):
    _name = 'property.unit.attachment'
    _description = "Property Unit Attachment"

    name = fields.Char(string="Name", required=True)
    attachment_type_id = fields.Many2one('property.attachment.type', string="Type", required=True)
    attachment = fields.Binary(string="Attachment")
    remarks = fields.Text(string="Remarks")
    unit_id = fields.Many2one('property.unit', ondelete='cascade', string="Unit")
    land_id = fields.Many2one('property.land', ondelete='cascade', string="Unit")


# Unit Type
class UnitCategory(models.Model):
    _name = 'property.unit.category'
    _description = "Unit Category"

    name = fields.Char(string="Name", required="1")
    code = fields.Char(string="Code", required="1")
    is_residential = fields.Boolean('Residential')
    is_commercial = fields.Boolean('Commercial')
    #    is_cost = fields.Boolean(string="Cost Booking")
    #    is_revenue = fields.Boolean(string="Revenue Booking")

    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]


# Unit Type
class UnitType(models.Model):
    _name = 'property.unit.type'
    _description = "Unit Type"

    name = fields.Char(string="Name", required="1")
    code = fields.Char(string="Code", required="1")
    category_id = fields.Many2one("property.unit.category", string="Category")

    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]


# Unit SUb Type
class UnitSubType(models.Model):
    _name = 'property.unit.sub.type'
    _description = "Unit Sub Type"

    name = fields.Char(string="Name", required="1")
    code = fields.Char(string="Code", required="1")
    is_cost = fields.Boolean(string="Cost Booking")
    is_revenue = fields.Boolean(string="Revenue Booking")

    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]


# Unit View
class UnitView(models.Model):
    _name = 'property.unit.view'
    _description = "Unit View"

    name = fields.Char(string="Name", required="1")
    code = fields.Char(string="Code", required="1")

    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]


# Unit Category
class UnitUsage(models.Model):
    _name = 'property.unit.usage'
    _description = "Unit Usage"

    name = fields.Char(string="Name", required="1")
    code = fields.Char(string="Code", required="1")

    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]


# Property Attachment Type
class AttachmentType(models.Model):
    _name = 'property.attachment.type'
    _description = "Attachment Type"

    name = fields.Char(string="Name", required="1")
    code = fields.Char(string="Code", required="1")

    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]


# Tenant Bank
class PropertyBank(models.Model):
    _name = 'property.bank'
    _description = "Property Bank"

    name = fields.Char(string="Bank", required="1")
    code = fields.Char(string="Code", required="1")


# Property Asset
class PropertyAccountAsset(models.Model):
    _inherit = 'account.asset'
    _description = "Account Asset"

    property_asset_id = fields.Many2one('property.asset', string="Realted Asset in Realestate")
    is_real_estate = fields.Boolean()
    asset_type_id = fields.Many2one('asset.type', string="Asset Type")

    @api.onchange('company_id')
    def onchange_company_id(self):
        self.is_real_estate = False
        if self.company_id.real_estate:
            self.is_real_estate = True

    #
    def create_real_estate(self):
        asset = self.env['property.asset'].create({
            'name': self.name,
            'asset_id': self.id
        })
        self.property_asset_id = asset.id

    def validate(self):
        res = super(PropertyAccountAsset, self).validate()
        self.create_real_estate()
        return res


class PropertyAsset(models.Model):
    _name = 'property.asset'
    _description = "Property Asset"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    property_id = fields.Many2one('property.master', string="Property")
    unit_id = fields.Many2one('property.unit', string="Unit")
    name = fields.Char("Name")
    assigned_date = fields.Date('Assigned Date')
    attachment_ids = fields.Many2many(comodel_name='ir.attachment', string="Attachments")
    image = fields.Binary("Photo", attachment=True,
                          help="This field holds the image used as photo for the employee, limited to 1024x1024px.")
    note = fields.Text("Notes")
    state = fields.Selection(
        [('unassigned', 'Not Assigned'), ('assigned', 'Assigned'), ('maintenance', 'Under Maintenance'),
         ('scrap', 'Scrap')], string='Status', default='unassigned')
    creation_date = fields.Date("Purchased Date", default=fields.Date.today())
    asset_history_lines = fields.One2many('asset.history', 'property_asset_id', string="Asset Allocation History")
    asset_id = fields.Many2one('account.asset', string="Related Asset")


class PropertyAssetLines(models.Model):
    _name = 'asset.history'
    _description = "Asset Allocation history"

    property_asset_id = fields.Many2one('property.asset', string="Property", domain="[('state', '=','unassigned')]",
                                        required=True)
    unit_id = fields.Many2one('property.unit', string="Unit")
    property_id = fields.Many2one('property.master', string="Property")
    from_date = fields.Date("From Date", default=fields.Date.today())
    to_date = fields.Date("To Date")
    is_assigned = fields.Boolean('Is Assigned', default=True)
    is_maintenance = fields.Boolean('Is maintenance', default=True)

    @api.onchange('property_asset_id')
    def _onchange_property_asset_id(self):
        if self.property_asset_id:
            self.property_asset_id.state = 'assigned'

    def action_unassign(self):
        for rec in self:
            if not rec.to_date or rec.from_date > rec.to_date:
                raise UserError("Please enter a valid Release Date")
            rec.property_asset_id.state = 'unassigned'
            rec.is_assigned = False

    def action_maintenance(self):
        for rec in self:
            if not rec.to_date or rec.from_date > rec.to_date:
                raise UserError("Please enter a valid Release Date for Maintenance")
            rec.property_asset_id.state = 'maintenance'
            rec.is_maintenance = False


class PropertyAmenities(models.Model):
    _name = 'property.amenities'
    _description = "Property Amenities"

    name = fields.Char('Name')


class PropertyAmenitiesLines(models.Model):
    _name = 'property.amenities.lines'
    _description = "Property Amenities Line"
    #
    amenities_id = fields.Many2one('property.amenities', string="Amenity")
    property_amenities_line_id = fields.Many2one('property.master', string="Amenity")


class Facilities(models.Model):
    _name = "property.facilities"
    _description = 'Facilities'

    name = fields.Char(string='Name')
    code = fields.Char(string='Code')

    _sql_constraints = [('code_uniq', 'unique(code)', 'Code must be unique...!'), ]


class PropertyCategory(models.Model):
    _name = 'property.category'
    _description = 'Property Category'

    name = fields.Char(string="Name")


class PropertySubCategory(models.Model):
    _name = 'property.subcategory'
    _description = 'Property Sub Category'

    name = fields.Char(string="Name")


class RoomType(models.Model):
    _name = "room.type"
    _description = 'Room Type'

    name = fields.Char(string="Name")
    code = fields.Char(string="Code")
    no_of_room = fields.Integer(string="No of Room")
    unit_id = fields.Many2one('property.unit.type')

    def name_get(self):
        result = []
        for record in self:
            name = record.name
            if record.code:
                name = '{}  ({})'.format(name, record.code)
            result.append((record.id, name))
        return result


class HistoryOfContract(models.Model):
    _name = 'history.of.contract'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "History Of Contract"

    contract_unit_id = fields.Many2one('property.unit', string="Contract")
    contract_id = fields.Many2one('property.contract', string="Contract")
    state = fields.Selection(related="contract_id.state")


class FloorMaster(models.Model):
    _name = 'floor.master'
    _description = "Floor Master"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Floor Name")
    floor_number = fields.Integer(string="Floor Number")


class AssetType(models.Model):
    _name = 'asset.type'
    _description = "Asset Type Master"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Name")
