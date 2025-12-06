/**
 * ui.js - UI helpers til DST Statistik Agent
 */

// i18n tekster (loaded async)
let i18n = null;

/**
 * Load i18n tekster
 */
async function loadI18n() {
    if (i18n) return i18n;
    const response = await fetch('/static/i18n.json');
    i18n = await response.json();
    return i18n;
}

/**
 * Render markdown to HTML safely
 */
function renderMarkdown(text) {
    return marked.parse(text);
}

/**
 * Format tool arguments for display (fallback)
 */
function formatToolArgs(input) {
    if (!input) return '';
    
    const parts = [];
    for (const [key, value] of Object.entries(input)) {
        let displayValue = value;
        if (typeof value === 'string') {
            displayValue = `"${value}"`;
        } else if (Array.isArray(value)) {
            displayValue = JSON.stringify(value).substring(0, 50);
            if (JSON.stringify(value).length > 50) displayValue += '...';
        } else if (typeof value === 'object') {
            displayValue = JSON.stringify(value).substring(0, 50);
            if (JSON.stringify(value).length > 50) displayValue += '...';
        }
        parts.push(`${key}: ${displayValue}`);
    }
    return parts.join(', ');
}

/**
 * Replace placeholders in message template
 */
function formatMessage(template, data) {
    return template.replace(/\{(\w+)\}/g, (match, key) => {
        return data[key] !== undefined ? data[key] : match;
    });
}

/**
 * Generate narrative for a tool call
 */
function getToolNarrative(tool, input) {
    const template = i18n?.tools?.[tool] || i18n?.tools?.default || tool;
    
    // Build data object for placeholders
    const data = { tool, ...input };
    
    // Handle kolonner for hent_data
    if (tool === 'hent_data' && input.variable && Array.isArray(input.variable)) {
        data.kolonner = input.variable.map(v => v.kode).join(', ');
    }
    
    return formatMessage(template, data);
}

/**
 * Create a thought step element
 */
function createThoughtElement(text, isAnimating = false) {
    const div = document.createElement('div');
    div.className = 'thought-step' + (isAnimating ? '' : ' thought-step-animate');
    
    if (isAnimating) {
        div.innerHTML = `<span class="thought-text">${text}<span class="dots"><span>.</span><span>.</span><span>.</span></span></span>`;
    } else {
        div.innerHTML = `<span class="thought-text">${text}</span>`;
    }
    
    return div;
}

/**
 * Set button loading state
 */
function setLoading(isLoading, messageInput, sendBtn) {
    messageInput.disabled = isLoading;
    sendBtn.disabled = isLoading;
    
    const btnText = sendBtn.querySelector('.btn-text');
    const btnLoading = sendBtn.querySelector('.btn-loading');
    
    if (btnText && btnLoading) {
        btnText.style.display = isLoading ? 'none' : 'inline';
        btnLoading.style.display = isLoading ? 'inline-flex' : 'none';
    }
}

/**
 * Format meta text (iterations, tokens, price)
 */
function formatMetaText(result) {
    const iterLabel = result.iterationer > 1 
        ? i18n?.meta?.iterations || 'iterationer'
        : i18n?.meta?.iteration || 'iteration';
    
    let metaText = `${result.iterationer} ${iterLabel}`;
    
    if (result.tokens) {
        metaText += ` · ${result.tokens.total.toLocaleString('da-DK')} tokens`;
    }
    
    if (result.pris_dkk !== undefined && result.pris_dkk !== null) {
        const prisFormatted = result.pris_dkk < 0.01 
            ? '< 0,01' 
            : result.pris_dkk.toLocaleString('da-DK', { minimumFractionDigits: 2, maximumFractionDigits: 4 });
        metaText += ` · ${prisFormatted} kr`;
    }
    
    return metaText;
}
