from odoo import http
from odoo.http import request
from collections import defaultdict

PREV_MONTH_MILLION = {
    'B2B và siêu thị': {
        'FUWA3E nước rửa chén 500ml': 537.04,
        'FUWA3E nước lau sàn 1L': 352.38,
        'CarFresh xịt khử mùi': 294.64,
        'PineBOO enzyme 1L': 273.58,
        'Refill can 5L': 173.08,
        'Body wash FUSE (thử nghiệm)': 130.43,
    },
    'eCom (sàn)': {
        'FUWA3E nước rửa chén 500ml': 359.65,
        'FUWA3E nước lau sàn 1L': 225.23,
        'CarFresh xịt khử mùi': 180.33,
        'PineBOO enzyme 1L': 183.49,
        'Refill can 5L': 112.15,
        'Body wash FUSE (thử nghiệm)': 84.75,
    },
    'Horeca': {
        'FUWA3E nước rửa chén 500ml': 213.59,
        'FUWA3E nước lau sàn 1L': 132.65,
        'CarFresh xịt khử mùi': 113.21,
        'PineBOO enzyme 1L': 105.77,
        'Refill can 5L': 66.67,
        'Body wash FUSE (thử nghiệm)': 52.63,
    },
    'CTV': {
        'FUWA3E nước rửa chén 500ml': 163.64,
        'FUWA3E nước lau sàn 1L': 111.11,
        'CarFresh xịt khử mùi': 87.72,
        'PineBOO enzyme 1L': 81.08,
        'Refill can 5L': 58.25,
        'Body wash FUSE (thử nghiệm)': 45.87,
    },
    'Digital · website': {
        'FUWA3E nước rửa chén 500ml': 103.45,
        'FUWA3E nước lau sàn 1L': 71.43,
        'CarFresh xịt khử mùi': 58.82,
        'PineBOO enzyme 1L': 55.56,
        'Refill can 5L': 37.74,
        'Body wash FUSE (thử nghiệm)': 26.55,
    },
    'Cửa hàng · Refill': {
        'FUWA3E nước rửa chén 500ml': 88.24,
        'FUWA3E nước lau sàn 1L': 51.55,
        'CarFresh xịt khử mùi': 57.14,
        'PineBOO enzyme 1L': 48.08,
        'Refill can 5L': 27.52,
        'Body wash FUSE (thử nghiệm)': 20.83,
    },
}

class FuwaSalesController(http.Controller):

    def _collect_sales(self):
        # Lấy tất cả dòng đơn hàng thuộc đơn đã xác nhận (không lọc theo tháng)
        lines = request.env['sale.order.line'].sudo().search([
            ('order_id.state', 'in', ['sale', 'done']),
        ])

        by_channel = defaultdict(float)
        by_sku = defaultdict(float)
        matrix = defaultdict(lambda: defaultdict(float))
        total = 0.0

        for line in lines:
            amount_m = line.price_subtotal / 1_000_000.0
            channel = (line.order_id.team_id.name or 'Khác').strip()
            sku = (line.product_id.name or 'Khác').strip()

            by_channel[channel] += amount_m
            by_sku[sku] += amount_m
            matrix[channel][sku] += amount_m
            total += amount_m

        sorted_channels = dict(sorted(by_channel.items(), key=lambda x: x[1], reverse=True))
        sorted_skus = dict(sorted(by_sku.items(), key=lambda x: x[1], reverse=True))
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

    @http.route('/fuwa/api/ping', type='json', auth='user')
    def ping(self):
        return {'status': 'ok', 'owner': 'Bao Long'}

    @http.route('/fuwa/api/sales', type='json', auth='user')
    def get_sales_data(self):
        return self._collect_sales()

    @http.route('/fuwa/api/heatmap', type='json', auth='user')
    def get_heatmap_data(self):
        sales = self._collect_sales()
        matrix = sales['matrix']
        heatmap = {}

        for ch, prev_skus in PREV_MONTH_MILLION.items():
            heatmap[ch] = {}
            for sku, prev_val in prev_skus.items():
                cur_val = matrix.get(ch, {}).get(sku, 0.0)
                growth_pct = round(((cur_val - prev_val) / prev_val) * 100) if prev_val else 0
                heatmap[ch][sku] = {
                    'current_million': round(cur_val, 2),
                    'prev_million': prev_val,
                    'growth_pct': growth_pct,
                }

        return {
            'channels': list(PREV_MONTH_MILLION.keys()),
            'skus': list(next(iter(PREV_MONTH_MILLION.values())).keys()),
            'heatmap': heatmap,
        }
