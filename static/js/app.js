// ── Pixelab App – Main JavaScript ──────────────────────────────────────────
const API = '';  // same origin

// ── State ────────────────────────────────────────────────────────────────────
const state = {
    imageId: null,
    originalImageId: null,
    history: [],
    historyIndex: -1,
    currentPreview: null,
    selectedFilter: null,
    selectedColor: '#FFFFFF',
    selectedPos: { x: 0.3, y: 0.45 },
    selectedFormat: 'png',
    captionStyle: 'creative',
    shadow: false,
    stroke: false,
    user: null, // { name, email, avatar }
};

// ── Filters data (loaded from API) ───────────────────────────────────────────
let allFilters = [];

// ── DOM refs ─────────────────────────────────────────────────────────────────
const uploadScreen = document.getElementById('upload-screen');
const editorScreen = document.getElementById('editor-screen');
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const editorCanvas = document.getElementById('editor-canvas');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingText = document.getElementById('loading-text');
const imageInfo = document.getElementById('image-info');
const toastContainer = document.getElementById('toast-container');
const loginModal = document.getElementById('login-modal');
const btnSignin = document.getElementById('btn-signin');
const userProfile = document.getElementById('user-profile');
const userDropdown = document.getElementById('user-dropdown');
const btnLogout = document.getElementById('btn-logout');
const userAvatar = document.getElementById('user-avatar');
const btnPricingNav = document.getElementById('btn-pricing-nav');
const pricingSection = document.getElementById('pricing-section');

// ── Toast ─────────────────────────────────────────────────────────────────────
function toast(msg, type = 'info') {
    const icons = { success: '✅', error: '❌', info: '✦' };
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.innerHTML = `<span>${icons[type]}</span><span>${msg}</span>`;
    toastContainer.appendChild(el);
    setTimeout(() => el.remove(), 3100);
}

// ── Loading ───────────────────────────────────────────────────────────────────
function setLoading(active, text = 'Processing…') {
    loadingOverlay.classList.toggle('active', active);
    loadingText.textContent = text;
}

// ── History ───────────────────────────────────────────────────────────────────
function pushHistory(imageId, preview) {
    // Truncate forward history
    state.history = state.history.slice(0, state.historyIndex + 1);
    state.history.push({ imageId, preview });
    state.historyIndex = state.history.length - 1;
    updateHistoryButtons();
}

function updateHistoryButtons() {
    document.getElementById('undo-btn').disabled = state.historyIndex <= 0;
    document.getElementById('redo-btn').disabled = state.historyIndex >= state.history.length - 1;
}

function applyHistoryState(index) {
    const entry = state.history[index];
    state.imageId = entry.imageId;
    state.currentPreview = entry.preview;
    editorCanvas.src = entry.preview;
}

document.getElementById('undo-btn').addEventListener('click', () => {
    if (state.historyIndex > 0) {
        state.historyIndex--;
        applyHistoryState(state.historyIndex);
        updateHistoryButtons();
    }
});

document.getElementById('redo-btn').addEventListener('click', () => {
    if (state.historyIndex < state.history.length - 1) {
        state.historyIndex++;
        applyHistoryState(state.historyIndex);
        updateHistoryButtons();
    }
});

document.getElementById('reset-btn').addEventListener('click', () => {
    if (state.originalImageId) {
        state.imageId = state.originalImageId;
        const orig = state.history[0];
        editorCanvas.src = orig.preview;
        state.currentPreview = orig.preview;
        state.history = [orig];
        state.historyIndex = 0;
        updateHistoryButtons();
        toast('Reset to original', 'info');
    }
});

// ── Upload ────────────────────────────────────────────────────────────────────
document.getElementById('btn-upload-trigger').addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', e => {
    if (e.target.files[0]) uploadFile(e.target.files[0]);
});

uploadZone.addEventListener('dragover', e => {
    e.preventDefault();
    uploadZone.classList.add('drag-over');
});
uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
uploadZone.addEventListener('drop', e => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('image/')) uploadFile(file);
    else toast('Please drop an image file', 'error');
});

