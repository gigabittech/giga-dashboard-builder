/** @odoo-module **/
/**
 * GigaWidgetWizard — 6-step widget creation wizard.
 * Steps: Type → Data → Group/Filter → Customize → Preview → Done
 */

import { Component, useState } from "@odoo/owl";
import { rpc } from "@web/core/network/rpc";

const WIDGET_TYPE_DEFS = [
    { key: 'counter',       name: 'Counter',       icon: 'fa-hashtag',         desc: 'Single number showing total count or sum' },
    { key: 'kpi_card',      name: 'KPI Card',      icon: 'fa-tachometer',      desc: 'Key metric with trend vs prior period' },
    { key: 'bar_chart',     name: 'Bar Chart',     icon: 'fa-bar-chart',        desc: 'Compare values across categories' },
    { key: 'line_chart',    name: 'Line Chart',    icon: 'fa-line-chart',       desc: 'Trends over time' },
    { key: 'pie_chart',     name: 'Pie Chart',     icon: 'fa-pie-chart',        desc: 'Proportional breakdown by category' },
    { key: 'doughnut_chart',name: 'Doughnut',      icon: 'fa-circle-o-notch',   desc: 'Pie with total in center' },
    { key: 'area_chart',    name: 'Area Chart',    icon: 'fa-area-chart',       desc: 'Filled line chart showing volume' },
    { key: 'data_table',    name: 'Data Table',    icon: 'fa-table',            desc: 'Sortable, paginated rows of data' },
];

const COLOR_SCHEMES = [
    { key: 'indigo', label: 'Indigo' },
    { key: 'cyan',   label: 'Cyan'   },
    { key: 'green',  label: 'Green'  },
    { key: 'orange', label: 'Orange' },
    { key: 'red',    label: 'Red'    },
    { key: 'purple', label: 'Purple' },
    { key: 'pink',   label: 'Pink'   },
    { key: 'amber',  label: 'Amber'  },
];

const ICONS = [
    'fa-bar-chart','fa-line-chart','fa-pie-chart','fa-tachometer',
    'fa-dollar','fa-shopping-cart','fa-users','fa-cube',
    'fa-truck','fa-cogs','fa-building','fa-calendar',
];

const OPERATIONS = [
    { key: 'count', label: 'Count' },
    { key: 'sum',   label: 'Sum'   },
    { key: 'avg',   label: 'Avg'   },
    { key: 'min',   label: 'Min'   },
    { key: 'max',   label: 'Max'   },
];

const SORT_OPTIONS = [
    { key: 'desc', label: 'Descending (highest first)' },
    { key: 'asc',  label: 'Ascending (lowest first)'   },
];

export class GigaWidgetWizard extends Component {
    static template = 'giga_dashboard.WidgetWizard';
    static props = {
        dashboardId: { type: Number },
        onClose:     { type: Function },
        onSuccess:   { type: Function },  // called after widget created
    };

    setup() {
        this.widgetTypes  = WIDGET_TYPE_DEFS;
        this.colorSchemes = COLOR_SCHEMES;
        this.iconOptions  = ICONS;
        this.operations   = OPERATIONS;
        this.sortOptions  = SORT_OPTIONS;

        this.state = useState({
            step: 1,
            totalSteps: 6,

            // Step 1 — Type
            selectedType: null,

            // Step 2 — Data
            modelSearch: '',
            models: [],
            modelsLoading: false,
            selectedModel: null,
            measureFields: [],
            measureFieldsLoading: false,
            selectedMeasureField: null,
            selectedOperation: 'count',

            // Step 3 — Group & Filter
            groupbyFields: [],
            selectedGroupby: null,
            dateFields: [],
            selectedDateField: null,
            domainStr: '[]',

            // Step 4 — Customize
            title: '',
            colorScheme: 'indigo',
            selectedIcon: 'fa-bar-chart',
            limit: 10,
            sortOrder: 'desc',
            showTrend: false,

            // Step 5 — Preview
            previewLoading: false,
            previewData: null,
            previewError: null,

            // Saving
            saving: false,
            savedWidgetId: null,

            // Validation
            validationError: null,
        });
    }

    // =========================================================================
    // Navigation
    // =========================================================================

    get stepDefs() {
        return [
            { num: 1, label: 'Type'      },
            { num: 2, label: 'Data'      },
            { num: 3, label: 'Group'     },
            { num: 4, label: 'Customize' },
            { num: 5, label: 'Preview'   },
            { num: 6, label: 'Done'      },
        ];
    }

    stepState(num) {
        if (num < this.state.step) return 'done';
        if (num === this.state.step) return 'active';
        return 'pending';
    }

    async next() {
        const err = this._validate(this.state.step);
        if (err) { this.state.validationError = err; return; }
        this.state.validationError = null;

        if (this.state.step === 4) {
            await this._loadPreview();
        }
        if (this.state.step === 5) {
            await this._saveWidget();
            return;
        }

        this.state.step++;

        // Side effects per step
        if (this.state.step === 2 && !this.state.models.length) {
            await this._loadModels();
        }
    }

    prev() {
        if (this.state.step > 1) {
            this.state.step--;
            this.state.validationError = null;
        }
    }

    get canGoNext() {
        if (this.state.step === 1) return !!this.state.selectedType;
        if (this.state.step === 2) return !!this.state.selectedModel;
        return true;
    }

