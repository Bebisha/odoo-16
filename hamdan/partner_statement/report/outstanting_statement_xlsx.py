# Author: Christopher Ormaza
# Copyright 2021 ForgeFlow S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from datetime import datetime

from odoo import _, fields, models

from odoo.addons.report_xlsx_helper.report.report_xlsx_format import FORMATS


class OutstandingStatementXslx(models.AbstractModel):
    _name = "report.p_s.report_outstanding_statement_xlsx"
    _description = "Outstanding Statement XLSL Report"
    _inherit = "report.report_xlsx.abstract"

    def _get_report_name(self, report, data=False):
        company_id = data.get("company_id", False)
        report_name = _("Outstanding Statement")
        if company_id:
            company = self.env["res.company"].browse(company_id)
            suffix = " - {} - {}".format(company.name, company.currency_id.name)
            report_name = report_name + suffix
        return report_name

    def _write_currency_lines(self, row_pos, sheet, partner, currency, data):
        partner_data = data.get("data", {}).get(partner.id, {})
        currency_data = partner_data.get("currencies", {}).get(currency.id)
        account_type = data.get("account_type", False)
        row_pos += 1
        # statement_header = _("%(payable)sStatement up to %(end)s in %(currency)s") % {
        #     "payable": account_type == "payable" and _("Supplier ") or "",
        #     "end": partner_data.get("end"),
        #     "currency": currency.display_name,
        # }
        #
        # sheet.merge_range(
        #     row_pos, 0, row_pos, 6, statement_header, FORMATS["format_right_bold"]
        # )
        # row_pos += 1

        # ---
        # sheet.merge_range(
        #     row_pos, 0, row_pos, 6, statement_header, FORMATS["format_right_bold"]
        # )
        row_pos += 1
        sheet.write(
            row_pos, 0, _("Trx. Date"), FORMATS["format_theader_yellow_center_border"]
        )
        sheet.write(
            row_pos, 1, _("Ref #"), FORMATS["format_theader_yellow_center_border"]
        )
        sheet.write(
            row_pos, 2, _("Type"), FORMATS["format_theader_yellow_center_border"]
        )
        sheet.write(
            row_pos, 3, _("Narration"), FORMATS["format_theader_yellow_center_border"]
        )
        sheet.write(
            row_pos, 4, _("Debit"), FORMATS["format_theader_yellow_center_border"]
        )
        sheet.write(
            row_pos, 5, _("Credit"), FORMATS["format_theader_yellow_center_border"]
        )

        sheet.write(
            row_pos, 6, _("Balance"), FORMATS["format_theader_yellow_center_border"]
        )
        sheet.write(
            row_pos, 7, _("Due Amount"), FORMATS["format_theader_yellow_center_border"]
        )
        sheet.write(
            row_pos, 8, _("PDC Amount"), FORMATS["format_theader_yellow_center_border"]
        )
        sheet.write(
            row_pos, 9, _("PDC Date"), FORMATS["format_theader_yellow_center_border"]
        )
        row_pos += 1
        sheet.write(
            row_pos, 0, _(""), FORMATS["format_distributed_border"]
        )
        sheet.write(
            row_pos, 1, _(""), FORMATS["format_distributed_border"]
        )
        sheet.write(
            row_pos, 2, _(""), FORMATS["format_distributed_border"]
        )
        sheet.write(
            row_pos, 3, _("Opening Balance"), FORMATS["format_distributed_border"]
        )

        sheet.write(
            row_pos, 4, _(""), FORMATS["format_distributed_border"]
        )
        sheet.write(
            row_pos, 5, _(""), FORMATS["format_distributed_border"]
        )
        sheet.write(
            row_pos, 6, partner_data.get("opening_balance", {}), FORMATS["current_money_format"]
        )
        sheet.write(
            row_pos, 7, _(""), FORMATS["format_distributed_border"]
        )
        sheet.write(
            row_pos, 8, _(""), FORMATS["format_distributed_border"]
        )
        sheet.write(
            row_pos, 9, _(""), FORMATS["format_distributed_border"]
        )

        # sheet.write(
        #     row_pos, 0, _("Reference Number"), FORMATS["format_theader_yellow_center"]
        # )
        # sheet.write(row_pos, 1, _("Date"), FORMATS["format_theader_yellow_center"])
        # sheet.write(row_pos, 2, _("Due Date"), FORMATS["format_theader_yellow_center"])
        # sheet.write(
        #     row_pos, 3, _("Description"), FORMATS["format_theader_yellow_center"]
        # )
        # sheet.write(row_pos, 4, _("Original"), FORMATS["format_theader_yellow_center"])
        # sheet.write(
        #     row_pos, 5, _("Open Amount"), FORMATS["format_theader_yellow_center"]
        # )
        # sheet.write(row_pos, 6, _("Balance"), FORMATS["format_theader_yellow_center"])
        # sheet.write(row_pos, 7, _("Due Amount"), FORMATS["format_theader_yellow_center"])
        total_due_amount = 0
        print(currency_data.get("lines"),"qqqqqqqqqsssssssssssssssssss")
        for line in currency_data.get("lines"):

            name_to_show = ""
            row_pos += 1
            if line.get('ref', '') and line.get('name', ''):
                if line.get('ref') == line.get('name', ''):
                    name_to_show = line.get("name", "")
                else:
                    name_to_show = line.get('ref', '') + ' / ' + line.get('name', '')
            elif line.get('ref', '') and not line.get('name', ''):
                name_to_show = line.get('ref', '')
            elif not line.get('ref', '') and line.get('name', ''):
                name_to_show = line.get('name', '')

            # name_to_show = (
            #                        line.get("name", "") == "/" or not line.get("name", "")
            #                ) and line.get("ref", "")
            # if line.get("name", "") != "/" or line.get("name", "") :
            #     if not line.get("ref", ""):
            #         name_to_show = line.get("name", "")
            # else:
            #     if line.get("name", "") is not None:
            #         if (line.get("ref", "") in line.get("name", "")) or (line.get("name", "") == line.get("ref", "")):
            #             name_to_show = line.get("name", "")
            #         else:
            #             name_to_show = line.get("ref", "")
            #     else:
            #         # else:
            #         name_to_show = line.get("ref", "")

            sheet.write(
                row_pos, 0, line.get("date", ""), FORMATS["format_tcell_date_left_border"]
            )
            sheet.write(
                row_pos, 1, line.get("move_id", ""), FORMATS["format_tcell_left_border"]
            )
            sheet.write(
                row_pos, 2, line.get("move_type", ""), FORMATS["format_tcell_left_border"]
            )
            sheet.write(
                row_pos, 3, name_to_show or '', FORMATS["format_distributed_border"]
            )
            sheet.write(
                row_pos, 4, line.get("debit", ""), FORMATS["format_amount_right"]
            )
            sheet.write(
                row_pos, 5, line.get("credit", ""), FORMATS["format_amount_right"]
            )
            sheet.write(
                row_pos, 6, line.get("balance", ""), FORMATS["current_money_format"]
            )
            sheet.write(
                row_pos, 7, line.get("amount_residual", ""), FORMATS["current_money_format"]
            )
            sheet.write(
                row_pos, 8, line.get("pdc_amount", "") or '', FORMATS["current_money_format"]
            )
            sheet.write(
                row_pos, 9, line.get("pdc_date", ""), FORMATS["format_tcell_date_left_border"]
            )
            #     sheet.write(
            #         row_pos, 0, line.get("move_id", ""), FORMATS["format_tcell_left"]
            #     )
            #     sheet.write(
            #         row_pos, 1, line.get("date", ""), FORMATS["format_tcell_date_left"]
            #     )
            #     sheet.write(
            #         row_pos,
            #         2,
            #         line.get("date_maturity", ""),
            #         FORMATS["format_tcell_date_left"],
            #     )
            #     sheet.write(row_pos, 3, name_to_show, FORMATS["format_distributed"])
            #     sheet.write(
            #         row_pos, 4, line.get("amount", ""), FORMATS["current_money_format"]
            #     )
            #     sheet.write(
            #         row_pos, 5, line.get("open_amount", ""), FORMATS["current_money_format"]
            #     )
            #     sheet.write(
            #         row_pos, 6, line.get("balance", ""), FORMATS["current_money_format"]
            #     )
            #     sheet.write(
            #         row_pos, 7, line.get("amount_residual", ""), FORMATS["current_money_format"]
            #     )
            total_due_amount += line.get("amount_residual", "")
        row_pos += 1
        # sheet.write(
        #     row_pos, 1, partner_data.get("end"), FORMATS["format_tcell_date_left"]
        # )
        sheet.write(
            row_pos, 0, _(""), FORMATS["format_distributed_border"]
        )
        sheet.write(
            row_pos, 1, _(""), FORMATS["format_distributed_border"]
        )
        sheet.merge_range(
            row_pos, 2, row_pos, 4, _("Closing Balance"), FORMATS["format_tcell_center_bold_border"]
        )
        sheet.write(
            row_pos, 5, _(""), FORMATS["format_distributed_border"]
        )
        # sheet.merge_range(
        #     row_pos, 2, row_pos, 3, _("Closing Balance"), FORMATS["border_format"]
        # )
        sheet.write(
            row_pos, 6, currency_data.get("amount_due"), FORMATS["current_money_format_bold_bottom"]
        )
        sheet.write(
            row_pos, 7, total_due_amount, FORMATS["current_money_format_bold_bottom"])

        sheet.write(
            row_pos, 8, _(""), FORMATS["format_distributed_border"]
        )
        sheet.write(
            row_pos, 9, _(""), FORMATS["format_distributed_border"]
        )
        row_pos += 1
        return row_pos

    def _write_currency_buckets(self, row_pos, sheet, partner, currency, data):
        report_model = self.env["report.partner_statement.outstanding_statement"]
        partner_data = data.get("data", {}).get(partner.id, {})
        currency_data = partner_data.get("currencies", {}).get(currency.id)
        if currency_data.get("buckets"):
            row_pos += 2
            # buckets_header = _("Aging Report at %(end)s in %(currency)s") % {
            #     "end": partner_data.get("end"),
            #     "currency": currency.display_name,
            # }

            # sheet.merge_range(
            #     row_pos, 0, row_pos, 6, buckets_header, FORMATS["format_right_bold"]
            # )
            buckets_data = currency_data.get("buckets")
            buckets_labels = report_model._get_bucket_labels(
                partner_data.get("end"), data.get("aging_type")
            )
            row_pos += 1
            for i in range(len(buckets_labels)):
                sheet.write(
                    row_pos,
                    i,
                    buckets_labels[i],
                    FORMATS["format_theader_yellow_center_border"],
                )
            row_pos += 1
            sheet.write(
                row_pos,
                0,
                "Amount",
                FORMATS["center_border"],
            )
            sheet.write(
                row_pos,
                1,
                buckets_data.get("b_1_30", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                2,
                buckets_data.get("b_30_60", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                3,
                buckets_data.get("b_60_90", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                4,
                buckets_data.get("b_90_120", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                5,
                buckets_data.get("b_120_180", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                6,
                buckets_data.get("b_180_365", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                7,
                buckets_data.get("b_over_365", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                8,
                buckets_data.get("balance", 0.0),
                FORMATS["current_money_format"],
            )
            row_pos += 1
            sheet.write(
                row_pos,
                0,
                "Total",
                FORMATS["center_border_bold"],
            )
            sheet.write(
                row_pos,
                1,
                buckets_data.get("b_1_30", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                2,
                buckets_data.get("b_30_60", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                3,
                buckets_data.get("b_60_90", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                4,
                buckets_data.get("b_90_120", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                5,
                buckets_data.get("b_120_180", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                6,
                buckets_data.get("b_180_365", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                7,
                buckets_data.get("b_over_365", 0.0),
                FORMATS["current_money_format"],
            )
            sheet.write(
                row_pos,
                8,
                buckets_data.get("balance", 0.0),
                FORMATS["current_money_format"],
            )
        return row_pos

    def _size_columns(self, sheet):
        for i in range(10):
            sheet.set_column(0, i, 20)

    def generate_xlsx_report(self, workbook, data, objects):
        report_model = self.env["report.partner_statement.outstanding_statement"]
        self._define_formats(workbook)
        FORMATS["format_distributed"] = workbook.add_format({"align": "vdistributed", 'border': 1})
        company_id = data.get("company_id", False)

        if company_id:
            company = self.env["res.company"].browse(company_id)
        else:
            company = self.env.user.company_id
        data.update(report_model._get_report_values(data.get("partner_ids"), data))
        partners = self.env["res.partner"].browse(data.get("partner_ids"))
        sheet = workbook.add_worksheet(_("Outstanding Statement"))
        sheet.set_landscape()
        row_pos = 0

        # row_pos += 1
        # sheet.write(row_pos, 1, _("Date:"), FORMATS["format_theader_yellow_right"])
        # sheet.write(
        #     row_pos,
        #     2,
        #     fields.Date.from_string(data.get("date_end")),
        #     FORMATS["format_date_left"],
        # )
        FORMATS["format_ws_title_center"] = workbook.add_format(
            {"align": "center", "bold": 1, "font_size": 14}
        )
        FORMATS["format_ws_sub_title_center"] = workbook.add_format(
            {"align": "center", "bold": 1, "font_size": 13}
        )
        FORMATS["format_theader_yellow_center_border"] = workbook.add_format(
            {"align": "center", "bold": 1, "font_size": 13, 'bg_color': 'ffffcc', 'border': 1}
        )
        FORMATS["format_amount_right"] = workbook.add_format(
            {"align": "right", "font_size": 11, 'border': 1}
        )
        FORMATS["format_tcell_center_bold_border"] = workbook.add_format(
            {"align": "right", "font_size": 11, 'border': 1}
        )
        FORMATS["format_tcell_left_border"] = workbook.add_format(
            {"align": "left", "font_size": 11, 'border': 1, }
        )
        FORMATS["format_distributed_border"] = workbook.add_format(
            {"align": "vdistributed", "font_size": 11, 'border': 1, }
        )
        FORMATS["center_border"] = workbook.add_format(
            {"align": "center", "font_size": 11, 'border': 1, }
        )
        FORMATS["center_border_bold"] = workbook.add_format(
            {"align": "center", "font_size": 11, 'border': 1, 'bold': 1}
        )
        FORMATS["format_tcell_date_left_border"] = workbook.add_format(
            {"align": "left", "font_size": 11, 'border': 1}
        )
        FORMATS["line_border"] = workbook.add_format(
            {"align": "left", "font_size": 11, 'border': 2, 'top': False, 'left': False, 'right': False}
        )
        sheet.merge_range(
            row_pos,
            0,
            row_pos,
            6,
            _("Hamdan Trading Group"),
            FORMATS["format_ws_title_center"],
        )
        row_pos += 1
        sheet.merge_range(
            row_pos,
            0,
            row_pos,
            6,
            _("%s") % (company.display_name),
            FORMATS["format_ws_sub_title_center"],
        )
        row_pos += 1
        company_address = ""
        if company.street:
            company_address += company.street
        if company.street2:
            if company.street:
                company_address += ", " + company.street2
            else:
                company_address += " " + company.street2
        if company.city:
            if company.street2:
                company_address += ", " + company.city
            else:
                company_address += " " + company.city
        if company.zip:
            if company.city:
                company_address += ", " + company.zip
            else:
                company_address += " " + company.zip
        if company.state_id:
            if company.zip:
                company_address += ", " + company.state_id.name
            else:
                company_address += " " + company.state_id.name
        if company.country_id:
            if company.country_id:
                company_address += ", " + company.country_id.name
            else:
                company_address += " " + company.country_id.name
        sheet.merge_range(
            row_pos,
            0,
            row_pos,
            6,
            company_address,
            FORMATS["format_center_bold"],
        )
        row_pos += 1
        phone = ""
        email = ""
        if company.phone and company.mobile:
            phone += company.phone + " / " + company.mobile
        elif company.phone and not company.mobile:
            phone += company.phone
        elif not company.phone and company.mobile:
            phone += company.mobile
        if company.email:
            email += company.email
        if phone and email:
            sheet.merge_range(
                row_pos,
                0,
                row_pos,
                6,
                _("Phone:%s , Email: %s") % (phone, email),
                FORMATS["format_center_bold"],
            )
        elif phone and not email:
            sheet.merge_range(
                row_pos,
                0,
                row_pos,
                6,
                _("Phone:%s ") % phone,
                FORMATS["format_center_bold"],
            )
        elif not phone and email:
            sheet.merge_range(
                row_pos,
                0,
                row_pos,
                6,
                _("Email: %s") % email,
                FORMATS["format_center_bold"],
            )

        row_pos += 2
        date_end = data.get('date_end')
        date_end_obj = datetime.strptime(date_end, '%Y-%m-%d').date()
        formatted_end_date = date_end_obj.strftime('%d-%b-%Y')
        if data.get('date_start'):
            date_start = data.get('date_start')
            date_start_obj = datetime.strptime(date_start, '%Y-%m-%d').date()
            formatted_start_date = date_start_obj.strftime('%d-%b-%Y')
        if data.get('reporting_as_on_date'):
            sheet.merge_range(
                row_pos,
                0,
                row_pos,
                6,
                _("Statement of Accounts as on Date %s") % formatted_end_date,
                FORMATS["format_center_bold"],
            )
        else:
            sheet.merge_range(
                row_pos,
                0,
                row_pos,
                6,
                _("Statement of Accounts for Period %s to %s") % (
                    formatted_start_date, formatted_end_date),
                FORMATS["format_center_bold"],
            )

        row_pos += 3
        self._size_columns(sheet)
        for partner in partners:

            invoice_address = data.get(
                "get_inv_addr", lambda x: self.env["res.partner"]
            )(partner)
            sheet.write(
                row_pos, 0, _("Business Partner :"), FORMATS["format_theader_yellow_left"]
            )
            sheet.merge_range(
                row_pos,
                1,
                row_pos,
                2,
                invoice_address.display_name,
                FORMATS["format_left"],
            )
            # if invoice_address.vat:
            sheet.write(
                row_pos,
                5,
                _("Credit Limit:"),
                FORMATS["format_theader_yellow_left"],
            )
            sheet.write(
                row_pos,
                6,
                invoice_address.credit_limit,
                FORMATS["format_left"],
            )
            row_pos += 1
            sheet.write(
                row_pos, 0, _("Business Group :"), FORMATS["format_theader_yellow_left"]
            )
            sheet.merge_range(
                row_pos,
                1,
                row_pos,
                2,
                invoice_address.business_group_id.name or '',
                FORMATS["format_left"],
            )
            # if company.vat:
            sheet.write(
                row_pos,
                5,
                _("Credit Days :"),
                FORMATS["format_theader_yellow_left"],
            )
            partner_data = data.get("data", {}).get(partner.id)

            if partner_data.get("account_type", {}) == 'asset_receivable':
                sheet.write(
                    row_pos,
                    6,
                    invoice_address.property_supplier_payment_term_id.name,
                    FORMATS["format_left"],
                )
            elif partner_data.get("account_type", {}) == 'liability_payable':
                sheet.write(
                    row_pos,
                    6,
                    invoice_address.property_payment_term_id.name,
                    FORMATS["format_left"],
                )
            row_pos += 1
            address = ''
            if invoice_address.street:
                address += invoice_address.street
            if invoice_address.street2:
                address += " " + invoice_address.street2
            if invoice_address.city:
                address += " " + invoice_address.city
            if invoice_address.zip:
                address += " " + invoice_address.zip
            if invoice_address.state_id:
                address += " " + invoice_address.state_id.name
            if invoice_address.country_id:
                address += " " + invoice_address.country_id.name

            sheet.write(
                row_pos, 0, _("Bp Address :"), FORMATS["format_theader_yellow_left"]
            )
            sheet.write(
                row_pos,
                1,
                address,
                FORMATS["format_left"],
            )
            sheet.write(
                row_pos, 5, _("Currency:"), FORMATS["format_theader_yellow_left"]
            )
            currencies = partner_data.get("currencies", {}).keys()

            if currencies:
                row_pos += 1
                for currency_id in currencies:
                    currency = self.env["res.currency"].browse(currency_id)

                    sheet.write(
                        row_pos - 1,
                        6,
                        currency.name,
                        FORMATS["format_left"],
                    )
                    if currency.position == "after":
                        money_string = "#,##0.%s " % (
                                "0" * currency.decimal_places
                        ) + "[${}]".format(currency.symbol)
                    elif currency.position == "before":
                        money_string = "[${}]".format(currency.symbol) + " #,##0.%s" % (
                                "0" * currency.decimal_places
                        )
                    FORMATS["current_money_format"] = workbook.add_format(
                        {"align": "right", "num_format": money_string, "border": 1, }
                    )
                    FORMATS["current_money_format_bold_bottom"] = workbook.add_format(
                        {"align": "right", "border": 1,
                         "num_format": money_string, "bold": 1}
                    )
                    FORMATS["border_format"] = workbook.add_format(
                        {"align": "right", "border": 1,
                         "bold": 1}
                    )

                    row_pos = self._write_currency_lines(
                        row_pos, sheet, partner, currency, data
                    )
                    row_pos = self._write_currency_buckets(
                        row_pos, sheet, partner, currency, data
                    )
            else:
                sheet.merge_range(
                    row_pos + 2, 0,
                    row_pos + 2, 6, _("No Entries for this partner:"), FORMATS["format_left"]
                )
            sheet.merge_range(
                row_pos + 4, 0,
                row_pos + 4, 9, _(""), FORMATS["line_border"]
            )

            row_pos += 7
