from odoo import http
from odoo.http import request
from collections import defaultdict


class FuwaSalesController(http.Controller):

    @http.route('/fuwa/api/ping', type='json', auth='user')
    def ping(self):
        return {'status': 'ok', 'owner': 'Bao Long'}

    @http.route('/fuwa/api/sales', type='json', auth='user')
    def get_sales_data(self):
        # Lấy tất cả dòng đơn hàng thuộc các đơn đã xác nhận (không lọc theo tháng)
        lines = request.env['sale.order.line'].sudo().search([
            ('order_id.state', 'in', ['sale', 'done']),
        ])

        by_channel = defaultdict(float)
        by_sku = defaultdict(float)
        matrix = defaultdict(lambda: defaultdict(float))
        total = 0.0

        for line in lines:
            # Quy đổi sang đơn vị triệu đồng
            amount_m = line.price_subtotal / 1_000_000.0
            channel = line.order_id.team_id.name or 'Khác'
            sku = line.product_id.name or 'Khác'

            by_channel[channel] += amount_m
            by_sku[sku] += amount_m
            matrix[channel][sku] += amount_m
            total += amount_m

        # Sắp xếp kênh và SKU giảm dần theo doanh thu
        sorted_channels = dict(sorted(by_channel.items(), key=lambda x: x[1], reverse=True))
        sorted_skus = dict(sorted(by_sku.items(), key=lambda x: x[1], reverse=True))

        # Tính % đóng góp của 4 SKU đầu tiên
        top4_sum = sum(v for _, v in list(sorted_skus.items())[:4])
        top4_pct = round((top4_sum / total) * 100) if total else 0

        return {
            'total_million': round(total, 2),
            'by_channel': {k: round(v, 2) for k, v in sorted_channels.items()},
            'by_sku': {k: round(v, 2) for k, v in sorted_skus.items()},
            'matrix': {
                ch: {sku: round(val, 2) for sku, val in skus.items()}
                for ch, skus in matrix.items()
            },
            'top4_sku_pct': top4_pct,
        }