    get nextLabel() {
        if (this.state.step === 5) return 'Add to Dashboard';
        if (this.state.step === 6) return null;
        return 'Next →';
    }

    _validate(step) {
        if (step === 1 && !this.state.selectedType) return 'Please select a widget type.';
        if (step === 2 && !this.state.selectedModel) return 'Please select a data model.';
        if (step === 2 && this.state.selectedOperation !== 'count' && !this.state.selectedMeasureField) {
            return 'Please select a measure field, or use "Count".';
        }
        if (step === 4 && !this.state.title.trim()) return 'Please enter a widget title.';
        return null;
    }

    // =========================================================================
    // Step 1 — Type
    // =========================================================================

    selectType(typeKey) {
        this.state.selectedType = typeKey;
        // Default icon based on type
        const def = WIDGET_TYPE_DEFS.find(d => d.key === typeKey);
        if (def) this.state.selectedIcon = def.icon;
        // Default title
        if (!this.state.title) {
            this.state.title = def?.name || '';
        }
    }

    // =========================================================================
    // Step 2 — Data
    // =========================================================================

    async _loadModels(search = '') {
        this.state.modelsLoading = true;
        try {
            const models = await rpc('/giga_dashboard/available_models', { search });
            this.state.models = models || [];
        } finally {
            this.state.modelsLoading = false;
        }
    }

    async onModelSearch(ev) {
        const val = ev.target.value;
        this.state.modelSearch = val;
        await this._loadModels(val);
    }

    async selectModel(model) {
        this.state.selectedModel      = model;
        this.state.selectedMeasureField = null;
        this.state.selectedGroupby    = null;
        this.state.selectedDateField  = null;
        this.state.measureFields      = [];
        this.state.groupbyFields      = [];
        this.state.dateFields         = [];

        // Load numeric fields, all storeable fields, and date fields
        this.state.measureFieldsLoading = true;
        try {
            const [numFields, allFields, dateFields] = await Promise.all([
                rpc('/giga_dashboard/model_fields', {
                    model_name: model.model,
                    field_types: ['integer', 'float', 'monetary'],
                }),
                rpc('/giga_dashboard/model_fields', {
                    model_name: model.model,
                    field_types: [],
                }),
                rpc('/giga_dashboard/model_fields', {
                    model_name: model.model,
                    field_types: ['date', 'datetime'],
                }),
            ]);
            this.state.measureFields = numFields || [];
            this.state.groupbyFields = allFields || [];
            this.state.dateFields    = dateFields || [];

            // Auto-select common date fields
            const commonDates = ['date_order', 'create_date', 'invoice_date', 'date'];
            const autoDate = (dateFields || []).find(f => commonDates.includes(f.name));
            if (autoDate) this.state.selectedDateField = autoDate;
        } finally {
            this.state.measureFieldsLoading = false;
        }
    }

    // =========================================================================
    // Step 5 — Preview
    // =========================================================================

    async _loadPreview() {
        this.state.previewLoading = true;
        this.state.previewError   = null;
        this.state.previewData    = null;

        // Build a temporary widget vals object and request preview data
        const vals = this._buildWidgetVals();
        try {
            // Create a temporary widget, get its data, then delete it
            const createResult = await rpc('/giga_dashboard/create_widget', {
                dashboard_id: this.props.dashboardId,
                widget_vals: { ...vals, name: '__preview__' },
            });
            if (createResult.error) {
                this.state.previewError = createResult.error;
                return;
            }

            const data = await rpc('/giga_dashboard/widget_data', {
                widget_id: createResult.widget_id,
            });
            this.state.previewData = data;

            // Clean up temporary widget
            await rpc('/giga_dashboard/delete_widget', { widget_id: createResult.widget_id });
        } catch (e) {
            this.state.previewError = e.message;
        } finally {
            this.state.previewLoading = false;
        }

        this.state.step = 5;
    }

    async refreshPreview() {
        await this._loadPreview();
    }

    // =========================================================================
    // Save
    // =========================================================================

    async _saveWidget() {
        this.state.saving = true;
        try {
            const vals = this._buildWidgetVals();
            const result = await rpc('/giga_dashboard/create_widget', {
                dashboard_id: this.props.dashboardId,
                widget_vals: vals,
            });
            if (result.error) {
                this.state.validationError = result.error;
                return;
            }
            this.state.savedWidgetId = result.widget_id;
            this.state.step = 6;
            this.props.onSuccess(result.widget_id);
        } finally {
            this.state.saving = false;
        }
    }

    _buildWidgetVals() {
        return {
            name: this.state.title || this.state.selectedType,
            widget_type: this.state.selectedType,
            model_id: this.state.selectedModel?.id,
            measure_field_id: this.state.selectedMeasureField?.id || false,
            measure_operation: this.state.selectedOperation,
            groupby_field_id: this.state.selectedGroupby?.id || false,
            date_field_id: this.state.selectedDateField?.id || false,
            domain: this.state.domainStr || '[]',
            limit: this.state.limit || 10,
            sort_order: this.state.sortOrder,
            color_scheme: this.state.colorScheme,
            icon: this.state.selectedIcon,
            show_trend: this.state.showTrend,
        };
    }

    // =========================================================================
    // Add Another / Close
    // =========================================================================

    addAnother() {
        // Reset to step 1 for next widget
        Object.assign(this.state, {
            step: 1, selectedType: null, selectedModel: null,
            title: '', previewData: null, savedWidgetId: null,
            validationError: null,
        });
    }
}
