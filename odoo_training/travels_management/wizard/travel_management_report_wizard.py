from odoo import models, fields, _, tools
from odoo.exceptions import ValidationError
import io
import json
from odoo.tools import date_utils
from odoo.tools.misc import xlsxwriter
import time
import datetime


class TravelManagementReportWizard(models.TransientModel):
    _name = 'travel.management.report.wizard'
    _description = 'Travel Management Report Wizard'

    from_date = fields.Date(string='From Date',default=datetime.datetime.now(), required=True)
    to_date = fields.Date(string='To Date', default=fields.Date.today())
    booking_id = fields.Many2one('travel.management', string='Travel Booking')
    partner_id = fields.Many2one('res.partner', string=" Choose Customers")

    def pdf_report(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        if not self.partner_id:
            raise ValidationError("Choose customer")
        query = """
                  SELECT 
                      st.name as service_types_id,
                      sl.name->>'en_US' as source_location,
                      dl.name->>'en_US' as destination_location,
                      
                      CASE travel_management.state
                          WHEN 'draft' THEN 'Draft'
                          WHEN 'confirmed' THEN 'Confirmed'
                          WHEN 'expired' THEN 'Expired' 
                      END as status
                  FROM 
                    travel_management 
                  LEFT JOIN 
                    res_country sl ON travel_management.source_location = sl.id
                  LEFT JOIN 
                    res_country dl ON travel_management.destination_location = dl.id
                  LEFT JOIN 
                    service_types st ON travel_management.service_types_id = st.id
                  WHERE 
                    customer_id = %s AND
                    booking_date >= '%s' AND
                    booking_date <= '%s' 
                    """ % (self.partner_id.id, self.from_date, self.to_date)

        self.env.cr.execute(query)
        booking_list = self.env.cr.dictfetchall()
        print(booking_list, "jhfcxzzzzzzz")

        # if booking_list:
        #     raise ValidationError("Choose product or customer")

        data = {'from_date': self.from_date, 'to_date': self.to_date,
                'partner_id': self.partner_id.name, 'booking_list': booking_list, 'booking_id': self.booking_id,
                }
        return self.env.ref('travels_management.action_travel_management_report_pdf').report_action(self, data=data)

    def print_xlsx(self):
        if self.from_date > self.to_date:
            raise ValidationError('Start Date must be less than End Date')
        tools.drop_view_if_exists(self.env.cr, self._table)
        if not self.partner_id:
            raise ValidationError("Choose customer")
        query = """
                          SELECT 
                              st.name as service_types_id,
                              sl.name->>'en_US' as source_location,
                              dl.name->>'en_US' as destination_location,

                              CASE travel_management.state
                                  WHEN 'draft' THEN 'Draft'
                                  WHEN 'confirmed' THEN 'Confirmed'
                                  WHEN 'expired' THEN 'Expired' 
                              END as status
                          FROM 
                            travel_management 
                          LEFT JOIN 
                            res_country sl ON travel_management.source_location = sl.id
                          LEFT JOIN 
                            res_country dl ON travel_management.destination_location = dl.id
                          LEFT JOIN 
                            service_types st ON travel_management.service_types_id = st.id
                          WHERE 
                            customer_id = %s AND
                            booking_date >= '%s' AND
                            booking_date <= '%s' 
                            """ % (self.partner_id.id, self.from_date, self.to_date)

        self.env.cr.execute(query)
        booking_list = self.env.cr.dictfetchall()
        print(booking_list, "jhfcxzzzzzzz")

        # if booking_list:
        #     raise ValidationError("Choose product or customer")

        data = {'from_date': self.from_date, 'to_date': self.to_date,
                'partner_id': self.partner_id.name, 'booking_list': booking_list, 'booking_id': self.booking_id,
                }
        return {
            'type': 'ir.actions.report',
            'data': {'model': 'travel.management.report.wizard',
                     'options': json.dumps(data,
                                           default=date_utils.json_default),
                     'output_format': 'xlsx',
                     'report_name': 'Travels Management Report',
                     },
            'report_type': 'xlsx',
        }

    def get_xlsx_report(self, data, response):
        from_date = data['from_date']
        to_date = data['to_date']
        partner_id = data['partner_id']
        booking_list = data['booking_list']
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet()
        cell_format = workbook.add_format(
            {'font_size': '12px', 'align': 'center'})
        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '20px'})
        from_date_formate = datetime.datetime.strptime(from_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        to_date_formate = datetime.datetime.strptime(to_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        txt = workbook.add_format({'font_size': '10px', 'align': 'center'})
        header_row_style = workbook.add_format({'bold': True, 'align': 'center', 'border': True})
        sheet.merge_range('B2:I3', 'Travels Management Report', head)
        sheet.merge_range('A8:B8', 'From Date:', cell_format)
        sheet.merge_range('C8:D8', from_date_formate, txt)
        sheet.write('G8', 'To Date:', cell_format)
        sheet.merge_range('H8:I8', to_date_formate, txt)
        if partner_id:
            sheet.merge_range('D5:G6', partner_id, head)
            print('customer_list bgdfgdg', partner_id)
            row = 9
            col = 0
            sl_no = 1
            sheet.write(row, col, 'Sl.No', header_row_style)
            sheet.merge_range(row, col + 1, row, col + 3, 'Source Location', header_row_style)
            sheet.merge_range(row, col + 4, row, col + 6, 'Destination Location', header_row_style)
            sheet.merge_range(row, col + 7, row, col + 8, 'Vehicle Type', header_row_style)
            sheet.write(row, col + 9, 'State', header_row_style)
            row += 2
            for book in booking_list:
                sheet.write(row, col, sl_no, txt)
                sheet.merge_range(row, col + 1, row, col + 3, book['source_location'], txt)
                sheet.merge_range(row, col + 4, row, col + 6, book['destination_location'], txt)
                sheet.merge_range(row, col + 7, row, col + 8, book['service_types_id'], txt)
                sheet.write(row, col + 9, book['status'], txt)
                row += 1
                sl_no = sl_no + 1
        workbook.close()
        output.seek(0)
        response.stream.write(output.read())
        output.close()
