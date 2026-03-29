/** @odoo-module **/
/**
 * DragDropGrid — Pure-JS 12-column CSS Grid with drag-to-reorder and corner-resize.
 * No external library. Emits custom events: 'layout-changed'.
 */

const COLS = 12;
const GAP = 16;
const ROW_HEIGHT = 90; // px
const MIN_W = 2;
const MIN_H = 1;
const MAX_W = 12;
const MAX_H = 8;

export class DragDropGrid {
    constructor(containerEl, { onLayoutChange, cols = COLS, rowHeight = ROW_HEIGHT, gap = GAP } = {}) {
        this.container = containerEl;
        this.onLayoutChange = onLayoutChange || (() => {});
        this.cols = cols;
        this.rowHeight = rowHeight;
        this.gap = gap;

        // layout: [{ widget_id, x, y, w, h }]
        this.layout = [];
        this._ghostEl = null;
        this._dragging = null;
        this._resizing = null;

        this._onPointerDown = this._onPointerDown.bind(this);
        this._onPointerMove = this._onPointerMove.bind(this);
        this._onPointerUp   = this._onPointerUp.bind(this);

        this.container.addEventListener('pointerdown', this._onPointerDown);
        window.addEventListener('pointermove', this._onPointerMove);
        window.addEventListener('pointerup',   this._onPointerUp);
    }

    // =========================================================================
    // Layout API
    // =========================================================================

    setLayout(layout) {
        this.layout = layout.map(item => ({ ...item }));
        this._applyLayout();
    }

    getLayout() {
        return this.layout.map(item => ({ ...item }));
    }

    addWidget(widgetId, preferredW = 3, preferredH = 3) {
        const pos = this._findFreePosition(preferredW, preferredH);
        const item = { widget_id: widgetId, ...pos, w: preferredW, h: preferredH };
        this.layout.push(item);
        this._applyLayout();
        this.onLayoutChange(this.getLayout());
        return item;
    }

    removeWidget(widgetId) {
        this.layout = this.layout.filter(i => i.widget_id !== widgetId);
        this._applyLayout();
        this.onLayoutChange(this.getLayout());
    }

    resetLayout() {
        // Auto-pack all items in a single-column strip
        let y = 0;
        this.layout = this.layout.map(item => {
            const newItem = { ...item, x: 0, y, w: Math.min(item.w, this.cols) };
            y += newItem.h;
            return newItem;
        });
        this._applyLayout();
        this.onLayoutChange(this.getLayout());
    }

    destroy() {
        this.container.removeEventListener('pointerdown', this._onPointerDown);
        window.removeEventListener('pointermove', this._onPointerMove);
        window.removeEventListener('pointerup',   this._onPointerUp);
    }

    // =========================================================================
    // CSS Grid Application
    // =========================================================================

    _applyLayout() {
        for (const item of this.layout) {
            const el = this.container.querySelector(`[data-widget-id="${item.widget_id}"]`);
            if (!el) continue;
            el.style.gridColumn = `${item.x + 1} / span ${item.w}`;
            el.style.gridRow    = `${item.y + 1} / span ${item.h}`;
        }
    }

    _getLayoutItem(widgetId) {
        return this.layout.find(i => i.widget_id === widgetId);
    }

    // =========================================================================
    // Grid Math
    // =========================================================================

    _getContainerRect() { return this.container.getBoundingClientRect(); }

    _cellWidth() {
        const rect = this._getContainerRect();
        return (rect.width - (this.cols - 1) * this.gap) / this.cols;
    }

    _pxToGrid(px, py) {
        const rect = this._getContainerRect();
        const cw = this._cellWidth();
        const x = Math.round((px - rect.left) / (cw + this.gap));
        const y = Math.round((py - rect.top)  / (this.rowHeight + this.gap));
        return {
            x: Math.max(0, Math.min(x, this.cols - 1)),
            y: Math.max(0, y),
        };
    }

    _pxSizeToGrid(dw, dh) {
        const cw = this._cellWidth();
        const cols = Math.round(dw / (cw + this.gap));
        const rows = Math.round(dh / (this.rowHeight + this.gap));
        return {
            w: Math.max(MIN_W, Math.min(cols, MAX_W)),
            h: Math.max(MIN_H, Math.min(rows, MAX_H)),
        };
    }

    _hasCollision(item, excludeId) {
        for (const other of this.layout) {
            if (other.widget_id === excludeId) continue;
            if (item.x < other.x + other.w &&
                item.x + item.w > other.x &&
                item.y < other.y + other.h &&
                item.y + item.h > other.y) {
                return true;
            }
        }
        return false;
    }

    _findFreePosition(w, h) {
        // Scan rows top-to-bottom to find a gap
        for (let y = 0; y < 100; y++) {
            for (let x = 0; x <= this.cols - w; x++) {
                const candidate = { widget_id: '__test__', x, y, w, h };
                if (!this._hasCollision(candidate, '__test__')) {
                    return { x, y };
                }
            }
        }
        return { x: 0, y: this.layout.reduce((max, i) => Math.max(max, i.y + i.h), 0) };
    }

