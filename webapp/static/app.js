/**
 * app.js - Hovedlogik til DST Statistik Agent
 * 
 * Features:
 * - Streaming via Server-Sent Events (SSE)
 * - Live tool-kald visning med narrative beskeder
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
let toolCallCount = 0;

// Configure marked for safe rendering
marked.setOptions({
    breaks: true,
    gfm: true
});

/**
 * Initialize app
 */
async function init() {
    await loadI18n();
    messageInput.focus();
}

/**
 * Add a message to the chat
 */
function addMessage(content, type, options = {}) {
    const { iterations = null, isStreaming = false } = options;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    if (isStreaming) messageDiv.id = 'streaming-message';
    
    // Message content
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    if (type === 'assistant' && content) {
        contentDiv.innerHTML = renderMarkdown(content);
    } else {
        contentDiv.textContent = content || '';
    }
    
    if (isStreaming && !content) {
        // Tilføj "Tænker" som permanent thought element
        const thinkingText = i18n?.thinking?.initial || 'Tænker over passende søgeord';
        const thinkingDiv = createThoughtElement(thinkingText, true);
        thinkingDiv.id = 'thinking-step';
        messageDiv.appendChild(thinkingDiv);
    }
    
    messageDiv.appendChild(contentDiv);
    
    // Iterations badge
    if (iterations) {
        const iterDiv = document.createElement('div');
        iterDiv.className = 'iterations';
        iterDiv.textContent = `${iterations} iteration${iterations > 1 ? 'er' : ''}`;
        messageDiv.appendChild(iterDiv);
    }
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    return messageDiv;
}

/**
 * Add a tool call to the streaming message
 */
function addStreamingToolCall(tool, input) {
    toolCallCount++;
    
    const streamingMsg = document.getElementById('streaming-message');
    if (!streamingMsg) return;
    
    // Stop tænke-animationen og marker som færdig
    const thinkingStep = document.getElementById('thinking-step');
    if (thinkingStep) {
        thinkingStep.removeAttribute('id');
        const doneText = i18n?.thinking?.done || 'Tænker over passende søgeord ✓';
        thinkingStep.querySelector('.thought-text').innerHTML = doneText;
    }
    
    // Find content div (vi indsætter før den)
    const contentDiv = streamingMsg.querySelector('.message-content');
    
    // Opret thought-step for dette tool-kald
    const message = getToolNarrative(tool, input);
    const thoughtDiv = createThoughtElement(message, false);
    
    // Indsæt før content div
    streamingMsg.insertBefore(thoughtDiv, contentDiv);
    
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

/**
 * Update the streaming message with final result
 */
function finalizeStreamingMessage(result) {
    const streamingMsg = document.getElementById('streaming-message');
    if (!streamingMsg) return;
    
    streamingMsg.removeAttribute('id');
    
    // Marker sidste thought-step som færdig
    const thinkingStep = document.getElementById('thinking-step');
    if (thinkingStep) {
        thinkingStep.removeAttribute('id');
        const doneText = i18n?.thinking?.done || 'Tænker over passende søgeord ✓';
        thinkingStep.querySelector('.thought-text').innerHTML = doneText;
    }
    
    const contentDiv = streamingMsg.querySelector('.message-content');
    if (contentDiv && result.svar) {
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
    return new Promise((resolve, reject) => {
        const encodedMessage = encodeURIComponent(message);
        const eventSource = new EventSource(`/chat/stream?message=${encodedMessage}&session_id=${sessionId}`);
        
        eventSource.addEventListener('tool_call', (e) => {
            const data = JSON.parse(e.data);
            addStreamingToolCall(data.tool, data.input);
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
                reject(new Error(i18n?.errors?.timeout || 'Forbindelse mistet'));
            }
        });
        
        eventSource.onerror = () => {
            eventSource.close();
            reject(new Error(i18n?.errors?.timeout || 'Forbindelse mistet'));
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
    toolCallCount = 0;
    
    // Show user message
    addMessage(message, 'user');
    messageInput.value = '';
    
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
                const isTimeout = error.message.toLowerCase().includes('timeout') || 
                                  error.message.toLowerCase().includes('forbindelse');
                const errorClass = isTimeout ? 'api-error api-error-timeout' : 'api-error';
                const icon = isTimeout ? '⏱️' : '⚠️';
                const prefix = i18n?.errors?.prefix || 'Ups!';
                const fallback = i18n?.errors?.generic || 'Der opstod en fejl. Prøv igen.';
                
                contentDiv.innerHTML = `
                    <div class="${errorClass}">
                        <span class="error-icon">${icon}</span>
                        <strong>${prefix}</strong> ${error.message || fallback}
                    </div>
                `;
            }
            streamingMsg.removeAttribute('id');
        }
    }
    
    setLoading(false, messageInput, sendBtn);
    messageInput.focus();
});

// Start app
init();
