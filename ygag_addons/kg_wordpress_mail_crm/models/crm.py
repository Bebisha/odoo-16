# -*- coding: utf-8 -*-
from odoo import models
from bs4 import BeautifulSoup
import re
from odoo import fields, models, _

from odoo.addons.test_convert.tests.test_env import field


class KGCrmLead(models.Model):
    _inherit = 'crm.lead'

    country_name = fields.Char('Country Name')
    looking_for = fields.Char('Looking For')
    no_of_employee = fields.Char('No Of Employee')

    def fetch_mail_datas(self):
        lead_id = self.env['crm.lead'].sudo().search(
            [('mobile', '=', False), ('contact_name', '=', False), ('type', '=', 'lead'), ('message_ids', '!=', False)])
        for rec in lead_id:
            email_id = self.env['mail.message'].sudo().search(
                [('res_id', '=', rec.id), ('model', '=', 'crm.lead'), ('message_type', '=', 'email')])
            if email_id:
                mail_content = BeautifulSoup(email_id.body, "lxml").text
                mail_content = mail_content.replace("\xa0", " ").strip()
                if mail_content.find('Customer Name. :') == -1:
                    continue
                elif mail_content.find('Business Email :') == -1:
                    continue
                elif mail_content.find('Mobile Number :') == -1:
                    continue
                elif mail_content.find('Looking For. :') == -1:
                    continue
                elif mail_content.find('Number Of Employees :') == -1:
                    continue
                patterns = {
                    "Customer Name": r"Customer Name\.\s*:\s*(.*?)Business Email",
                    "Business Email": r"Business Email\s*:\s*(.*?)Mobile Number",
                    "Mobile Number": r"Mobile Number\s*:\s*(.*?)Company Name",
                    "Company Name": r"Company Name\s*:\s*(.*?)Job Title",
                    "Job Title": r"Job Title\s*:\s*(.*?)Country",
                    "Country": r"Country\s*:\s*(.*?)Looking For",
                    "Looking For": r"Looking For\.\s*:\s*(.*?)Number Of Employees",
                    "Number Of Employees": r"Number Of Employees\s*:\s*(.*)",
                }
                extracted_data = {}
                for key, pattern in patterns.items():
                    match = re.search(pattern, mail_content)
                    if match:
                        extracted_data[key] = match.group(1)
                    else:
                        extracted_data[key] = None
                country_id = self.env['res.country'].sudo().search([('name', 'ilike', extracted_data.get('Country'))],
                                                                   limit=1)
                rec.sudo().update({'contact_name': extracted_data.get('Customer Name'),
                                   'email_from': extracted_data.get('Business Email'),
                                   'mobile': extracted_data.get('Mobile Number'),
                                   'partner_name': extracted_data.get('Company Name'),
                                   'function': extracted_data.get('Job Title'),
                                   'country_id': country_id.id if country_id else False,
                                   'name': extracted_data.get('Looking For'),
                                   'looking_for': extracted_data.get('Looking For'),
                                   'no_of_employee': extracted_data.get('Number Of Employees'),
                                   'country_name': extracted_data.get('Country'),
                                   })
