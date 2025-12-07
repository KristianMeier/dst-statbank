/**
 * app.js - Hovedlogik til DST Statistik Agent
 * 
 * Features:
 * - Streaming via Server-Sent Events (SSE)
 * - Intelligent thought-stream: viser agentens tankeproces
 * - Markdown rendering
 * - Samtalehukommelse (max 3 udvekslinger)
 */

// DOM elements
const messagesContainer = document.getElementById('messages');
const chatForm = document.getElementById('chat-form');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');

// Session og state
const sessionId = 'session_' + Math.random().toString(36).substring(2, 15);
let lastSearchWord = null;  // Tracker sidste søgeord for nothing-found logik
let hasShownSearch = false; // Tracker om vi har vist en søgning

// Configure marked for safe rendering
marked.setOptions({
    breaks: true,
    gfm: true
});

/**
 * Initialize app
 */
async function init() {
    await loadconfig();
    messageInput.focus();
}

/**
 * Add a message to the chat
 */
function addMessage(content, type, options = {}) {
    const { isStreaming = false } = options;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    if (isStreaming) messageDiv.id = 'streaming-message';
    
    // Thought container (for tool steps)
    const thoughtContainer = document.createElement('div');
    thoughtContainer.className = 'thought-container';
    messageDiv.appendChild(thoughtContainer);
    
    // Message content
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    if (type === 'assistant' && content) {
        contentDiv.innerHTML = renderMarkdown(content);
    } else {
        contentDiv.textContent = content || '';
    }
    
    if (isStreaming && !content) {
        // Tilføj kun standalone spinner - ikke "Tænker" tekst
        // "Tænker" vises kun hvis der kommer et soeg_tabeller tool call
        const spinnerDiv = document.createElement('div');
        spinnerDiv.className = 'standalone-spinner';
        spinnerDiv.id = 'active-spinner';
        spinnerDiv.innerHTML = '<span class="spinner-circle"></span>';
        messageDiv.appendChild(spinnerDiv);
        
        // Skjul content div indtil vi har indhold
        contentDiv.style.display = 'none';
    }
    
    messageDiv.appendChild(contentDiv);
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    return messageDiv;
}

/**
 * Add a thought step to the streaming message
 * @param {string} type - 'thinker', 'search', 'found', 'loading', 'nothing'
 */
function addThoughtStep(text, isAnimating = false, type = 'search') {
    const streamingMsg = document.getElementById('streaming-message');
    if (!streamingMsg) return null;
    
    const thoughtContainer = streamingMsg.querySelector('.thought-container');
    if (!thoughtContainer) return null;
    
    const thoughtDiv = createThoughtElement(text, isAnimating, type);
    thoughtContainer.appendChild(thoughtDiv);
    
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    return thoughtDiv;
}

/**
 * Stop thinker animation - ikke længere nødvendig med standalone spinner
 */
function stopThinkerAnimation() {
    // Spinner er nu separat - denne funktion er kun for bagudkompatibilitet
}

/**
 * Handle tool call - viser intelligent thought stream
 */
function handleToolCall(tool, input) {
    const streamingMsg = document.getElementById('streaming-message');
    if (!streamingMsg) return;
    
    // Stop thinker animation ved første tool call
    stopThinkerAnimation();
    
    if (tool === 'soeg_tabeller') {
        const soegeord = input.soegeord || '';
        
        // Vis "Tænker" første gang vi søger (nu ved vi at agenten faktisk søger)
        if (!hasShownSearch) {
            const thinkerText = config?.messages?.thinker || 'Tænker...';
            addThoughtStep(thinkerText, false, 'thinker');
        }
        
        // Hvis vi havde et tidligere søgeord, vis "nothing-found" for det
        if (lastSearchWord !== null) {
            // Hent besked - kan være string eller array
            let nothingFoundTemplate = config?.messages?.['nothing-found'] || '"{soegeord}" gav mig ikke noget';
            
            // Hvis det er et array, vælg en tilfældig
            if (Array.isArray(nothingFoundTemplate)) {
                nothingFoundTemplate = nothingFoundTemplate[Math.floor(Math.random() * nothingFoundTemplate.length)];
            }
            
            const nothingFoundText = formatMessage(nothingFoundTemplate, { soegeord: lastSearchWord });
            addThoughtStep(nothingFoundText, false, 'nothing');
        }
        
        // Vis det nye søgeord
        const searchText = formatMessage(
            config?.messages?.['search-word'] || 'Søger efter "{soegeord}"',
            { soegeord }
        );
        addThoughtStep(searchText, true, 'search');
        
        // Gem dette søgeord til næste gang
        lastSearchWord = soegeord;
        hasShownSearch = true;
        
    } else if (tool === 'hent_tabel_info') {
        // hent_tabel_info: Marker sidste step som done
        const thoughtContainer = streamingMsg.querySelector('.thought-container');
        const lastThought = thoughtContainer?.querySelector('.thought-step:last-child');
        if (lastThought) {
            lastThought.classList.add('thought-step-done');
        }
        
        // hent_tabel_info viser ingenting mere - vi venter på hent_data
        
    } else if (tool === 'hent_data') {
        const tabelId = input.tabel_id || '';
        
        // Ryd "nothing-found" state - vi fandt noget!
        lastSearchWord = null;
        
        // Marker sidste step som done
        const thoughtContainer = streamingMsg.querySelector('.thought-container');
        const lastThought = thoughtContainer?.querySelector('.thought-step:last-child');
        if (lastThought) {
            lastThought.classList.add('thought-step-done');
        }
        
        // Vis found-table
        const foundText = formatMessage(
            config?.messages?.['found-table'] || 'Fandt tabellen {tabel_id}',
            { tabel_id: tabelId }
        );
        addThoughtStep(foundText, false, 'found');
        
        // Vis getting-data med animation
        const gettingText = formatMessage(
            config?.messages?.['getting-data'] || 'Henter data fra {tabel_id}',
            { tabel_id: tabelId }
        );
        addThoughtStep(gettingText, true, 'loading');
    }
}

