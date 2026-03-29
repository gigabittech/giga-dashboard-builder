# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
from unittest.mock import patch


class TestWidgetData(TransactionCase):
    """Test giga.dashboard.widget data query engine."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Widget = cls.env['giga.dashboard.widget']
        cls.model_partner = cls.env['ir.model'].search([('model', '=', 'res.partner')], limit=1)
        cls.model_sale = cls.env['ir.model'].search([('model', '=', 'sale.order')], limit=1)

        # Get admin dashboard to attach widgets to
        cls.dashboard = cls.env['giga.dashboard'].create({
            'name': 'Test Dashboard',
            'user_id': cls.env.ref('base.user_admin').id,
            'company_id': cls.env.ref('base.main_company').id,
        })

    def _create_widget(self, widget_type='counter', model_id=None, **kwargs):
        if model_id is None:
            model_id = self.model_partner
        vals = {
            'name': 'Test Widget',
            'dashboard_id': self.dashboard.id,
            'widget_type': widget_type,
            'model_id': model_id.id,
            'measure_operation': 'count',
        }
        vals.update(kwargs)
        return self.Widget.create(vals)

    # -------------------------------------------------------------------------
    # Counter
    # -------------------------------------------------------------------------

    def test_counter_returns_value(self):
        widget = self._create_widget('counter')
        data = widget.get_widget_data()
        self.assertNotIn('error', data)
        self.assertIn('value', data)
        self.assertIsInstance(data['value'], int)

    def test_counter_correct_count(self):
        """Counter should match search_count on same domain."""
        widget = self._create_widget('counter', domain='[("customer_rank", ">", 0)]')
        data = widget.get_widget_data()
        expected = self.env['res.partner'].search_count([('customer_rank', '>', 0)])
        self.assertEqual(data['value'], expected)

    def test_counter_empty_result_not_error(self):
        """Counter with a domain that returns 0 records should return 0, not error."""
        widget = self._create_widget(
            'counter',
            domain='[("name", "=", "__nonexistent_xyz_99__")]'
        )
        data = widget.get_widget_data()
        self.assertNotIn('error', data)
        self.assertEqual(data['value'], 0)

    # -------------------------------------------------------------------------
    # KPI Card
    # -------------------------------------------------------------------------

    def test_kpi_returns_value(self):
        widget = self._create_widget('kpi_card')
        data = widget.get_widget_data()
        self.assertNotIn('error', data)
        self.assertIn('value', data)
        self.assertIn('formatted', data)

    def test_kpi_formatted_large_number(self):
        """Large numbers should be formatted with K/M suffix."""
        widget = self._create_widget('kpi_card')
        # Test the internal formatter directly
        self.assertEqual(widget._format_number(1500), '1.5K')
        self.assertEqual(widget._format_number(2_500_000), '2.5M')
        self.assertEqual(widget._format_number(42), '42')
        self.assertEqual(widget._format_number(0), '0')

    def test_kpi_trend_fields_present_when_enabled(self):
        """When show_trend=True, result should include trend_pct and trend_direction."""
        date_field = self.env['ir.model.fields'].search([
            ('model_id', '=', self.model_partner.id),
            ('name', '=', 'create_date'),
        ], limit=1)
        widget = self._create_widget(
            'kpi_card',
            show_trend=True,
            date_field_id=date_field.id,
        )
        data = widget.get_widget_data(date_from='2024-01-01', date_to='2024-12-31')
        # Should have trend keys (even if 0)
        self.assertIn('trend_pct', data)
        self.assertIn('trend_direction', data)

    # -------------------------------------------------------------------------
    # Threshold Evaluation
    # -------------------------------------------------------------------------

    def test_threshold_good(self):
        widget = self._create_widget('kpi_card', use_thresholds=True,
                                     threshold_good=100.0, threshold_warning=50.0)
        self.assertEqual(widget._evaluate_threshold(150), 'good')

    def test_threshold_warning(self):
        widget = self._create_widget('kpi_card', use_thresholds=True,
                                     threshold_good=100.0, threshold_warning=50.0)
        self.assertEqual(widget._evaluate_threshold(75), 'warning')

    def test_threshold_danger(self):
        widget = self._create_widget('kpi_card', use_thresholds=True,
                                     threshold_good=100.0, threshold_warning=50.0)
        self.assertEqual(widget._evaluate_threshold(25), 'danger')

    # -------------------------------------------------------------------------
    # Access Rights
    # -------------------------------------------------------------------------

    def test_access_denied_returns_error_not_exception(self):
        """Widget for a model the user can't read should return error dict, not raise."""
        # Create a user with no special rights
        no_access_user = self.env['res.users'].create({
            'name': 'No Access User',
            'login': 'no_access_test_giga@test.com',
            'groups_id': [(6, 0, [self.env.ref('base.group_user').id])],
        })
        widget = self._create_widget('counter', model_id=self.model_sale)
        data = widget.sudo(no_access_user).get_widget_data()
        self.assertIn('error', data)
        self.assertEqual(data['error'], 'access_denied')

    # -------------------------------------------------------------------------
    # Date Preset Resolution
    # -------------------------------------------------------------------------

    def test_date_preset_today(self):
        from datetime import date
        from_d, to_d = self.Widget._resolve_date_preset('today')
        today = str(date.today())
        self.assertEqual(from_d, today)
        self.assertEqual(to_d, today)

    def test_date_preset_all_time(self):
        from_d, to_d = self.Widget._resolve_date_preset('all_time')
        self.assertIsNone(from_d)
        self.assertIsNone(to_d)

    def test_date_preset_this_month_start(self):
        from datetime import date
        from_d, _ = self.Widget._resolve_date_preset('this_month')
        today = date.today()
        expected_start = today.replace(day=1)
        self.assertEqual(from_d, str(expected_start))

    # -------------------------------------------------------------------------
    # Prior Period
    # -------------------------------------------------------------------------

    def test_prior_period_calculation(self):
        widget = self._create_widget('kpi_card')
        prior_from, prior_to = widget._get_prior_period_dates('2024-02-01', '2024-02-29')
        self.assertEqual(prior_to, '2024-01-31')
        self.assertEqual(prior_from, '2024-01-02')

    def test_prior_period_none_on_no_dates(self):
        widget = self._create_widget('kpi_card')
        pf, pt = widget._get_prior_period_dates(None, None)
        self.assertIsNone(pf)
        self.assertIsNone(pt)

    # -------------------------------------------------------------------------
    # Domain Safety
    # -------------------------------------------------------------------------

    def test_malformed_domain_falls_back_to_empty(self):
        """Bad domain string should not crash — falls back to []."""
        widget = self._create_widget('counter', domain='THIS IS NOT A DOMAIN')
        data = widget.get_widget_data()
        # Should return data (with empty domain) not crash
        self.assertIn('value', data)

    # -------------------------------------------------------------------------
    # Available Models / Fields
    # -------------------------------------------------------------------------

    def test_get_available_models_returns_list(self):
        result = self.Widget.get_available_models()
        self.assertIsInstance(result, list)
        self.assertTrue(len(result) > 0)
        # Each item has required keys
        for item in result[:5]:
            self.assertIn('id', item)
            self.assertIn('name', item)
            self.assertIn('model', item)

    def test_get_available_models_search_filter(self):
        result = self.Widget.get_available_models(search='partner')
        for item in result:
            self.assertTrue(
                'partner' in item['name'].lower() or 'partner' in item['model'].lower()
            )

    def test_get_model_fields_type_filter(self):
        result = self.Widget.get_model_fields(
            model_name='res.partner',
            field_types=['char', 'text'],
        )
        self.assertTrue(len(result) > 0)
        for f in result:
            self.assertIn(f['type'], ['char', 'text'])
