import { LightningElement, api, track } from 'lwc';
import { FlowAttributeChangeEvent } from 'lightning/flowSupport';

export default class TxCardSelector extends LightningElement {
    @api label;
    @api helpText;
    @api multiSelect = false;
    @api required = false;
    @track errorMessage;
    _options = [];
    _selected = [];

    @api
    get optionsJson() { return JSON.stringify(this._options); }
    set optionsJson(v) {
        try { this._options = v ? JSON.parse(v) : []; } catch (e) { this._options = []; }
    }

    @api
    get value() { return this._selected.join(';'); }
    set value(v) { this._selected = v ? String(v).split(';').map((s) => s.trim()).filter((s) => s) : []; }

    get cards() {
        return this._options.map((o) => {
            const selected = this._selected.includes(o.value);
            let cls = 'tx-card slds-box slds-box_link';
            if (selected) cls += ' tx-card_selected';
            if (o.disabled) cls += ' tx-card_disabled';
            return {
                ...o,
                selected,
                cls,
                icon: o.icon || 'utility:check',
                ariaPressed: selected ? 'true' : 'false',
                tabindex: o.disabled ? '-1' : '0'
            };
        });
    }

    handleClick(event) {
        const val = event.currentTarget.dataset.value;
        const opt = this._options.find((o) => o.value === val);
        if (!opt || opt.disabled) return;
        if (this.multiSelect) {
            this._selected = this._selected.includes(val)
                ? this._selected.filter((s) => s !== val)
                : [...this._selected, val];
        } else {
            this._selected = [val];
        }
        this.errorMessage = undefined;
        this.dispatchEvent(new FlowAttributeChangeEvent('value', this.value));
    }

    handleKey(event) {
        if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            this.handleClick(event);
        }
    }

    @api
    validate() {
        if (this.required && this._selected.length === 0) {
            this.errorMessage = this.multiSelect ? 'Select at least one option.' : 'Select an option.';
            return { isValid: false, errorMessage: this.errorMessage };
        }
        return { isValid: true };
    }
}