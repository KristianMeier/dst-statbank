/**
 * ui.js - UI helpers til DST Statistik Agent
 */

// config tekster (loaded async)
let config = null;

/**
 * Load config tekster
 */
async function loadconfig() {
    if (config) return config;
    const response = await fetch('/static/config.json');
    config = await response.json();
    return config;
}

/**
 * Render markdown to HTML safely
 */
function renderMarkdown(text) {
    return marked.parse(text);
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
 * Create a thought step element
 * Supports markdown in text (bold, links, etc.)
 * @param {string} text - The text to display
 * @param {boolean} isAnimating - Whether to show animation (spinner)
 * @param {string} type - Type of thought: 'thinker', 'search', 'found', 'loading', 'nothing'
 */
function createThoughtElement(text, isAnimating = false, type = 'search') {
    const div = document.createElement('div');
    div.className = 'thought-step thought-' + type + (isAnimating ? '' : ' thought-step-done');
    
    // Parse markdown inline (for bold, links, etc.)
    const parsedText = marked.parseInline(text);
    div.innerHTML = `<span class="thought-text">${parsedText}</span>`;
    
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
        ? config?.meta?.iterations || 'iterationer'
        : config?.meta?.iteration || 'iteration';
    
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