async function uploadFile(file) {
    setLoading(true, 'Uploading image…');
    try {
        const formData = new FormData();
        formData.append('file', file);
        const res = await fetch(`${API}/api/upload`, { method: 'POST', body: formData });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();

        state.imageId = data.image_id;
        state.originalImageId = data.image_id;
        state.currentPreview = data.preview;
        state.history = [];
        state.historyIndex = -1;
        pushHistory(data.image_id, data.preview);

        editorCanvas.src = data.preview;
        imageInfo.textContent = `${data.width} × ${data.height}px`;

        // Switch screens
        uploadScreen.style.display = 'none';
        editorScreen.classList.add('active');
        document.getElementById('btn-undo').style.display = '';
        document.getElementById('btn-new').style.display = '';

        // Load filters
        loadFilters();
        toast('Image loaded! Start editing ✨', 'success');
    } catch (err) {
        toast(`Upload failed: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
}

// ── New image button ──────────────────────────────────────────────────────────
document.getElementById('btn-new').addEventListener('click', () => {
    editorScreen.classList.remove('active');
    uploadScreen.style.display = '';
    document.getElementById('btn-undo').style.display = 'none';
    document.getElementById('btn-new').style.display = 'none';
    fileInput.value = '';
    state.imageId = null;
    closeAllSheets();
});

// ── Bottom Sheet management ───────────────────────────────────────────────────
const sheets = {
    'text-panel': document.getElementById('text-panel'),
    'filters-panel': document.getElementById('filters-panel'),
    'ai-panel': document.getElementById('ai-panel'),
    'export-panel': document.getElementById('export-panel'),
};
const backdrop = document.getElementById('sheet-backdrop');

function openSheet(id) {
    closeAllSheets();
    sheets[id]?.classList.add('open');
    backdrop.classList.add('active');
    if (id === 'export-panel') updateExportPreview();
}

function closeAllSheets() {
    Object.values(sheets).forEach(s => s.classList.remove('open'));
    backdrop.classList.remove('active');
}

backdrop.addEventListener('click', closeAllSheets);
document.getElementById('close-text').addEventListener('click', closeAllSheets);
document.getElementById('close-filters').addEventListener('click', closeAllSheets);
document.getElementById('close-ai').addEventListener('click', closeAllSheets);
document.getElementById('close-export').addEventListener('click', closeAllSheets);

// ── Tab navigation ────────────────────────────────────────────────────────────
document.querySelectorAll('.tool-tab').forEach(tab => {
    tab.addEventListener('click', () => {
        const panelId = tab.dataset.panel;
        const isAlreadyOpen = sheets[panelId]?.classList.contains('open');

        document.querySelectorAll('.tool-tab').forEach(t => t.classList.remove('active'));
        tab.classList.add('active');

        if (isAlreadyOpen) {
            closeAllSheets();
        } else {
            openSheet(panelId);
        }
    });
});

// ── Text Panel ────────────────────────────────────────────────────────────────
// Range sliders
function bindRange(inputId, displayId, suffix = '') {
    const input = document.getElementById(inputId);
    const display = document.getElementById(displayId);
    input.addEventListener('input', () => {
        display.textContent = input.value + suffix;
    });
}
bindRange('text-size', 'text-size-val');
bindRange('text-opacity', 'text-opacity-val', '%');
bindRange('text-rotation', 'text-rotation-val', '°');
bindRange('stroke-width', 'stroke-width-val');

// Color swatches
document.querySelectorAll('.color-swatch').forEach(swatch => {
    swatch.addEventListener('click', () => {
        document.querySelectorAll('.color-swatch').forEach(s => s.classList.remove('active'));
        swatch.classList.add('active');
        state.selectedColor = swatch.dataset.color;
        document.getElementById('text-color-custom').value = state.selectedColor;
    });
});

document.getElementById('text-color-custom').addEventListener('input', e => {
    state.selectedColor = e.target.value;
    document.querySelectorAll('.color-swatch').forEach(s => s.classList.remove('active'));
});

// Position buttons
document.querySelectorAll('[data-pos]').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('[data-pos]').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const [x, y] = btn.dataset.pos.split(',').map(Number);
        state.selectedPos = { x, y };
    });
});

// Style toggles
document.getElementById('toggle-shadow').addEventListener('click', function () {
    state.shadow = !state.shadow;
    this.classList.toggle('active', state.shadow);
});
document.getElementById('toggle-stroke').addEventListener('click', function () {
    state.stroke = !state.stroke;
    this.classList.toggle('active', state.stroke);
});

// Apply text
document.getElementById('apply-text-btn').addEventListener('click', async () => {
    const text = document.getElementById('text-content').value.trim();
    if (!text) { toast('Please enter some text', 'error'); return; }
    if (!state.imageId) { toast('No image loaded', 'error'); return; }

    setLoading(true, 'Adding text…');
    try {
        const res = await fetch(`${API}/api/text/add`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                image_id: state.imageId,
                text,
                x: state.selectedPos.x,
                y: state.selectedPos.y,
                font_size: parseInt(document.getElementById('text-size').value),
                color: state.selectedColor,
                opacity: parseInt(document.getElementById('text-opacity').value) / 100,
                rotation: parseFloat(document.getElementById('text-rotation').value),
                stroke_width: parseInt(document.getElementById('stroke-width').value),
                stroke_color: '#000000',
                shadow: state.shadow,
            }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();
        state.imageId = data.image_id;
        state.currentPreview = data.preview;
        editorCanvas.src = data.preview;
        pushHistory(data.image_id, data.preview);
        toast('Text added! ✍️', 'success');
        closeAllSheets();
    } catch (err) {
        toast(`Error: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
});

// ── Filters Panel ─────────────────────────────────────────────────────────────
async function loadFilters() {
    try {
        const res = await fetch(`${API}/api/filters/list`);
        const data = await res.json();
        allFilters = data.filters;
        renderFilters('All');
    } catch (e) {
        console.error('Failed to load filters', e);
    }
}

function renderFilters(category) {
    const grid = document.getElementById('filters-grid');
    const filtered = category === 'All' ? allFilters : allFilters.filter(f => f.category === category);
    grid.innerHTML = filtered.map(f => `
    <div class="filter-card ${state.selectedFilter === f.id ? 'active' : ''}" data-filter="${f.id}">
      <span class="filter-icon">${f.icon}</span>
      <span class="filter-name">${f.name}</span>
    </div>
  `).join('');

    grid.querySelectorAll('.filter-card').forEach(card => {
        card.addEventListener('click', () => {
            grid.querySelectorAll('.filter-card').forEach(c => c.classList.remove('active'));
            card.classList.add('active');
            state.selectedFilter = card.dataset.filter;
        });
    });
}

// Category buttons
document.getElementById('filter-categories').addEventListener('click', e => {
    const btn = e.target.closest('.cat-btn');
    if (!btn) return;
    document.querySelectorAll('.cat-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    renderFilters(btn.dataset.cat);
});

// Intensity slider
const filterIntensity = document.getElementById('filter-intensity');
filterIntensity.addEventListener('input', () => {
    document.getElementById('filter-intensity-val').textContent = filterIntensity.value + '%';
});

// Apply filter
document.getElementById('apply-filter-btn').addEventListener('click', async () => {
    if (!state.selectedFilter) { toast('Select a filter first', 'error'); return; }
    if (!state.imageId) { toast('No image loaded', 'error'); return; }

    setLoading(true, `Applying ${state.selectedFilter}…`);
    try {
        const res = await fetch(`${API}/api/filter/apply`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                image_id: state.imageId,
                filter_name: state.selectedFilter,
                intensity: parseInt(filterIntensity.value) / 100,
            }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();
        state.imageId = data.image_id;
        state.currentPreview = data.preview;
        editorCanvas.src = data.preview;
        pushHistory(data.image_id, data.preview);
        toast(`Filter applied! 🎨`, 'success');
        closeAllSheets();
    } catch (err) {
        toast(`Error: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
});

// ── AI Panel ──────────────────────────────────────────────────────────────────

// Analyze image
document.getElementById('btn-analyze').addEventListener('click', async () => {
    if (!state.imageId) { toast('No image loaded', 'error'); return; }
    setLoading(true, 'Gemini is analyzing your image…');
    try {
        const res = await fetch(`${API}/api/ai/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image_id: state.imageId }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();

        document.getElementById('analysis-result').style.display = 'block';
        document.getElementById('ai-description').textContent = data.description || 'No description available';

        // Render suggested filters
        const filtersEl = document.getElementById('ai-filters');
        filtersEl.innerHTML = (data.recommended_filters || []).map(f => `
      <button class="toggle-btn" onclick="quickApplyFilter('${f}')">${f}</button>
    `).join('');

        // Render text suggestions
        const textsEl = document.getElementById('ai-texts');
        textsEl.innerHTML = (data.text_suggestions || []).map(t => `
      <div style="display:flex;align-items:center;justify-content:space-between;background:var(--bg-secondary);border-radius:8px;padding:10px 12px;gap:8px">
        <span style="font-size:14px;color:var(--text-primary);flex:1">"${t}"</span>
        <button onclick="useTextSuggestion('${t.replace(/'/g, "\\'")}')" style="padding:6px 12px;background:var(--accent);border:none;border-radius:6px;color:white;font-size:11px;font-weight:700;cursor:pointer;white-space:nowrap">Use →</button>
      </div>
    `).join('');

        toast('Analysis complete! 🤖', 'success');
    } catch (err) {
        toast(`Gemini error: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
});

// Caption style selection
document.getElementById('caption-style-row').addEventListener('click', e => {
    const btn = e.target.closest('[data-style]');
    if (!btn) return;
    document.querySelectorAll('#caption-style-row [data-style]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    state.captionStyle = btn.dataset.style;
});

// Generate caption
document.getElementById('btn-caption').addEventListener('click', async () => {
    if (!state.imageId) { toast('No image loaded', 'error'); return; }
    setLoading(true, 'Generating caption with Gemini…');
    try {
        const res = await fetch(`${API}/api/ai/caption`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image_id: state.imageId, style: state.captionStyle }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();
        document.getElementById('caption-result').style.display = 'block';
        document.getElementById('caption-text').textContent = data.caption;
        toast('Caption generated! ✨', 'success');
    } catch (err) {
        toast(`Gemini error: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
});

// Use caption as text
document.getElementById('use-caption-btn').addEventListener('click', () => {
    const caption = document.getElementById('caption-text').textContent;
    document.getElementById('text-content').value = caption;
    openSheet('text-panel');
    toast('Caption ready to add!', 'info');
});

// Remove background
document.getElementById('btn-remove-bg').addEventListener('click', async () => {
    if (!state.imageId) { toast('No image loaded', 'error'); return; }
    setLoading(true, 'Removing background…');
    try {
        const res = await fetch(`${API}/api/ai/remove-background`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image_id: state.imageId }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();
        state.imageId = data.image_id;
        state.currentPreview = data.preview;
        editorCanvas.src = data.preview;
        pushHistory(data.image_id, data.preview);
        toast('Background removed! ✂️', 'success');
    } catch (err) {
        toast(`Error: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
});

// Detect text
document.getElementById('btn-detect-text').addEventListener('click', async () => {
    if (!state.imageId) { toast('No image loaded', 'error'); return; }
    setLoading(true, 'Detecting text in image…');
    try {
        const res = await fetch(`${API}/api/ai/detect-text`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image_id: state.imageId }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();
        if (data.regions.length === 0) {
            toast('No text detected in image', 'info');
        } else {
            toast(`Found ${data.regions.length} text region(s)! 🔤`, 'success');
        }
    } catch (err) {
        toast(`Error: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
});

// Mood-based filter suggestion
document.getElementById('btn-mood').addEventListener('click', async () => {
    const mood = document.getElementById('mood-input').value.trim();
    if (!mood) { toast('Enter a mood or style', 'error'); return; }
    setLoading(true, 'Asking Gemini for filter suggestions…');
    try {
        const res = await fetch(`${API}/api/ai/suggest-filters`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mood }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();
        document.getElementById('mood-result').style.display = 'block';
        document.getElementById('mood-filters').innerHTML = (data.filters || []).map(f => `
      <button class="toggle-btn" onclick="quickApplyFilter('${f}')">${f}</button>
    `).join('');
        toast('Filter suggestions ready! 🎨', 'success');
    } catch (err) {
        toast(`Gemini error: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
});

document.getElementById('mood-input').addEventListener('keydown', e => {
    if (e.key === 'Enter') document.getElementById('btn-mood').click();
});

// ── Quick apply filter (from AI suggestions) ──────────────────────────────────
window.quickApplyFilter = async function (filterName) {
    if (!state.imageId) { toast('No image loaded', 'error'); return; }
    setLoading(true, `Applying ${filterName}…`);
    try {
        const res = await fetch(`${API}/api/filter/apply`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image_id: state.imageId, filter_name: filterName, intensity: 0.8 }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();
        state.imageId = data.image_id;
        state.currentPreview = data.preview;
        editorCanvas.src = data.preview;
        pushHistory(data.image_id, data.preview);
        toast(`${filterName} applied! 🎨`, 'success');
    } catch (err) {
        toast(`Error: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
};

// ── Use text suggestion ───────────────────────────────────────────────────────
window.useTextSuggestion = function (text) {
    document.getElementById('text-content').value = text;
    openSheet('text-panel');
    toast('Text ready to add!', 'info');
};

// ── Export Panel ──────────────────────────────────────────────────────────────
function updateExportPreview() {
    if (state.currentPreview) {
        document.getElementById('export-preview-img').src = state.currentPreview;
    }
}

document.querySelectorAll('.format-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.format-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        state.selectedFormat = btn.dataset.fmt;
    });
});

document.getElementById('btn-download').addEventListener('click', async () => {
    if (!state.imageId) { toast('No image loaded', 'error'); return; }
    setLoading(true, 'Preparing download…');
    try {
        const res = await fetch(`${API}/api/download/${state.imageId}?format=${state.selectedFormat}`);
        if (!res.ok) throw new Error(await res.text());
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `pixelab_edit.${state.selectedFormat}`;
        a.click();
        URL.revokeObjectURL(url);
        toast('Downloaded! 🎉', 'success');
    } catch (err) {
        toast(`Download failed: ${err.message}`, 'error');
    } finally {
        setLoading(false);
    }
});

// ── Info button ───────────────────────────────────────────────────────────────
document.getElementById('btn-info').addEventListener('click', () => {
    toast('Pixelab v1.0 – Powered by Gemini AI ✦', 'info');
});

if (btnPricingNav) {
    btnPricingNav.addEventListener('click', () => {
        if (pricingSection) {
            pricingSection.scrollIntoView({ behavior: 'smooth' });
        }
    });
}

// ── Auth Logic ────────────────────────────────────────────────────────────────
function updateAuthUI() {
    if (state.user) {
        btnSignin.style.display = 'none';
        userProfile.style.display = 'flex';
        userName.textContent = state.user.name;
        userAvatar.textContent = state.user.name.split(' ').map(n => n[0]).join('').toUpperCase();
    } else {
        btnSignin.style.display = 'block';
        userProfile.style.display = 'none';
    }
}

btnSignin.addEventListener('click', () => {
    loginModal.classList.add('open');
});

document.getElementById('close-login').addEventListener('click', () => {
    loginModal.classList.remove('open');
});

// Mock "Send Code"
document.getElementById('btn-send-code').addEventListener('click', function () {
    const email = document.getElementById('login-email').value;
    if (!email) { toast('Enter email first', 'error'); return; }

    this.disabled = true;
    this.textContent = 'Sending...';

    setTimeout(() => {
        this.textContent = 'Code Sent!';
        toast(`DEMO: Verification code is 123456 (simulated for ${email})`, 'success');
        setTimeout(() => {
            this.disabled = false;
            this.textContent = 'Resend Code';
        }, 10000);
    }, 1000);
});

async function mockLogin(email, name) {
    setLoading(true, 'Signing in…');
    // Simulate delay
    await new Promise(r => setTimeout(r, 1200));

    state.user = { name, email };
    localStorage.setItem('pixelab_user', JSON.stringify(state.user));

    updateAuthUI();
    loginModal.classList.remove('open');
    toast(`Welcome back, ${name}!`, 'success');
    setLoading(false);
}

document.getElementById('btn-email-login').addEventListener('click', () => {
    const email = document.getElementById('login-email').value;
    const code = document.getElementById('login-code').value;

    if (!email) { toast('Please enter an email', 'error'); return; }
    if (!code) { toast('Please enter verification code', 'error'); return; }

    if (code === '123456') {
        mockLogin(email, email.split('@')[0]);
    } else {
        toast('Invalid verification code. Try 123456', 'error');
    }
});

document.getElementById('btn-google-login').addEventListener('click', () => {
    mockLogin('padmavathikora1@gmail.com', 'padmavathi');
});

userProfile.addEventListener('click', (e) => {
    e.stopPropagation();
    userDropdown.classList.toggle('open');
});

btnLogout.addEventListener('click', () => {
    state.user = null;
    localStorage.removeItem('pixelab_user');
    updateAuthUI();
    userDropdown.classList.remove('open');
    toast('Signed out successfully', 'info');
});

// Close dropdown when clicking outside
window.addEventListener('click', () => {
    userDropdown.classList.remove('open');
});

// Init Auth
const savedUser = localStorage.getItem('pixelab_user');
if (savedUser) {
    state.user = JSON.parse(savedUser);
    updateAuthUI();
}

// Register Service Worker for PWA
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/static/sw.js')
            .then(reg => console.log('SW Registered', reg))
            .catch(err => console.log('SW Registration failed', err));
    });
}
