# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


class TestGigaDashboard(TransactionCase):
    """Test giga.dashboard model — CRUD, defaults, sharing, company isolation."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Dashboard = cls.env['giga.dashboard']
        cls.admin = cls.env.ref('base.user_admin')
        cls.company = cls.env.ref('base.main_company')

    def _create_dashboard(self, name='Test Dashboard', **kwargs):
        vals = {
            'name': name,
            'user_id': self.admin.id,
            'company_id': self.company.id,
        }
        vals.update(kwargs)
        return self.Dashboard.create(vals)

    # -------------------------------------------------------------------------
    # CRUD
    # -------------------------------------------------------------------------

    def test_create_dashboard(self):
        dash = self._create_dashboard('My Dashboard')
        self.assertTrue(dash.id)
        self.assertEqual(dash.name, 'My Dashboard')
        self.assertFalse(dash.is_default)
        self.assertFalse(dash.is_template)
        self.assertEqual(dash.share_type, 'private')

    def test_duplicate_dashboard(self):
        dash = self._create_dashboard('Original')
        result = dash.action_duplicate()
        self.assertEqual(result['type'], 'ir.actions.client')
        copy_id = result['context']['dashboard_id']
        copy = self.Dashboard.browse(copy_id)
        self.assertIn('Copy of', copy.name)
        self.assertFalse(copy.is_template)

    def test_delete_dashboard(self):
        dash = self._create_dashboard('To Delete')
        dash_id = dash.id
        dash.unlink()
        self.assertFalse(self.Dashboard.search([('id', '=', dash_id)]))

    def test_archive_dashboard(self):
        dash = self._create_dashboard('To Archive')
        dash.active = False
        self.assertFalse(dash.active)
        # Not visible in normal search
        found = self.Dashboard.search([('id', '=', dash.id)])
        self.assertFalse(found)

    # -------------------------------------------------------------------------
    # Default Dashboard Constraint
    # -------------------------------------------------------------------------

    def test_set_default(self):
        dash = self._create_dashboard('Default Test')
        dash.action_set_default()
        self.assertTrue(dash.is_default)

    def test_only_one_default_per_user(self):
        dash1 = self._create_dashboard('Default 1', is_default=True)
        self.assertTrue(dash1.is_default)
        # Second default should unset the first via action_set_default
        dash2 = self._create_dashboard('Default 2')
        dash2.action_set_default()
        self.assertTrue(dash2.is_default)
        dash1.invalidate_recordset()
        self.assertFalse(dash1.is_default)

    def test_constraint_two_defaults(self):
        """Direct write of two defaults should raise ValidationError."""
        self._create_dashboard('Default 1', is_default=True)
        with self.assertRaises(ValidationError):
            self._create_dashboard('Default 2', is_default=True)

    # -------------------------------------------------------------------------
    # Layout JSON
    # -------------------------------------------------------------------------

    def test_save_layout(self):
        dash = self._create_dashboard('Layout Test')
        layout = [{'widget_id': 1, 'x': 0, 'y': 0, 'w': 3, 'h': 2}]
        dash.save_layout(layout)
        loaded = dash.get_layout_data()
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]['w'], 3)

    def test_template_cannot_save_layout(self):
        """Templates are read-only — save_layout should raise."""
        from odoo.exceptions import UserError
        dash = self._create_dashboard('Template', is_template=True)
        with self.assertRaises(UserError):
            dash.save_layout([])

    def test_layout_json_defaults_empty_list(self):
        dash = self._create_dashboard('Layout Default')
        result = dash.get_layout_data()
        self.assertIsInstance(result, list)
        self.assertEqual(result, [])

    # -------------------------------------------------------------------------
    # Sharing
    # -------------------------------------------------------------------------

    def test_share_type_company(self):
        dash = self._create_dashboard('Shared Dashboard', share_type='company')
        self.assertEqual(dash.share_type, 'company')

    def test_widget_count(self):
        dash = self._create_dashboard('Widget Count Test')
        self.assertEqual(dash.widget_count, 0)
        # Create a widget
        model_id = self.env['ir.model'].search([('model', '=', 'res.partner')], limit=1)
        self.env['giga.dashboard.widget'].create({
            'name': 'Test Widget',
            'dashboard_id': dash.id,
            'widget_type': 'counter',
            'model_id': model_id.id,
            'measure_operation': 'count',
        })
        dash.invalidate_recordset()
        self.assertEqual(dash.widget_count, 1)
