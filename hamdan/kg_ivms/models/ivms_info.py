# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
import requests, json
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class IvmsInfo(models.Model):
    _name = 'ivms.info'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'IVMS Info'

    vehicle_reg_no = fields.Char('Vehicle Registration no')
    fleet_id = fields.Many2one('fleet.vehicle', 'Vehicle')
    driver = fields.Char('Driver')

    def _cron_sync_from_ivms(self):
        company_id = self.env['res.company'].search([('transport', '=', True)], limit=1)
        api_key = company_id.api_key
        contactor_no = company_id.contractor_no
        login_url = company_id.login_url
        vehicle_url = company_id.vehicle_url
        driver_url = company_id.driver_url
        event_update_url = company_id.event_update_url
        user_name = company_id.user_name
        password = company_id.password
        # API call to get loginToken
        if api_key and contactor_no and login_url and vehicle_url and driver_url and event_update_url and user_name and password:
            login_url = company_id.login_url + '?api_key=' + api_key
            headers_1 = {
                "Content-Type": "application/json",
            }
            body = {
                "userName": user_name,
                "password": password
            }
            response1 = requests.post(login_url, data=json.dumps(body), headers=headers_1)
            result1 = False
            if response1.status_code != 404:
                result1 = json.loads(response1.text)
                if 'error' in result1:
                    _logger.error(result1['error'])

            # # API call to get VehicleDetails
            if result1:
                vehicle_details_url = company_id.vehicle_url + '?api_key=' + api_key
                headers_2 = {
                    "Content-Type": "application/json",
                }
                body = {
                    "workFlowName": "getPDOVehicleDetails",
                    "loginToken": result1.get('loginToken'),
                    "workFlowParams": {
                        "contractorNo": contactor_no
                    }
                }
                response2 = requests.post(vehicle_details_url, data=json.dumps(body), headers=headers_2)
                result2 = json.loads(response2.text)

                # # API call to get DriverDetails
                driver_url = company_id.driver_url + '?api_key=' + api_key
                body = {
                    "workFlowName": "getPDODriverDetails",
                    "loginToken": result1.get('loginToken'),
                    "workFlowParams": {
                        "contractorNo": contactor_no
                    }
                }
                fleet_driver_obj = self.env['res.partner'].sudo()

                response3 = requests.post(driver_url, data=json.dumps(body), headers=headers_2)
                result3 = json.loads(response3.text)
                if 'error' in result2 and result2['error'] not in [None, 'None', 'null']:
                    _logger.error(result2['error'], stack_info=True)

                if 'error' in result3 and result3['error'] not in [None, 'None', 'null']:
                    _logger.error(result3['error'], stack_info=True)
                if result3.get('data'):
                    for item in result3.get('data'):
                        driver_id = fleet_driver_obj.search([('ivms_driver_id', '=', item.get('driver_id'))], limit=1)
                        if item.get('driver_name'):
                            current_status = True
                            if item.get('current_status') == 'INACTIVE':
                                current_status = False
                            if not driver_id:
                                driver_id = fleet_driver_obj.create({
                                    "name": item.get('driver_name'),
                                    'email': item.get('sup_email_id'),
                                    'phone': item.get('mobile_no'),
                                    'ivms_driver_id': item.get('driver_id'),
                                    'site_id': item.get('site_id'),
                                    'is_driver': True,
                                    'driving_permit_expiration': item.get(
                                        'driving_permit_expiration') or fields.Datetime.now()
                                })
                            elif driver_id:
                                driver_id.update({'mobile': item.get('mobile_no'), 'active': current_status})
                fleet_vehicle_obj = self.env['fleet.vehicle'].sudo()
                fleet_vehicle_model_obj = self.env['fleet.vehicle.model'].sudo()
                fleet_brand_obj = self.env["fleet.vehicle.model.brand"].sudo()
                fleet_contract_obj = self.env["fleet.vehicle.log.contract"].sudo()
                if result2.get('data'):
                    for item in result2.get('data'):
                        if item.get('make_model'):
                            make = item.get('make_model').split('/')[0]
                            model = item.get('make_model').split('/')[1]
                            vehicle_id = fleet_vehicle_obj.search([('ivms_vehicle_id', '=', item.get('vehicle_id'))],
                                                                  limit=1)
                            model_id = fleet_vehicle_model_obj.search([('name', 'ilike', model)], limit=1)
                            driver_id = fleet_driver_obj.search(
                                [('ivms_driver_id', '=', item.get('default_driver_id'))],
                                limit=1)
                            brand_id = fleet_brand_obj.search([('name', 'ilike', make)], limit=1)
                            contract_id = fleet_contract_obj.search([('name', '=', item.get('contract_no'))], limit=1)
                            date_created = fields.Datetime.now()

                            if not brand_id:
                                brand_id = fleet_brand_obj.create({
                                    "name": make,
                                })

                            if not model_id:
                                model_id = fleet_vehicle_model_obj.create({
                                    "name": model,
                                    "brand_id": brand_id.id,
                                })
                            if not vehicle_id:
                                vehicle_id = fleet_vehicle_obj.create({'model_id': model_id.id,
                                                                       # 'user_id': driver_id.id if driver_id else False,
                                                                       'driver_id': driver_id.id if driver_id else False,
                                                                       'company_id': self.env.company.id,
                                                                       'location': item.get('site_id'),
                                                                       'ivms_vehicle_id': item.get('vehicle_id'),
                                                                       'license_plate': item.get('license_plate'),
                                                                       'first_trip_date': item.get(
                                                                           'first_trip_date') or date_created,
                                                                       'last_trip_date': item.get(
                                                                           'last_trip_date') or date_created,
                                                                       'static_speed_limit': item.get(
                                                                           'static_speed_limit'),
                                                                       })
                            else:
                                vehicle_id.update({'model_id': model_id.id,
                                                   # 'user_id': driver_id.id if driver_id else False,
                                                   'driver_id': driver_id.id if driver_id else False,
                                                   'company_id': self.env.company.id,
                                                   'location': item.get('site_id'),
                                                   'ivms_vehicle_id': item.get('vehicle_id'),
                                                   'license_plate': item.get('license_plate'),
                                                   'first_trip_date': item.get('first_trip_date') or date_created,
                                                   'last_trip_date': item.get('last_trip_date') or date_created,
                                                   'static_speed_limit': item.get('static_speed_limit')})
                            if not contract_id:
                                contract_id = fleet_contract_obj.create({
                                    'name': item.get('contract_no'),
                                    'vehicle_id': vehicle_id.id,
                                    'company_id': self.env.company.id})
                event_update_url = event_update_url + '?api_key=' + api_key

                presentDate = datetime.now()
                odo_meter = self.env['fleet.vehicle.odometer'].search([], limit=1, order='id desc')
                if not odo_meter:
                    fromDate_unix_timestamp = int(datetime.timestamp(presentDate - relativedelta(years=1)) * 1000)
                    toDate_unix_timestamp = int(datetime.timestamp(presentDate) * 1000)
                else:
                    fromDate_unix_timestamp = int(datetime.timestamp(odo_meter.create_date) * 1000)
                    toDate_unix_timestamp = int(datetime.timestamp(presentDate) * 1000)

                body = {
                    "workFlowName": "getPDOEventsUpdates",
                    "loginToken": result1.get('loginToken'),
                    "workFlowParams": {
                        "fromDate": fromDate_unix_timestamp,
                        "toDate": toDate_unix_timestamp,
                        "contractorNo": contactor_no
                    }
                }
                response4 = requests.post(event_update_url, data=json.dumps(body), headers=headers_2)
                if response4.status_code != 504:
                    result4 = json.loads(response4.text)
                    if 'error' in result4 and result4['error'] not in [None, 'None', 'null']:
                        _logger.error(result4['error'], stack_info=True)
                    if result4.get('data'):
                        for item in result4.get('data'):
                            vehicle_id = fleet_vehicle_obj.search([('ivms_vehicle_id', '=', item.get('vehicle_id'))],
                                                                  limit=1)
                            driver_id = fleet_driver_obj.search([('ivms_driver_id', '=', item.get('driver_id'))],
                                                                limit=1)
                            if item.get('driver_name'):
                                current_status = True
                                if item.get('current_status') == 'INACTIVE':
                                    current_status = False
                                if not driver_id and item.get('driver_id'):
                                    driver_id = fleet_driver_obj.create({
                                        "name": item.get('driver_name'),
                                        'ivms_driver_id': item.get('driver_id') if item.get('driver_id') else item.get(
                                            'default_driver_id'),
                                        'site_id': item.get('site_id'),
                                        'partner_share': True,
                                        'is_driver': True,
                                        'active': current_status
                                    })

                            fleet_vehical_odometer = self.env['fleet.vehicle.odometer'].create({
                                'value': item.get('distance_travelled'),
                                'date': fields.Datetime.now().date(),
                                'vehicle_id': vehicle_id.id,
                                'driver_id': driver_id.id if driver_id else False
                            })

        else:
            raise UserError("Please enter valid credentials inside Setting->Company->IVMS credentials")
