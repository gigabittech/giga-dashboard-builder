# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
import json
import logging

_logger = logging.getLogger(__name__)


class GigaDashboard(models.Model):
    _name = 'giga.dashboard'
    _description = 'Giga Dashboard'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'sequence, name'
    _rec_name = 'name'

    # -------------------------------------------------------------------------
    # Core Fields
    # -------------------------------------------------------------------------
    name = fields.Char(
        string='Dashboard Name',
        required=True,
        tracking=True,
        translate=True,
    )
    description = fields.Text(string='Description', translate=True)
    sequence = fields.Integer(string='Sequence', default=10)
    active = fields.Boolean(string='Active', default=True, tracking=True)
    color = fields.Integer(string='Color', default=0)

    # -------------------------------------------------------------------------
    # Layout
    # -------------------------------------------------------------------------
    layout_json = fields.Text(
        string='Layout JSON',
        default='[]',
        help='JSON array storing widget grid positions: [{widget_id, x, y, w, h}]'
    )

    # -------------------------------------------------------------------------
    # Ownership & Multi-Company
    # -------------------------------------------------------------------------
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
        index=True,
    )
    user_id = fields.Many2one(
        'res.users',
        string='Owner',
        default=lambda self: self.env.user,
        required=True,
        index=True,
        tracking=True,
    )
    is_default = fields.Boolean(
        string='Default Dashboard',
        default=False,
        tracking=True,
        help='This dashboard opens automatically when user visits Giga Dashboards.',
    )

    # -------------------------------------------------------------------------
    # Template Flag
    # -------------------------------------------------------------------------
    is_template = fields.Boolean(
        string='Is Template',
        default=False,
        help='Template dashboards are read-only. Duplicate to customize.',
    )
    template_icon = fields.Char(
        string='Template Icon',
        default='fa-tachometer',
        help='FontAwesome class for template card display.',
    )

    # -------------------------------------------------------------------------
    # Sharing
    # -------------------------------------------------------------------------
    share_type = fields.Selection(
        selection=[
            ('private', 'Private'),
            ('company', 'All Company'),
            ('specific', 'Specific Users'),
        ],
        string='Share With',
        default='private',
        required=True,
        tracking=True,
    )
    shared_user_ids = fields.Many2many(
        'res.users',
        'giga_dashboard_shared_users_rel',
        'dashboard_id',
        'user_id',
        string='Shared With Users',
    )

    # -------------------------------------------------------------------------
    # Tags
    # -------------------------------------------------------------------------
    tag_ids = fields.Many2many(
        'giga.dashboard.tag',
        'giga_dashboard_tag_rel',
        'dashboard_id',
        'tag_id',
        string='Tags',
    )

    # -------------------------------------------------------------------------
    # Widgets
    # -------------------------------------------------------------------------
    widget_ids = fields.One2many(
        'giga.dashboard.widget',
        'dashboard_id',
        string='Widgets',
    )
    widget_count = fields.Integer(
        string='Widget Count',
        compute='_compute_widget_count',
    )

    # -------------------------------------------------------------------------
    # Computed / Display
    # -------------------------------------------------------------------------
    def _compute_widget_count(self):
        for dashboard in self:
            dashboard.widget_count = len(dashboard.widget_ids)

    # -------------------------------------------------------------------------
    # Constraints
    # -------------------------------------------------------------------------
    @api.constrains('is_default', 'user_id', 'company_id')
    def _check_one_default(self):
        for rec in self:
            if rec.is_default:
                domain = [
                    ('is_default', '=', True),
                    ('user_id', '=', rec.user_id.id),
                    ('company_id', '=', rec.company_id.id),
                    ('id', '!=', rec.id),
                ]
                if self.search_count(domain) > 0:
                    raise ValidationError(
                        _('User "%s" already has a default dashboard for company "%s". '
                          'Please unset the existing default first.')
                        % (rec.user_id.name, rec.company_id.name)
                    )

    # -------------------------------------------------------------------------
    # Business Actions
    # -------------------------------------------------------------------------
    def action_open_dashboard(self):
        """Open the dashboard canvas view."""
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'giga_dashboard_canvas',
            'name': self.name,
            'context': {
                'dashboard_id': self.id,
                'dashboard_name': self.name,
            },
        }

    def action_set_default(self):
        """Set this as the current user's default dashboard."""
        self.ensure_one()
        # Unset any existing defaults for this user + company
        existing = self.search([
            ('is_default', '=', True),
            ('user_id', '=', self.env.uid),
            ('company_id', '=', self.env.company.id),
            ('id', '!=', self.id),
        ])
        existing.write({'is_default': False})
        self.write({'is_default': True})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Default Dashboard Set'),
                'message': _('"%s" is now your default dashboard.') % self.name,
                'type': 'success',
                'sticky': False,
            }
        }

    def action_duplicate(self):
        """Duplicate this dashboard (copies widgets and layout)."""
        self.ensure_one()
        new_name = _('Copy of %s') % self.name
        new_dashboard = self.copy({
            'name': new_name,
            'is_template': False,
            'is_default': False,
            'user_id': self.env.uid,
        })
        return new_dashboard.action_open_dashboard()

    def action_toggle_share(self):
        """Quick toggle between private and company-wide sharing."""
        self.ensure_one()
        if self.share_type == 'private':
            self.share_type = 'company'
        else:
            self.share_type = 'private'

    @api.model
    def get_default_dashboard(self):
        """Return the current user's default dashboard ID, or None."""
        default = self.search([
            ('is_default', '=', True),
            ('user_id', '=', self.env.uid),
            ('company_id', '=', self.env.company.id),
        ], limit=1)
        return default.id if default else None

    @api.model
    def get_accessible_dashboards(self):
        """
        Return all dashboards the current user can see:
        - Own dashboards
        - Company-shared dashboards
        - Specifically shared with this user
        - Templates (always visible)
        """
        uid = self.env.uid
        cid = self.env.company.id
        domain = [
            '|', '|', '|',
            ('user_id', '=', uid),
            ('is_template', '=', True),
            ('share_type', '=', 'company'),
            '&',
            ('share_type', '=', 'specific'),
            ('shared_user_ids', 'in', [uid]),
        ]
        # Always filter by company
        domain = [('company_id', '=', cid)] + domain
        return self.search(domain)

    def get_layout_data(self):
        """Parse layout JSON safely."""
        self.ensure_one()
        try:
            return json.loads(self.layout_json or '[]')
        except (json.JSONDecodeError, TypeError):
            return []

    def save_layout(self, layout_data):
        """Save layout JSON from frontend."""
        self.ensure_one()
        if self.is_template:
            raise UserError(_('Cannot edit a template dashboard. Please duplicate it first.'))
        self.layout_json = json.dumps(layout_data)
        return True