    // =========================================================================
    // Ghost Element
    // =========================================================================

    _createGhost(item) {
        const ghost = document.createElement('div');
        ghost.className = 'giga-grid-ghost';
        ghost.style.gridColumn = `${item.x + 1} / span ${item.w}`;
        ghost.style.gridRow    = `${item.y + 1} / span ${item.h}`;
        ghost.style.pointerEvents = 'none';
        this.container.appendChild(ghost);
        this._ghostEl = ghost;
    }

    _updateGhost(item) {
        if (!this._ghostEl) return;
        this._ghostEl.style.gridColumn = `${item.x + 1} / span ${item.w}`;
        this._ghostEl.style.gridRow    = `${item.y + 1} / span ${item.h}`;
    }

    _removeGhost() {
        if (this._ghostEl) {
            this._ghostEl.remove();
            this._ghostEl = null;
        }
    }

    // =========================================================================
    // Pointer Events
    // =========================================================================

    _onPointerDown(e) {
        const editMode = this.container.classList.contains('giga-grid--edit-mode');
        if (!editMode) return;

        const widgetEl = e.target.closest('[data-widget-id]');
        if (!widgetEl) return;

        const widgetId = parseInt(widgetEl.dataset.widgetId);
        const item = this._getLayoutItem(widgetId);
        if (!item) return;

        // Resize handle
        if (e.target.closest('.giga-widget__resize')) {
            e.preventDefault();
            widgetEl.setPointerCapture(e.pointerId);
            this._resizing = {
                widgetId,
                item: { ...item },
                startPx: { x: e.clientX, y: e.clientY },
                startSize: { w: item.w, h: item.h },
                el: widgetEl,
            };
            widgetEl.classList.add('giga-widget--resizing');
            return;
        }

        // Drag (header only)
        if (e.target.closest('.giga-widget__header')) {
            e.preventDefault();
            widgetEl.setPointerCapture(e.pointerId);
            const rect = widgetEl.getBoundingClientRect();
            this._dragging = {
                widgetId,
                item: { ...item },
                startGridPos: { x: item.x, y: item.y },
                startMouse: { x: e.clientX, y: e.clientY },
                offset: { x: e.clientX - rect.left, y: e.clientY - rect.top },
                el: widgetEl,
            };
            widgetEl.classList.add('giga-widget--dragging');
            this._createGhost({ ...item });
        }
    }

    _onPointerMove(e) {
        if (this._dragging) {
            const d = this._dragging;
            const newPos = this._pxToGrid(
                e.clientX - d.offset.x + this._cellWidth() / 2,
                e.clientY - d.offset.y + this.rowHeight / 2,
            );
            const candidate = {
                widget_id: d.widgetId,
                x: Math.min(newPos.x, this.cols - d.item.w),
                y: Math.max(0, newPos.y),
                w: d.item.w,
                h: d.item.h,
            };
            if (!this._hasCollision(candidate, d.widgetId)) {
                d.item.x = candidate.x;
                d.item.y = candidate.y;
                this._updateGhost(d.item);
            }
        }

        if (this._resizing) {
            const r = this._resizing;
            const dx = e.clientX - r.startPx.x;
            const dy = e.clientY - r.startPx.y;
            const cw = this._cellWidth();
            const newW = Math.max(MIN_W, Math.min(MAX_W, r.startSize.w + Math.round(dx / (cw + this.gap))));
            const newH = Math.max(MIN_H, Math.min(MAX_H, r.startSize.h + Math.round(dy / (this.rowHeight + this.gap))));
            const candidate = { ...r.item, w: newW, h: newH };
            if (candidate.x + newW <= this.cols && !this._hasCollision(candidate, r.item.widget_id)) {
                r.item.w = newW;
                r.item.h = newH;
                r.el.style.gridColumn = `${r.item.x + 1} / span ${newW}`;
                r.el.style.gridRow    = `${r.item.y + 1} / span ${newH}`;
            }
        }
    }

    _onPointerUp(e) {
        if (this._dragging) {
            const d = this._dragging;
            d.el.classList.remove('giga-widget--dragging');
            this._removeGhost();

            // Apply new position
            const layoutItem = this._getLayoutItem(d.widgetId);
            if (layoutItem) {
                layoutItem.x = d.item.x;
                layoutItem.y = d.item.y;
            }
            this._applyLayout();
            this.onLayoutChange(this.getLayout());
            this._dragging = null;
        }

        if (this._resizing) {
            const r = this._resizing;
            r.el.classList.remove('giga-widget--resizing');
            const layoutItem = this._getLayoutItem(r.widgetId);
            if (layoutItem) {
                layoutItem.w = r.item.w;
                layoutItem.h = r.item.h;
            }
            this._applyLayout();
            this.onLayoutChange(this.getLayout());
            this._resizing = null;
        }
    }
}
