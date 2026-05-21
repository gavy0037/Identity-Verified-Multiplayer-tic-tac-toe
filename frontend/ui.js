const UI = {
    init: function() {
        // Only initialize once
        if (document.getElementById('custom-ui-styles')) return;

        const style = document.createElement('style');
        style.id = 'custom-ui-styles';
        style.innerHTML = `
            .custom-modal-overlay {
                position: fixed; top: 0; left: 0; right: 0; bottom: 0;
                background: rgba(0,0,0,0.8);
                display: flex; align-items: center; justify-content: center;
                z-index: 10000;
                font-family: monospace;
            }
            .custom-modal-box {
                background: #1a2332; color: #e6f1ff;
                padding: 24px; border-radius: 8px;
                min-width: 300px; max-width: 80%;
                text-align: center;
                box-shadow: 0 8px 32px rgba(102, 178, 255, 0.3);
                border: 2px solid #66b2ff;
            }
            .custom-modal-text {
                margin-bottom: 24px; font-size: 1.2rem; line-height: 1.5;
                color: #e6f1ff;
            }
            .custom-modal-buttons {
                display: flex; justify-content: center; gap: 16px;
            }
            .custom-btn {
                padding: 10px 24px; cursor: pointer;
                background: #2a3a50; color: #fff;
                border: 1px solid #3b4d61; border-radius: 4px;
                font-family: monospace; font-size: 1.1rem;
                transition: all 0.2s;
            }
            .custom-btn:hover { background: #3b4d61; }
            .custom-btn.primary { background: rgba(255, 215, 0, 0.1); border-color: #ffd700; color: #ffd700; font-weight: bold; }
            .custom-btn.primary:hover { background: #ffd700; color: #000; }
            .custom-btn.danger { background: rgba(255, 102, 102, 0.1); border-color: #ff6666; color: #ff6666; }
            .custom-btn.danger:hover { background: #ff6666; color: #111; }
        `;
        document.head.appendChild(style);
    },

    _showModal: function(text, type, resolve) {
        // REMOVE ANY EXISTING MODALS BEFORE SHOWING A NEW ONE SO THEY DON'T STACK
        const existingModals = document.querySelectorAll('.custom-modal-overlay');
        existingModals.forEach(modal => {
            if (modal.parentNode) {
                modal.parentNode.removeChild(modal);
            }
        });

        const overlay = document.createElement('div');
        overlay.className = 'custom-modal-overlay';
        
        const box = document.createElement('div');
        box.className = 'custom-modal-box';
        
        const textEl = document.createElement('div');
        textEl.className = 'custom-modal-text';
        textEl.innerText = text;
        
        const btnContainer = document.createElement('div');
        btnContainer.className = 'custom-modal-buttons';
        
        if (type === 'alert') {
            const btn = document.createElement('button');
            btn.className = 'custom-btn primary';
            btn.innerText = 'OK';
            btn.onclick = () => { document.body.removeChild(overlay); resolve(true); };
            btnContainer.appendChild(btn);
        } else if (type === 'confirm') {
            const btnYes = document.createElement('button');
            btnYes.className = 'custom-btn primary';
            btnYes.innerText = 'Accept';
            btnYes.onclick = () => { document.body.removeChild(overlay); resolve(true); };
            
            const btnNo = document.createElement('button');
            btnNo.className = 'custom-btn danger';
            btnNo.innerText = 'Decline';
            btnNo.onclick = () => { document.body.removeChild(overlay); resolve(false); };
            
            btnContainer.appendChild(btnYes);
            btnContainer.appendChild(btnNo);
        }
        
        box.appendChild(textEl);
        box.appendChild(btnContainer);
        overlay.appendChild(box);
        document.body.appendChild(overlay);
    },

    alert: function(text) {
        return new Promise(resolve => this._showModal(text, 'alert', resolve));
    },

    confirm: function(text) {
        return new Promise(resolve => this._showModal(text, 'confirm', resolve));
    },

    toast: function(text, timeoutMs = 3000) {
        return new Promise(resolve => {
            const overlay = document.createElement('div');
            overlay.className = 'custom-modal-overlay';
            
            const box = document.createElement('div');
            box.className = 'custom-modal-box';
            
            const textEl = document.createElement('div');
            textEl.className = 'custom-modal-text';
            textEl.innerText = text;
            textEl.style.marginBottom = '0'; // No buttons below
            
            box.appendChild(textEl);
            overlay.appendChild(box);
            document.body.appendChild(overlay);

            setTimeout(() => {
                if (document.body.contains(overlay)) {
                    document.body.removeChild(overlay);
                }
                resolve(true); 
            }, timeoutMs);
        });
    }
};

// Auto-initialize when file is included
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => UI.init());
} else {
    UI.init();
}