/**
 * Update the streaming message with final result
 */
function finalizeStreamingMessage(result) {
    const streamingMsg = document.getElementById('streaming-message');
    if (!streamingMsg) return;
    
    streamingMsg.removeAttribute('id');
    
    // Fjern standalone spinner
    const spinner = streamingMsg.querySelector('.standalone-spinner');
    if (spinner) spinner.remove();
    
    // Marker alle steps som done
    const allSteps = streamingMsg.querySelectorAll('.thought-step');
    allSteps.forEach(step => step.classList.add('thought-step-done'));
    
    // Reset søgeord state
    lastSearchWord = null;
    hasShownSearch = false;
    
    const contentDiv = streamingMsg.querySelector('.message-content');
    if (contentDiv && result.svar) {
        contentDiv.style.display = '';  // Vis content div igen
        contentDiv.innerHTML = renderMarkdown(result.svar);
    }
    
    // Add meta info
    const metaDiv = document.createElement('div');
    metaDiv.className = 'message-meta';
    metaDiv.textContent = formatMetaText(result);
    streamingMsg.appendChild(metaDiv);
    
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

/**
 * Send message using SSE streaming
 */
async function sendMessageStreaming(message) {
    // Reset state
    lastSearchWord = null;
    hasShownSearch = false;
    
    return new Promise((resolve, reject) => {
        const encodedMessage = encodeURIComponent(message);
        const eventSource = new EventSource(`/chat/stream?message=${encodedMessage}&session_id=${sessionId}`);
        
        eventSource.addEventListener('tool_call', (e) => {
            const data = JSON.parse(e.data);
            handleToolCall(data.tool, data.input);
        });
        
        eventSource.addEventListener('result', (e) => {
            const result = JSON.parse(e.data);
            eventSource.close();
            resolve(result);
        });
        
        eventSource.addEventListener('error', (e) => {
            eventSource.close();
            if (e.data) {
                const error = JSON.parse(e.data);
                reject(new Error(error.message));
            } else {
                reject(new Error(config?.messages?.['api-no-answer'] || 'Forbindelse mistet'));
            }
        });
        
        eventSource.onerror = () => {
            eventSource.close();
            reject(new Error(config?.messages?.['api-no-answer'] || 'Forbindelse mistet'));
        };
    });
}

/**
 * Handle form submit
 */
chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const message = messageInput.value.trim();
    if (!message) return;
    
    // Disable input
    setLoading(true, messageInput, sendBtn);
    
    // Show user message
    addMessage(message, 'user');
    messageInput.value = '';
    
    // Gem til historik (fire-and-forget)
    if (typeof saveToHistory === 'function') {
        saveToHistory(sessionId, message);
    }
    
    // Create streaming placeholder
    addMessage('', 'assistant', { isStreaming: true });
    
    try {
        const result = await sendMessageStreaming(message);
        finalizeStreamingMessage(result);
        
    } catch (error) {
        console.error('Fejl:', error);
        
        const streamingMsg = document.getElementById('streaming-message');
        if (streamingMsg) {
            const contentDiv = streamingMsg.querySelector('.message-content');
            if (contentDiv) {
                const errorText = config?.messages?.['api-no-answer'] || 'Der opstod en fejl. Prøv igen.';
                contentDiv.innerHTML = `<div class="api-error"><span class="error-icon">⏱️</span> ${errorText}</div>`;
            }
            streamingMsg.removeAttribute('id');
        }
    }
    
    setLoading(false, messageInput, sendBtn);
    messageInput.focus();
});

// Start app
init();
