# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, AccessError
from odoo.tools.safe_eval import safe_eval
import json
import logging
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

_logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
WIDGET_TYPES = [
    ('counter', 'Counter'),
    ('kpi_card', 'KPI Card'),
    ('bar_chart', 'Bar Chart'),
    ('line_chart', 'Line Chart'),
    ('pie_chart', 'Pie Chart'),
    ('doughnut_chart', 'Doughnut Chart'),
    ('area_chart', 'Area Chart'),
    ('data_table', 'Data Table'),
]

MEASURE_OPERATIONS = [
    ('count', 'Count'),
    ('sum', 'Sum'),
    ('avg', 'Average'),
    ('min', 'Minimum'),
    ('max', 'Maximum'),
]

COLOR_SCHEMES = [
    ('indigo', 'Indigo'),
    ('cyan', 'Cyan'),
    ('green', 'Green'),
    ('orange', 'Orange'),
    ('red', 'Red'),
    ('purple', 'Purple'),
    ('pink', 'Pink'),
    ('amber', 'Amber'),
]

SORT_ORDERS = [
    ('desc', 'Descending'),
    ('asc', 'Ascending'),
]

TREND_PERIODS = [
    ('day', 'vs Yesterday'),
    ('week', 'vs Last Week'),
    ('month', 'vs Last Month'),
    ('year', 'vs Last Year'),
]

# Chart.js type mapping
CHARTJS_TYPE_MAP = {
    'bar_chart': 'bar',
    'line_chart': 'line',
    'pie_chart': 'pie',
    'doughnut_chart': 'doughnut',
    'area_chart': 'line',  # area = line with fill
}

# Color palette per scheme
COLOR_PALETTE = {
    'indigo':  ['#4F46E5', '#818CF8', '#A5B4FC', '#C7D2FE', '#E0E7FF'],
    'cyan':    ['#06B6D4', '#22D3EE', '#67E8F9', '#A5F3FC', '#CFFAFE'],
    'green':   ['#10B981', '#34D399', '#6EE7B7', '#A7F3D0', '#D1FAE5'],
    'orange':  ['#F97316', '#FB923C', '#FDBA74', '#FED7AA', '#FFEDD5'],
    'red':     ['#EF4444', '#F87171', '#FCA5A5', '#FECACA', '#FEE2E2'],
    'purple':  ['#8B5CF6', '#A78BFA', '#C4B5FD', '#DDD6FE', '#EDE9FE'],
    'pink':    ['#EC4899', '#F472B6', '#F9A8D4', '#FBCFE8', '#FCE7F3'],
    'amber':   ['#F59E0B', '#FBBF24', '#FCD34D', '#FDE68A', '#FEF3C7'],
}


