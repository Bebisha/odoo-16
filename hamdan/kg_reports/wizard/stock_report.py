from base64 import encodebytes
from datetime import datetime
from io import BytesIO
from pytz import timezone
import pytz
from odoo import models, fields, api
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter



class StockReport(models.TransientModel):
    _name = "kg.stock.report"
    _description = "Kg Stock Report"

    date_from = fields.Date("Start Date")
    date_to = fields.Date("End Date")
    product_ids = fields.Many2many('product.product', string="Product")
    location_id = fields.Many2one('stock.location', string="Location", domain="[('usage', '=', 'internal')]")
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
        string="Company",
        required=True,
    )
    # branch_ids = fields.Many2many('res.branch', string='Branch')
    kg_branch_ids = fields.Many2many('res.branch', 'kg_branch_ids_rel', 'stock_id', 'branch_id', string="Branch")
    # branch_id = fields.Many2one('res.branch')
    is_as_on_date = fields.Boolean('As on Date', default=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.onchange('kg_branch_ids')
    def onchange_location(self):
        branch_ids = self.kg_branch_ids
        domain = []
        if branch_ids:
            for branch in branch_ids:
                if branch.location_id:
                    domain.append(branch.location_id.id)
            return {
                'domain': {
                    'location_id': [('id', 'in', domain)]
                }
            }

    @api.onchange('date_from', 'date_to', 'is_as_on_date')
    def onchange_date(self):
        self.date_to = datetime.today()
        if self.is_as_on_date:
            self.date_from = False
        else:
            # self.date_from = datetime.today()
            if (self.date_from and self.date_to) and (self.date_from > self.date_to):
                raise ValidationError("Choose a valid period")

    @api.model
    def get_default_date_model(self):
        return pytz.UTC.localize(datetime.now()).astimezone(timezone(self.env.user.tz or 'UTC'))

    def get_report_lines(self):

        datetime_format = '%Y-%m-%d %H:%M:%S'
        utc = datetime.now().strftime(datetime_format)
        utc = datetime.strptime(utc, datetime_format)
        tz = self.get_default_date_model().strftime(datetime_format)
        tz = datetime.strptime(tz, datetime_format)
        duration = tz - utc
        hours = duration.seconds / 60 / 60
        if hours > 1 or hours < 1:
            hours = str(hours) + ' hours'
        else:
            hours = str(hours) + ' hour'

        where_product_ids = " 1=1 "
        where_product_ids2 = " 1=1 "
        product_ids = self.product_ids
        if product_ids:
            product_ids_tuple = tuple(product_ids.ids)
            if len(product_ids_tuple) == 1:
                product_ids_tuple = f"({product_ids_tuple[0]})"
            where_product_ids = f"quant.product_id in {product_ids_tuple}"
        if self.location_id:
            location_ids2 = self.env['stock.location'].browse(self.location_id.id)
        elif self.kg_branch_ids:
            location_ids2 = self.kg_branch_ids.mapped('location_id').filtered(lambda l: l.usage == 'internal')
        else:
            location_ids2 = self.env['stock.location'].search([('usage', '=', 'internal')])
        ids_location = [loc.id for loc in location_ids2]
        where_location_ids = " quant.location_id in %s" % str(tuple(ids_location)).replace(',)', ')')

        query = """
                SELECT 
                prod_tmpl.id as product, 
                categ.name as prod_categ, 
                loc.complete_name as location,
                quant.in_date + interval '%s' as date_in, 
                date_part('days', now() - (quant.in_date + interval '%s')) as aging,
                sum(quant.quantity) as total_product, 
                sum(quant.quantity - quant.reserved_quantity) as stock, 
                sum(quant.reserved_quantity) as reserved,
                prod.default_code as product_code
            FROM 
                stock_quant quant
            LEFT JOIN 
                stock_location loc on loc.id = quant.location_id
            LEFT JOIN 
                product_product prod on prod.id = quant.product_id
            LEFT JOIN 
                product_template prod_tmpl on prod_tmpl.id = prod.product_tmpl_id
            LEFT JOIN 
                product_category categ on categ.id = prod_tmpl.categ_id
           
            WHERE 
                %s and %s
            GROUP BY 
                product, prod_categ, location, date_in, product_code, origin_id
            ORDER BY 
                date_in ASC

               """

        self._cr.execute(query % (hours, hours, where_product_ids, where_location_ids))
        results = self._cr.fetchall()
        stock_list = []
        for row in results:
            product_obj = self.env['product.template'].browse(row[0])
            # product_name = row[0]['en_US'] if row[0] else ''
            # country = row[9]['en_US'] if row[9] else ''
            qty_onhand = row[5] if row[5] else 0
            product_dict = {
                'name': product_obj.name,
                'product_cat': row[1],
                'location': row[2],
                # 'date_in': row[3],
                # 'aging': row[4],
                'sum_qty_onhand': qty_onhand,
                # 'stock': row[6],
                # 'reserved': row[7],
                'search_key': row[8],
                'classification': product_obj.origin_id.name
            }
            stock_list.append(product_dict)

        return stock_list


        # fp = BytesIO()
        # workbook = xlsxwriter.Workbook(fp)
        # wbf, workbook = self.add_workbook_format(workbook)
        # worksheet = workbook.add_worksheet("Stock report")
        # worksheet.merge_range('A2:I3', " Stock report", wbf['title_doc'])

        # stock_list = []
        # stock_quant = self.env['stock.quant'].sudo().search(
        #     [('company_id', '=', self.company_id.id), ('location_id.usage', '=', 'internal')])
        # if self.location_id:
        #     stock_quant = stock_quant.filtered(lambda l: l.location_id == self.location_id)
        # elif self.kg_branch_ids:
        #     location = self.kg_branch_ids.mapped('location_id')
        #     stock_quant = stock_quant.filtered(lambda l: l.location_id in location)
        # if self.product_ids:
        #     stock_quant = stock_quant.filtered(lambda l: l.product_id in self.product_ids)
        #
        # for stock in stock_quant:
        #     product_dict = {
        #         'search_key': stock.product_id.default_code,
        #         'name': stock.product_id.name,
        #         'product_cat': stock.product_id.categ_id.name,
        #         'classification': stock.product_id.origin_id.name,
        #         'sum_qty_onhand': stock.inventory_quantity_auto_apply,
        #         'location': stock.location_id.display_name
        #     }
        #     stock_list.append(product_dict)
        # return stock_list

    # def add_workbook_format(self, workbook):
    #     colors = {
    #         'white_orange': '#FFFFDB',
    #         'orange': '#FFC300',
    #         'red': '#FF0000',
    #         'yellow': '#F6FA03',
    #     }
    #
    #     wbf = {}
    #     wbf['header'] = workbook.add_format(
    #         {'bold': 1, 'align': 'center', 'bg_color': '#FFFFDB', 'font_color': '#000000', 'font_name': 'Georgia'})
    #     wbf['header'].set_border()
    #
    #     wbf['header_orange'] = workbook.add_format(
    #         {'bold': 1, 'align': 'center', 'bg_color': colors['orange'], 'font_color': '#000000',
    #          'font_name': 'Georgia'})
    #     wbf['header_orange'].set_border()
    #
    #     wbf['header_yellow'] = workbook.add_format(
    #         {'bold': 1, 'align': 'center', 'bg_color': colors['yellow'], 'font_color': '#000000',
    #          'font_name': 'Georgia'})
    #     wbf['header_yellow'].set_border()
    #
    #     wbf['header_no'] = workbook.add_format(
    #         {'bold': 1, 'align': 'center', 'bg_color': '#FFFFDB', 'font_color': '#000000', 'font_name': 'Georgia'})
    #     wbf['header_no'].set_border()
    #     wbf['header_no'].set_align('vcenter')
    #
    #     wbf['footer'] = workbook.add_format({'align': 'left', 'font_name': 'Georgia'})
    #
    #     wbf['content_datetime'] = workbook.add_format({'num_format': 'yyyy-mm-dd hh:mm:ss', 'font_name': 'Georgia'})
    #     wbf['content_datetime'].set_left()
    #     wbf['content_datetime'].set_right()
    #
    #     wbf['content_date'] = workbook.add_format({'num_format': 'yyyy-mm-dd', 'font_name': 'Georgia'})
    #     wbf['content_date'].set_left()
    #     wbf['content_date'].set_right()
    #
    #     wbf['title_doc'] = workbook.add_format({
    #         'bold': True,
    #         'align': 'center',
    #         'valign': 'vcenter',
    #         'font_size': 20,
    #         'font_name': 'Georgia',
    #     })
    #
    #     wbf['company'] = workbook.add_format({'align': 'left', 'font_name': 'Georgia'})
    #     wbf['company'].set_font_size(11)
    #
    #     wbf['content'] = workbook.add_format()
    #     wbf['content'].set_left()
    #     wbf['content'].set_right()
    #
    #     wbf['content_float'] = workbook.add_format(
    #         {'align': 'right', 'num_format': '#,##0.00', 'font_name': 'Georgia'})
    #     wbf['content_float'].set_right()
    #     wbf['content_float'].set_left()
    #
    #     wbf['content_number'] = workbook.add_format(
    #         {'align': 'right', 'num_format': '#,##0', 'font_name': 'Georgia'})
    #     wbf['content_number'].set_right()
    #     wbf['content_number'].set_left()
    #
    #     wbf['content_percent'] = workbook.add_format(
    #         {'align': 'right', 'num_format': '0.00%', 'font_name': 'Georgia'})
    #     wbf['content_percent'].set_right()
    #     wbf['content_percent'].set_left()
    #
    #     wbf['total_float'] = workbook.add_format(
    #         {'bold': 1, 'bg_color': colors['white_orange'], 'align': 'right', 'num_format': '#,##0.00',
    #          'font_name': 'Georgia'})
    #     wbf['total_float'].set_top()
    #     wbf['total_float'].set_bottom()
    #     wbf['total_float'].set_left()
    #     wbf['total_float'].set_right()
    #
    #     wbf['total_number'] = workbook.add_format(
    #         {'align': 'right', 'bg_color': colors['white_orange'], 'bold': 1, 'num_format': '#,##0',
    #          'font_name': 'Georgia'})
    #     wbf['total_number'].set_top()
    #     wbf['total_number'].set_bottom()
    #     wbf['total_number'].set_left()
    #     wbf['total_number'].set_right()
    #
    #     wbf['total'] = workbook.add_format(
    #         {'bold': 1, 'bg_color': colors['white_orange'], 'align': 'center', 'font_name': 'Georgia'})
    #     wbf['total'].set_left()
    #     wbf['total'].set_right()
    #     wbf['total'].set_top()
    #     wbf['total'].set_bottom()
    #
    #     wbf['total_float_yellow'] = workbook.add_format(
    #         {'bold': 1, 'bg_color': colors['yellow'], 'align': 'right', 'num_format': '#,##0.00',
    #          'font_name': 'Georgia'})
    #     wbf['total_float_yellow'].set_top()
    #     wbf['total_float_yellow'].set_bottom()
    #     wbf['total_float_yellow'].set_left()
    #     wbf['total_float_yellow'].set_right()
    #
    #     wbf['total_number_yellow'] = workbook.add_format(
    #         {'align': 'right', 'bg_color': colors['yellow'], 'bold': 1, 'num_format': '#,##0',
    #          'font_name': 'Georgia'})
    #     wbf['total_number_yellow'].set_top()
    #     wbf['total_number_yellow'].set_bottom()
    #     wbf['total_number_yellow'].set_left()
    #     wbf['total_number_yellow'].set_right()
    #
    #     wbf['total_yellow'] = workbook.add_format(
    #         {'bold': 1, 'bg_color': colors['yellow'], 'align': 'center', 'font_name': 'Georgia'})
    #     wbf['total_yellow'].set_left()
    #     wbf['total_yellow'].set_right()
    #     wbf['total_yellow'].set_top()
    #     wbf['total_yellow'].set_bottom()
    #
    #     wbf['total_float_orange'] = workbook.add_format(
    #         {'bold': 1, 'bg_color': colors['orange'], 'align': 'right', 'num_format': '#,##0.00',
    #          'font_name': 'Georgia'})
    #     wbf['total_float_orange'].set_top()
    #     wbf['total_float_orange'].set_bottom()
    #     wbf['total_float_orange'].set_left()
    #     wbf['total_float_orange'].set_right()
    #
    #     wbf['total_number_orange'] = workbook.add_format(
    #         {'align': 'right', 'bg_color': colors['orange'], 'bold': 1, 'num_format': '#,##0',
    #          'font_name': 'Georgia'})
    #     wbf['total_number_orange'].set_top()
    #     wbf['total_number_orange'].set_bottom()
    #     wbf['total_number_orange'].set_left()
    #     wbf['total_number_orange'].set_right()
    #
    #     wbf['total_orange'] = workbook.add_format(
    #         {'bold': 1, 'bg_color': colors['orange'], 'align': 'center', 'font_name': 'Georgia'})
    #     wbf['total_orange'].set_left()
    #     wbf['total_orange'].set_right()
    #     wbf['total_orange'].set_top()
    #     wbf['total_orange'].set_bottom()
    #
    #     wbf['header_detail_space'] = workbook.add_format({'font_name': 'Georgia'})
    #     wbf['header_detail_space'].set_left()
    #     wbf['header_detail_space'].set_right()
    #     wbf['header_detail_space'].set_top()
    #     wbf['header_detail_space'].set_bottom()
    #
    #     wbf['header_detail'] = workbook.add_format({'bg_color': '#E0FFC2', 'font_name': 'Georgia'})
    #     wbf['header_detail'].set_left()
    #     wbf['header_detail'].set_right()
    #     wbf['header_detail'].set_top()
    #     wbf['header_detail'].set_bottom()
    #
    #     return wbf, workbook

    # # domain = [('picking_id.state', '=', 'done'), ('company_id', '=', self.company_id.id)]
    # product_domain = [('company_id', 'in', [False, self.company_id.id])]
    # branch_ids = self.kg_branch_ids
    # if branch_ids:
    #     loc_domain = []
    #     for branch in branch_ids:
    #         if branch.location_id:
    #             loc_domain.append(branch.location_id.id)
    #     location_domain = [('id', 'in', loc_domain)]
    # else:
    #     location_domain = [('usage', '=', 'internal'), ('company_id', 'in', [False, self.company_id.id])]
    #
    # if self.product_ids:
    #     product_domain.append(('id', 'in', self.product_ids.ids))
    # if self.location_id:
    #     location_domain.append(('id', '=', self.location_id.id))
    # products = self.env['product.product'].search(product_domain)
    # locations = self.env['stock.location'].search(location_domain)
    # product_dict = {}
    # attribute_id = self.env['product.attribute'].search([('is_year', '=', True)])
    # variant_dict = {}
    # product_template = products.read_group([], fields=['product_tmpl_id'], groupby=['product_tmpl_id'])
    # attribute_dict = {}
    #
    # for product in products:
    #     for location in locations:
    #         avail_qty = 0
    #         total_qty = 0
    #
    #         stock_id = self.env['stock.valuation.layer'].sudo().search([('product_id', '=', product.id), '|',
    #                                                              ('stock_move_id.location_id', '=', location.id),
    #                                                              ('stock_move_id.location_dest_id', '=',
    #                                                               location.id)])
    #
    #         for stock in stock_id:
    #             product_tmpl_id = product.product_tmpl_id.id
    #
    #             if stock.create_date.date() <= self.date_to:
    #                 if (
    #                         stock.stock_move_id.location_dest_id.id == location.id or
    #                         stock.stock_move_id.location_id.id == location.id
    #                 ):
    #                     avail_qty += stock.quantity
    #                     total_qty = stock.quantity
    #                     variant_dict = {
    #                         product.id: {
    #                             'qty': avail_qty
    #
    #                         }
    #                     }
    #
    #             elif self.date_from and ((stock.create_date.date() >= self.date_from) and (
    #                     stock.create_date.date() <= self.date_to)):
    #                 if (
    #                         stock.stock_move_id.location_dest_id.id == location.id or
    #                         stock.stock_move_id.location_id.id == location.id
    #                 ):
    #                     avail_qty += stock.quantity
    #                     total_qty = stock.quantity
    #                     variant_dict = {
    #                         product.id: {
    #                             'qty': avail_qty
    #
    #                         }
    #                     }
    #             key = (product_tmpl_id, location.id)
    #             if key in product_dict:
    #                 product_dict[key]['product_variant'].update(variant_dict)
    #                 product_dict[key]['onhand_qty'] += total_qty
    #
    #             else:
    #                 product_dict[key] = {
    #                     'default_code': product.default_code,
    #                     'product': product.name,
    #                     'category': product.categ_id.name,
    #                     'classification': product.origin_id.name,
    #                     'onhand_qty': total_qty,
    #                     'product_variant': variant_dict,
    #                     'location_id': location.display_name,
    #                     'attribute_id': {}
    #                 }
    # # attribute_dict = {}
    # for loc in locations:
    #     for value in attribute_id.value_ids:
    #         for pro_tmp in product_template:
    #             if pro_tmp.get('product_tmpl_id'):
    #                 product_templ = pro_tmp.get('product_tmpl_id')[0]
    #                 pro_varient = products.filtered(
    #                     lambda x: (any(value_id.product_attribute_value_id.id == value.id and
    #                                    value_id.attribute_id.id == attribute_id.id
    #                                    for value_id in
    #                                    x.product_template_attribute_value_ids)) and x.product_tmpl_id.id == product_templ
    #                 )
    #                 stock_id = self.env['stock.valuation.layer'].sudo().search([('product_id', 'in', pro_varient.ids), '|',
    #                                                                      ('stock_move_id.location_id', '=', loc.id),
    #                                                                      ('stock_move_id.location_dest_id', '=',
    #                                                                       loc.id)])
    #                 if self.date_from:
    #                     varient = sum(
    #                         stock_id.filtered(lambda
    #                                               x: x.create_date.date() >= self.date_from and x.create_date.date() <= self.date_to).mapped(
    #                             'quantity'))
    #                 else:
    #                     varient = sum(
    #                         stock_id.filtered(lambda
    #                                               x: x.create_date.date() <= self.date_to).mapped(
    #                             'quantity'))
    #
    #                 attribute_dict = {
    #                     value.id: {
    #                         'qty': varient
    #                     }
    #                 }
    #                 k = (product_templ, loc.id)
    #                 if k in product_dict:
    #                     product_dict[k]['attribute_id'].update(attribute_dict)
    # for pro_dt in product_dict:
    #     if product_dict[pro_dt]['onhand_qty']:
    #         stock_list.append(product_dict[pro_dt])
    # return stock_list

    def is_all_attributes_empty(self, lines):
        for item in lines:
            if not isinstance(item, tuple):
                attribute_id = item.get('attribute_id', {})
                if attribute_id:
                    return False
            else:
                attribute_id = item[1].get('attribute_id', {})
                if attribute_id:
                    return False
        return True

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Stock Report')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10})
        align = workbook.add_format({'border': 1, 'font_size': 10})
        qty_align = workbook.add_format({'align': 'center', 'border': 1, 'font_size': 10})
        sum_format = workbook.add_format({'align': 'left', 'bold': 1, 'italic': 1, 'border': 1, 'font_size': 10})
        sum_qty_format = workbook.add_format({'align': 'center', 'bold': 1, 'italic': 1, 'border': 1, 'font_size': 10})

        sheet.set_column(0, 0, 15)
        sheet.set_column(1, 1, 50)
        sheet.set_column(2, 2, 20)
        sheet.set_column(3, 3, 20)
        sheet.set_column(4, 4, 15)
        sheet.set_column(5, 5, 25)
        sheet.write('A1', 'Search Key', heading)
        sheet.write('B1', 'Name', heading)
        sheet.write('C1', 'Product Category', heading)
        sheet.write('D1', 'Classification', heading)
        sheet.write('E1', 'Sum Qty on Hand', heading)
        col = 5
        lines = self.get_report_lines()
        if lines:
            # attributes = self.is_all_attributes_empty(lines)
            # attribute_id = self.env['product.attribute'].search([('is_year', '=', True)])
            # if not attributes:
            #     for attribute in attribute_id.value_ids:
            #         sheet.write(0, col, attribute.name, heading)
            #         sheet.set_column(col, col, 18)
            #         col += 1

            sheet.write(0, col, 'Location', heading)
            sheet.set_column(col, col, 25)

            row = 0
            col = 0
            qty_sum = 0
            for line in lines:
                # sheet.write(row + 1, col, line['default_code'] or '', align)
                # sheet.write(row + 1, col + 1, line['product'], align)
                # sheet.write(row + 1, col + 2, line['category'] or '', align)
                # sheet.write(row + 1, col + 3, line['classification'] or '', align)
                # sheet.write(row + 1, col + 4, line['onhand_qty'], qty_align)
                sheet.write(row + 1, col, line['search_key'] or '', align)
                sheet.write(row + 1, col + 1, line['name'], align)
                sheet.write(row + 1, col + 2, line['product_cat'] or '', align)
                sheet.write(row + 1, col + 3, line['classification'] or '', align)
                sheet.write(row + 1, col + 4, line['sum_qty_onhand'], qty_align)
                sheet.write(row + 1, col + 5, line['location'], align)
                new_col = col + 5
                #
                # for values in line['attribute_id']:
                #     for attribute in attribute_id.value_ids:
                #         if attribute.id == values:
                #             sheet.write(row + 1, new_col, line['attribute_id'][values]['qty'] or '', align)
                #     new_col += 1

                sheet.write(row + 1, new_col, line['location'], align)

                qty_sum += line['sum_qty_onhand']
                row += 1

            sheet.write(row + 1, col, 'Sum', sum_format)
            sheet.write(row + 1, col + 1, '', align)
            sheet.write(row + 1, col + 2, '', align)
            sheet.write(row + 1, col + 3, '', align)
            sheet.write(row + 1, col + 4, qty_sum, sum_qty_format)
            sheet.write(row + 1, col + 5, '', align)

    def xlsx_print(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Stock Report'
        filename = '%s_%s' % (report_name, datetime_string)
        self.write({'fileout': fout, 'fileout_filename': filename})
        file_io.close()
        filename += '%2Exlsx'

        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=fileout&download=true&filename=' + filename,
        }
