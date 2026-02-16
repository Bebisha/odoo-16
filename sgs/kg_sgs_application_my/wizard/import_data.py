import base64
import csv
import io
from datetime import datetime, date, timedelta


from odoo import models, fields, _, api
from odoo.exceptions import ValidationError, UserError
from tempfile import TemporaryFile
import openpyxl

class ImportDate(models.TransientModel):
    _name = "import.wizard"
    _description = 'Importing Application '

    data_file = fields.Binary(string="Template File", required=True)
    service_type = fields.Selection([
        ('ecas', "ECAS"),
        ('eqm', "EQM")], required=True)
    partner_id = fields.Many2one('res.partner', 'Company', required=True, domain="[('is_company','=',True)]")
    attention_ids = fields.Many2many('res.partner', string='Customers', domain="[('parent_id', '=', partner_id)]")
    section_id = fields.Many2one('sgs.section', 'Sections', required=True)
    regulation_id = fields.Many2one('sgs.regulation', 'Regulation')
    product_category_id = fields.Many2one('sgs.product.category', 'Product Category', required=True)
    sub_category_id = fields.Many2one('sgs.sub.category', 'Sub Category', required=True)

    def update_file(self, _logger=None):
        try:
            file = base64.b64decode(self.data_file)

            with TemporaryFile('wb+') as earnings_ded_fileobj:
                earnings_ded_fileobj.write(file)
                earnings_ded_fileobj.seek(0)
                workbook = openpyxl.load_workbook(earnings_ded_fileobj, data_only=True)
                sheet = workbook.active
                sequence_code = f"sgs.portal.{self.service_type.lower()}"
                sequence_number = self.env['ir.sequence'].sudo().next_by_code(sequence_code)
                if not sequence_number:
                    raise UserError(f"Sequence code '{sequence_code}' not found in system.")
                current_date = datetime.now()
                month_year = current_date.strftime('%m/%y')
                sequence = f"SGS-{self.service_type.upper()}-{month_year}-{sequence_number}"
                counter = 1
                application_data = []
                for row in sheet.iter_rows(min_row=2, values_only=True):
                    product_name = row[0]
                    brand = row[1]
                    model_no = row[2]
                    test_report_date = row[3]
                    test_report = row[4]
                    factory = row[5]
                    standard = row[6]
                    dimension_size = row[7]
                    barcode = row[8]
                    country_of_origin = row[9]
                    standard_id = self.get_standard_id(standard)
                    product_id = self.env['sgs.product'].create({
                        'name': product_name,
                        'brand_name': brand,
                        'model_no': model_no,
                        'test_report_date': self.convert_test_report_date(test_report_date),
                        'test_report': test_report,
                        'factory': factory,
                        'standard': standard_id,
                        'dimension_size': dimension_size,
                        'barcode': barcode,
                        'country_id': self.get_country_id(country_of_origin),
                    })
                    product_ids = [product_id.id]
                    application_name = f"{sequence}-{counter:03}"
                    application_data.append({
                        'application_name': application_name,
                        'product_ids': product_ids,
                        'partner_id': self.partner_id.id,
                        'section_id': self.section_id.id,
                        'service_type': self.service_type,
                        'sub_category_id': self.sub_category_id.id,
                        'regulation_id': self.regulation_id.id,
                        'product_category_id': self.product_category_id.id,
                    })
                    counter += 1
                sorted_application_data = sorted(application_data, key=lambda x: x['application_name'])
                for app in sorted_application_data:
                    self.env['sgs.application'].create({
                        'name_bool': True,
                        'name': app['application_name'],
                        'partner_id': app['partner_id'],
                        'section_id': app['section_id'],
                        'service_type': app['service_type'],
                        'sub_category_id': app['sub_category_id'],
                        'regulation_id': app['regulation_id'],
                        'product_category_id': app['product_category_id'],
                        'product_ids': [(6, 0, app['product_ids'])],
                    })


        except Exception as e:
            _logger.exception("Error while updating the file: %s", str(e))
            raise

    def convert_test_report_date(self, test_report_date):
        """ Helper function to convert the test report date from various formats """
        if isinstance(test_report_date, str):
            try:
                if test_report_date.isdigit():
                    base_date = datetime(1899, 12, 30)
                    return base_date + timedelta(days=int(test_report_date))
                return datetime.strptime(test_report_date, '%Y-%m-%d')  # Default format
            except ValueError:
                raise ValueError(f"Invalid 'testreportdate' format: {test_report_date}")
        return test_report_date

    def get_country_id(self, country_name):
        """ Helper function to find country id by name """
        if country_name:
            country = self.env['res.country'].sudo().search([('name', '=', country_name.strip())], limit=1)
            return country.id if country else False
        return False

    def get_standard_id(self, standard):
        """ Helper function to find the standard ID by its name or create a new one if it doesn't exist """
        if isinstance(standard, str):
            standard_record = self.env['sgs.standard'].sudo().search([('name', '=', standard.strip())], limit=1)
            if standard_record:
                return standard_record.id
            else:
                new_standard = self.env['sgs.standard'].sudo().create({
                    'name': standard.strip(),
                })
                return new_standard.id
        return False
