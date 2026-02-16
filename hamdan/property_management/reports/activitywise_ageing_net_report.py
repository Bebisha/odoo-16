# -*- coding: utf-8 -*-
from datetime import datetime

from odoo import api, models
from dateutil.relativedelta import relativedelta


class Activitywise_Ageing_net(models.AbstractModel):
    _name = 'report.property_management.ageing_net_pdf_template'
    _description = 'ActvityWise Ageing Net Balance '

    def get_aging_detail(self, record):
        res = {}
        period_length = record.period_length
        start = record.date_from
        for i in range(7)[::-1]:
            stop = start - relativedelta(days=period_length)
            res[str(i)] = {
                'name': (i != 0 and (str((7 - (i + 1)) * period_length) + '-' + str((7 - i) * period_length)) or (
                        '+' + str(6 * period_length))),
                'value': 'Values',
                'stop': start.strftime('%Y-%m-%d'),
                'start': (i != 0 and stop.strftime('%Y-%m-%d') or False),
            }
            start = stop - relativedelta(days=1)
        return res

    def get_contract(self, record):
        contract_pool = record.env['property.contract'].search([])
        if record.business_partner_id:
            contract_pool = record.env['property.contract'].search(
                [('customer_id', '=', record.business_partner_id.id)])
        return contract_pool

    def get_aging_quantity(self, record, contract, to_date=False):
        if to_date:
            contract = contract.with_context(to_date=to_date)
        if record.business_partner_id:
            contract = contract.with_context(customer=record.business_partner_id.id)
        return contract.total_value

    def create_table_header(self, record, res):
        record_list = {'col_0': 'Business Partner',
                       'col_1': res['6']['name'],
                       'col_2': res['5']['name'],
                       'col_3': res['4']['name'],
                       'col_4': res['3']['name'],
                       'col_5': res['2']['name'],
                       'col_6': res['1']['name'],
                       'col_7': res['0']['name'],
                       'col_8': 'Unallocated receipts',
                       'col_9': 'Customer Prepayment',
                       'col_10': 'Total Amount',
                       }
        return record_list

    def get_aging_start_quantity(self, record, partner, contract_values, res):
        stop_date = datetime.strptime(res['stop'], '%Y-%m-%d').date()
        contracts = contract_values.filtered(
            lambda
                x: x.con_date <= stop_date and x.customer_id.id == partner.id and x.company_id.id == record.company_id.id)
        if res['start']:
            start_date = datetime.strptime(res['start'], '%Y-%m-%d').date()

            contracts = contract_values.filtered(
                lambda
                    x: x.con_date <= stop_date and x.con_date >= start_date and x.customer_id.id == partner.id and x.company_id.id == record.company_id.id)
        total_value = sum(contracts.mapped('total_value'))
        return total_value

    def create_table_values(self, record, res, contract_values):
        lst = [0, 0, 0, 0, 0, 0, 0]
        lst_val = [0, 0, 0, 0, 0, 0, 0]
        table_values = []
        partner_id = contract_values.mapped('customer_id')
        for partner in partner_id:
            quantity_values = {}
            col_qty = 3
            total_amount = 0
            for i in range(7)[::-1]:
                amount = self.get_aging_start_quantity(record, partner, contract_values, res[str(i)])
                lst[i] += amount
                quantity_values['col_' + str(col_qty)] = amount
                col_qty += 2
                total_amount += amount
            quantity_values['col_' + str(col_qty)] = total_amount or 0
            if total_amount != 0:
                table_values.append({'col_0': partner.name, 'quantity_values': quantity_values})

        # for contract in contract_values:
        #     quantity_values = {}
        #     table_values.append({'col_0': contract.customer_id.name,
        #                          'quantity_values': quantity_values
        #                          })
        #     col_qty = 3
        #     for i in range(7)[::-1]:
        #         from_qty = to_qty = 0
        #         from_qty = self.get_aging_quantity(record, contract, res[str(i)]['stop'])
        #         if res[str(i)]['start']:
        #             to_qty = self.get_aging_quantity(record, contract, res[str(i)]['start'])
        #
        #         qty = from_qty - to_qty
        #         lst[i] += qty
        #         quantity_values['col_' + str(col_qty)] = qty
        #         quantity_values['col_' + str(col_qty + 1)] = qty or 0.00
        #         col_qty += 2
        return table_values

    def _get_report_values(self, docids, data=None):
        docs = self.env['activitywise.ageing.debit'].browse(docids)
        return {
            'doc_ids': docs.ids,
            'doc_model': 'activity.ageing',
            'docs': docs,
            'get_aging_detail': self.get_aging_detail,
            'get_contract': self.get_contract,
            'create_table_header': self.create_table_header,
            'create_table_values': self.create_table_values
        }