class GigaDashboardWidget(models.Model):
    _name = 'giga.dashboard.widget'
    _description = 'Dashboard Widget'
    _order = 'sequence, id'

    # -------------------------------------------------------------------------
    # Identity
    # -------------------------------------------------------------------------
    name = fields.Char(string='Widget Title', required=True, translate=True)
    dashboard_id = fields.Many2one(
        'giga.dashboard',
        string='Dashboard',
        ondelete='cascade',
        required=True,
        index=True,
    )
    sequence = fields.Integer(string='Sequence', default=10)
    active = fields.Boolean(default=True)

    # -------------------------------------------------------------------------
    # Widget Type
    # -------------------------------------------------------------------------
    widget_type = fields.Selection(
        selection=WIDGET_TYPES,
        string='Widget Type',
        required=True,
        default='counter',
    )

    # -------------------------------------------------------------------------
    # Data Source
    # -------------------------------------------------------------------------
    model_id = fields.Many2one(
        'ir.model',
        string='Data Model',
        required=True,
        ondelete='cascade',
        domain=[('transient', '=', False)],
    )
    model_name = fields.Char(
        string='Model Technical Name',
        related='model_id.model',
        store=True,
        readonly=True,
    )
    measure_field_id = fields.Many2one(
        'ir.model.fields',
        string='Measure Field',
        domain="[('model_id', '=', model_id), ('ttype', 'in', ['integer', 'float', 'monetary'])]",
        help='Numeric field to aggregate. Leave empty to use Count.',
    )
    measure_operation = fields.Selection(
        selection=MEASURE_OPERATIONS,
        string='Aggregation',
        default='count',
        required=True,
    )
    groupby_field_id = fields.Many2one(
        'ir.model.fields',
        string='Group By',
        domain="[('model_id', '=', model_id), ('store', '=', True)]",
        help='Field to group data by. Required for chart widgets.',
    )
    date_field_id = fields.Many2one(
        'ir.model.fields',
        string='Date Field',
        domain="[('model_id', '=', model_id), ('ttype', 'in', ['date', 'datetime'])]",
        help='Date field used by the global dashboard date filter.',
    )
    domain = fields.Text(
        string='Domain Filter',
        default='[]',
        help='Odoo domain to pre-filter records. Example: [(\"state\", \"=\", \"sale\")]',
    )
    limit = fields.Integer(
        string='Data Point Limit',
        default=10,
        help='Maximum number of data points to show (for charts and tables).',
    )
    sort_order = fields.Selection(
        selection=SORT_ORDERS,
        string='Sort Order',
        default='desc',
    )

    # -------------------------------------------------------------------------
    # Appearance
    # -------------------------------------------------------------------------
    color_scheme = fields.Selection(
        selection=COLOR_SCHEMES,
        string='Color Scheme',
        default='indigo',
    )
    icon = fields.Char(
        string='Icon',
        default='fa-bar-chart',
        help='FontAwesome icon class for KPI/Counter widgets.',
    )

    # -------------------------------------------------------------------------
    # KPI / Trend
    # -------------------------------------------------------------------------
    show_trend = fields.Boolean(
        string='Show Trend',
        default=False,
        help='Show percentage change vs prior period (KPI Card only).',
    )
    trend_period = fields.Selection(
        selection=TREND_PERIODS,
        string='Compare With',
        default='month',
    )

    # -------------------------------------------------------------------------
    # Conditional Formatting (Unique Feature)
    # -------------------------------------------------------------------------
    use_thresholds = fields.Boolean(
        string='Use Conditional Colors',
        default=False,
        help='Change widget color based on value vs thresholds.',
    )
    threshold_good = fields.Float(
        string='Good Threshold (≥)',
        default=100.0,
        help='Value at or above this → green.',
    )
    threshold_warning = fields.Float(
        string='Warning Threshold (≥)',
        default=80.0,
        help='Value at or above this (but below good) → yellow.',
    )
    # Below threshold_warning → red

    # -------------------------------------------------------------------------
    # Per-Widget Date Override (Unique Feature)
    # -------------------------------------------------------------------------
    override_date_filter = fields.Boolean(
        string='Override Date Filter',
        default=False,
        help='Use a fixed date preset for this widget, ignoring the global filter.',
    )
    date_filter_preset = fields.Selection(
        selection=[
            ('today', 'Today'),
            ('yesterday', 'Yesterday'),
            ('this_week', 'This Week'),
            ('last_week', 'Last Week'),
            ('this_month', 'This Month'),
            ('last_month', 'Last Month'),
            ('this_quarter', 'This Quarter'),
            ('last_quarter', 'Last Quarter'),
            ('this_year', 'This Year'),
            ('last_year', 'Last Year'),
            ('all_time', 'All Time'),
        ],
        string='Fixed Date Preset',
        default='this_month',
    )

    # -------------------------------------------------------------------------
    # Widget Notes (Unique Feature)
    # -------------------------------------------------------------------------
    notes = fields.Text(
        string='Widget Notes',
        help='Private context notes shown on the widget header.',
    )

    # -------------------------------------------------------------------------
    # Data Table Config
    # -------------------------------------------------------------------------
    table_field_ids = fields.Many2many(
        'ir.model.fields',
        'giga_widget_table_fields_rel',
        'widget_id',
        'field_id',
        string='Table Columns',
        domain="[('model_id', '=', model_id), ('store', '=', True)]",
    )
    table_row_limit = fields.Integer(string='Rows Per Page', default=10)

    # =========================================================================
    # CORE DATA ENGINE
    # =========================================================================

    def get_widget_data(self, date_from=None, date_to=None):
        """
        Main data query method. Called from the HTTP controller.
        Returns a JSON-serializable dict ready for Chart.js / widget rendering.

        Args:
            date_from (str|None): ISO date string 'YYYY-MM-DD'
            date_to   (str|None): ISO date string 'YYYY-MM-DD'
        Returns:
            dict with keys depending on widget_type
        """
        self.ensure_one()
        _logger.debug('Widget %s (%s) data requested', self.id, self.widget_type)

        # 1. Permission check
        if self.model_id and self.model_name:
            try:
                self.env[self.model_name].check_access_rights('read')
            except AccessError:
                return {
                    'error': 'access_denied',
                    'message': _('You do not have access to %s') % self.model_id.name,
                    'widget_id': self.id,
                }
        else:
            return {
                'error': 'config_error',
                'message': _('Widget data model not configured.'),
                'widget_id': self.id,
            }

        # 2. Resolve date filter
        if self.override_date_filter:
            date_from, date_to = self._resolve_date_preset(self.date_filter_preset)

        # 3. Build domain
        try:
            domain = safe_eval(
                self.domain or '[]',
                {'user': self.env.user, 'datetime': datetime, 'timedelta': timedelta},
            )
        except Exception as e:
            _logger.warning('Widget %s: domain eval error: %s', self.id, e)
            domain = []

        if self.date_field_id and date_from:
            domain = domain + [(self.date_field_id.name, '>=', date_from)]
        if self.date_field_id and date_to:
            domain = domain + [(self.date_field_id.name, '<=', date_to)]

        # 4. Dispatch query by widget type
        try:
            if self.widget_type == 'counter':
                result = self._query_counter(domain)
            elif self.widget_type == 'kpi_card':
                result = self._query_kpi(domain, date_from, date_to)
            elif self.widget_type == 'data_table':
                result = self._query_table(domain)
            else:
                result = self._query_grouped(domain)
        except Exception as e:
            _logger.error('Widget %s query error: %s', self.id, e, exc_info=True)
            return {
                'error': 'query_failed',
                'message': str(e),
                'widget_id': self.id,
            }

        # 5. Attach metadata
        result.update({
            'widget_id': self.id,
            'widget_type': self.widget_type,
            'color_scheme': self.color_scheme,
            'colors': COLOR_PALETTE.get(self.color_scheme, COLOR_PALETTE['indigo']),
        })

        # 6. Threshold evaluation
        if self.use_thresholds and 'value' in result:
            result['threshold_status'] = self._evaluate_threshold(result['value'])

        return result

    # -------------------------------------------------------------------------
    # Query Implementations
    # -------------------------------------------------------------------------

    def _query_counter(self, domain):
        """Single integer count."""
        Model = self.env[self.model_name]
        count = Model.search_count(domain)
        return {
            'value': count,
            'formatted': self._format_number(count),
            'label': self.name,
            'icon': self.icon,
        }

    def _query_kpi(self, domain, date_from=None, date_to=None):
        """Single aggregated value, optionally with trend."""
        value = self._aggregate_single(domain)
        result = {
            'value': value,
            'formatted': self._format_number(value),
            'label': self.name,
            'icon': self.icon,
        }
        if self.show_trend and self.date_field_id:
            prior_from, prior_to = self._get_prior_period_dates(date_from, date_to)
            prior_domain = list(domain)
            # Remove existing date conditions from domain and replace with prior
            prior_domain_clean = [
                c for c in prior_domain
                if not (isinstance(c, (list, tuple)) and len(c) == 3
                        and c[0] == self.date_field_id.name and c[1] in ('>=', '<='))
            ]
            if prior_from:
                prior_domain_clean.append((self.date_field_id.name, '>=', prior_from))
            if prior_to:
                prior_domain_clean.append((self.date_field_id.name, '<=', prior_to))
            prior_value = self._aggregate_single(prior_domain_clean)
            if prior_value and prior_value != 0:
                trend_pct = ((value - prior_value) / abs(prior_value)) * 100
            else:
                trend_pct = 0.0
            result['trend_pct'] = round(trend_pct, 1)
            result['trend_direction'] = 'up' if trend_pct >= 0 else 'down'
            result['prior_value'] = self._format_number(prior_value)
        return result

    def _query_grouped(self, domain):
        """Grouped aggregation for chart widgets."""
        if not self.groupby_field_id:
            return {'labels': [], 'datasets': [], 'error': 'no_groupby'}

        Model = self.env[self.model_name]
        groupby_name = self.groupby_field_id.name

        # Build fields list
        if self.measure_field_id and self.measure_operation != 'count':
            fields_list = [
                f"{self.measure_operation}({self.measure_field_id.name})"
                if self.measure_operation in ('sum', 'avg', 'min', 'max')
                else self.measure_field_id.name
            ]
        else:
            fields_list = ['id']

        try:
            rows = Model.read_group(
                domain=domain,
                fields=fields_list if self.measure_operation == 'count' else fields_list,
                groupby=[groupby_name],
                limit=self.limit,
                orderby=self._get_order_by(),
            )
        except Exception as e:
            _logger.warning('read_group error for widget %s: %s', self.id, e)
            rows = []

        labels = []
        values = []
        for row in rows:
            # Get label
            raw = row.get(groupby_name)
            if isinstance(raw, (list, tuple)):
                # Many2one returns [id, name]
                labels.append(str(raw[1]) if len(raw) > 1 else str(raw[0]))
            elif raw is False or raw is None:
                labels.append(_('Undefined'))
            else:
                labels.append(str(raw))

            # Get value
            if self.measure_operation == 'count':
                values.append(row.get(groupby_name + '_count', 0))
            elif self.measure_field_id:
                field_key = self.measure_field_id.name
                values.append(row.get(field_key, 0) or 0)
            else:
                values.append(row.get('id_count', 0))

        colors = COLOR_PALETTE.get(self.color_scheme, COLOR_PALETTE['indigo'])
        chartjs_type = CHARTJS_TYPE_MAP.get(self.widget_type, 'bar')
        is_area = self.widget_type == 'area_chart'

        return {
            'type': chartjs_type,
            'labels': labels,
            'datasets': [{
                'label': self.name,
                'data': values,
                'backgroundColor': colors[:len(values)] if chartjs_type in ('pie', 'doughnut')
                    else (colors[0] + '33'),  # 20% opacity fill for bars
                'borderColor': colors[0],
                'borderWidth': 2,
                'fill': is_area,
                'tension': 0.4 if chartjs_type == 'line' else 0,
            }],
            'total': sum(values),
        }

    def _query_table(self, domain):
        """Tabular data for data_table widget."""
        Model = self.env[self.model_name]

        # Determine columns
        if self.table_field_ids:
            field_names = [f.name for f in self.table_field_ids]
        else:
            # Default: show name + measure field + groupby field
            field_names = ['display_name']
            if self.measure_field_id:
                field_names.append(self.measure_field_id.name)
            if self.groupby_field_id:
                field_names.append(self.groupby_field_id.name)

        # Limit columns to 6 max for performance
        field_names = list(dict.fromkeys(field_names))[:6]

        try:
            records = Model.search_read(
                domain=domain,
                fields=field_names,
                limit=self.limit,
                order=self._get_order_by(),
            )
        except Exception as e:
            _logger.warning('search_read error for table widget %s: %s', self.id, e)
            records = []

        # Build column headers from field strings
        model_fields = Model.fields_get(field_names, attributes=['string', 'type'])
        columns = [
            {
                'key': fname,
                'label': model_fields.get(fname, {}).get('string', fname),
                'type': model_fields.get(fname, {}).get('type', 'char'),
            }
            for fname in field_names
            if fname in model_fields
        ]

        # Sanitize record values for JSON
        rows = []
        for rec in records:
            row = {}
            for col in columns:
                val = rec.get(col['key'])
                if isinstance(val, (list, tuple)):
                    val = val[1] if len(val) > 1 else val[0] if val else ''
                elif val is False or val is None:
                    val = ''
                row[col['key']] = val
            rows.append(row)

        return {
            'columns': columns,
            'rows': rows,
            'total_rows': len(rows),
        }

    # -------------------------------------------------------------------------
    # Helper Methods
    # -------------------------------------------------------------------------

    def _aggregate_single(self, domain):
        """Run a single-value aggregation on the model."""
        Model = self.env[self.model_name]
        if self.measure_operation == 'count' or not self.measure_field_id:
            return Model.search_count(domain)

        field = self.measure_field_id.name
        op = self.measure_operation

        if op == 'sum':
            rows = Model.read_group(domain=domain, fields=[f'sum({field})'], groupby=[])
            return rows[0].get(field, 0) if rows else 0
        elif op == 'avg':
            rows = Model.read_group(domain=domain, fields=[f'avg({field})'], groupby=[])
            return round(rows[0].get(field, 0) or 0, 2) if rows else 0
        elif op == 'min':
            rows = Model.read_group(domain=domain, fields=[f'min({field})'], groupby=[])
            return rows[0].get(field, 0) if rows else 0
        elif op == 'max':
            rows = Model.read_group(domain=domain, fields=[f'max({field})'], groupby=[])
            return rows[0].get(field, 0) if rows else 0
        return 0

    def _get_order_by(self):
        """Build orderby string for queries."""
        if self.measure_field_id and self.measure_operation != 'count':
            return f'{self.measure_field_id.name} {self.sort_order}'
        return f'id {self.sort_order}'

    def _format_number(self, value):
        """Format number for display (1200 → '1.2K')."""
        if value is None:
            return '0'
        try:
            v = float(value)
        except (TypeError, ValueError):
            return str(value)

        if abs(v) >= 1_000_000:
            return f'{v / 1_000_000:.1f}M'
        elif abs(v) >= 1_000:
            return f'{v / 1_000:.1f}K'
        elif v == int(v):
            return str(int(v))
        else:
            return f'{v:,.2f}'

    def _evaluate_threshold(self, value):
        """Return 'good', 'warning', or 'danger' based on thresholds."""
        try:
            v = float(value)
        except (TypeError, ValueError):
            return 'good'
        if v >= self.threshold_good:
            return 'good'
        elif v >= self.threshold_warning:
            return 'warning'
        return 'danger'

    @staticmethod
    def _resolve_date_preset(preset):
        """Convert a preset key to (date_from, date_to) ISO strings."""
        today = datetime.now().date()

        if preset == 'today':
            return str(today), str(today)
        elif preset == 'yesterday':
            d = today - timedelta(days=1)
            return str(d), str(d)
        elif preset == 'this_week':
            start = today - timedelta(days=today.weekday())
            return str(start), str(today)
        elif preset == 'last_week':
            start = today - timedelta(days=today.weekday() + 7)
            end = start + timedelta(days=6)
            return str(start), str(end)
        elif preset == 'this_month':
            start = today.replace(day=1)
            return str(start), str(today)
        elif preset == 'last_month':
            first_this = today.replace(day=1)
            last_prev = first_this - timedelta(days=1)
            start = last_prev.replace(day=1)
            return str(start), str(last_prev)
        elif preset == 'this_quarter':
            q = (today.month - 1) // 3
            start = today.replace(month=q * 3 + 1, day=1)
            return str(start), str(today)
        elif preset == 'last_quarter':
            q = (today.month - 1) // 3
            if q == 0:
                start = today.replace(year=today.year - 1, month=10, day=1)
                end = today.replace(year=today.year - 1, month=12, day=31)
            else:
                start = today.replace(month=(q - 1) * 3 + 1, day=1)
                end = today.replace(month=q * 3, day=1) - timedelta(days=1)
            return str(start), str(end)
        elif preset == 'this_year':
            start = today.replace(month=1, day=1)
            return str(start), str(today)
        elif preset == 'last_year':
            start = today.replace(year=today.year - 1, month=1, day=1)
            end = today.replace(year=today.year - 1, month=12, day=31)
            return str(start), str(end)
        else:  # all_time
            return None, None

    def _get_prior_period_dates(self, date_from, date_to):
        """Given a date range, return the equivalent prior period."""
        if not date_from or not date_to:
            return None, None
        try:
            from_dt = datetime.strptime(date_from, '%Y-%m-%d').date()
            to_dt = datetime.strptime(date_to, '%Y-%m-%d').date()
            delta = (to_dt - from_dt) + timedelta(days=1)
            prior_to = from_dt - timedelta(days=1)
            prior_from = prior_to - delta + timedelta(days=1)
            return str(prior_from), str(prior_to)
        except Exception:
            return None, None

    @api.model
    def get_available_models(self, search=''):
        """Return ir.model records the current user can read."""
        all_models = self.env['ir.model'].search([
            ('transient', '=', False),
            ('model', 'not like', 'ir.%'),
            ('model', 'not like', 'base.%'),
        ], order='name')

        result = []
        for m in all_models:
            # Filter by search
            if search and search.lower() not in m.name.lower() and search.lower() not in m.model.lower():
                continue
            # Check access without raising
            try:
                self.env[m.model].check_access_rights('read')
                result.append({
                    'id': m.id,
                    'name': m.name,
                    'model': m.model,
                })
            except Exception:
                pass
        return result[:50]  # Cap at 50 for performance

    @api.model
    def get_model_fields(self, model_name, field_types=None):
        """Return fields of a model, optionally filtered by type."""
        try:
            Model = self.env[model_name]
            Model.check_access_rights('read')
        except Exception:
            return []

        field_types = field_types or []
        ir_model = self.env['ir.model'].search([('model', '=', model_name)], limit=1)
        if not ir_model:
            return []

        domain = [('model_id', '=', ir_model.id), ('store', '=', True)]
        if field_types:
            domain.append(('ttype', 'in', field_types))

        fields = self.env['ir.model.fields'].search(domain, order='field_description')
        return [
            {
                'id': f.id,
                'name': f.name,
                'label': f.field_description,
                'type': f.ttype,
            }
            for f in fields
        ]
