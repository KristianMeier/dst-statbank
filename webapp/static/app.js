/**
 * app.js - Frontend logik til DST Statistik Agent
 * 
 * Features:
 * - Streaming via Server-Sent Events (SSE)
 * - Live tool-kald visning med narrative beskeder
 * - Markdown rendering
 * - Samtalehukommelse (max 3 udvekslinger)
 */

const messagesContainer = document.getElementById('messages');
const chatForm = document.getElementById('chat-form');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');

// Generer unik session-ID for denne browser-session
const sessionId = 'session_' + Math.random().toString(36).substring(2, 15);

// Track tool calls for narrative context
let toolCallCount = 0;

// Configure marked for safe rendering
marked.setOptions({
    breaks: true,
    gfm: true
});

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
 * Generate a friendly, narrative message for a tool call
 */
function getToolNarrative(tool, input, callNumber) {
    switch (tool) {
        case 'soeg_tabeller':
            const soegeord = input.soegeord || '';
            // Vary the message based on whether it's the first search or a follow-up
            if (callNumber === 1) {
                return {
                    icon: '🔍',
                    message: `Søger efter tabeller om "${soegeord}"`,
                    detail: `i Danmarks Statistiks database`
                };
            } else {
                return {
                    icon: '🔍',
                    message: `Prøver at søge på "${soegeord}"`,
                    detail: `for at finde bedre match`
                };
            }
        
        case 'hent_tabel_info':
            const tabelId = input.tabel_id || '';
            return {
                icon: '📋',
                message: `Undersøger tabel ${tabelId}`,
                detail: `henter variable og gyldige værdier`
            };
        
        case 'hent_data':
            const dataTabeId = input.tabel_id || '';
            const hasFilters = input.variable && input.variable.length > 0;
            if (hasFilters) {
                // Try to make a nice summary of filters
                const filterSummary = input.variable.map(v => v.kode).join(', ');
                return {
                    icon: '📊',
                    message: `Henter data fra ${dataTabeId}`,
                    detail: `filtrerer på: ${filterSummary}`
                };
            }
            return {
                icon: '📊',
                message: `Henter seneste data fra ${dataTabeId}`,
                detail: `fra Danmarks Statistik API`
            };
        
        default:
            return {
                icon: '🔧',
                message: `${tool}`,
                detail: formatToolArgs(input)
            };
    }
}

/**
 * Create a tool call element with narrative styling
 */
function createToolCallElement(tool, input, callNumber) {
    const narrative = getToolNarrative(tool, input, callNumber);
    
    const toolDiv = document.createElement('div');
    toolDiv.className = 'tool-call';
    toolDiv.innerHTML = `
        <span class="tool-icon">${narrative.icon}</span>
        <div class="tool-content">
            <span class="tool-message">${narrative.message}</span>
            <span class="tool-detail">${narrative.detail}</span>
        </div>
    `;
    return toolDiv;
}

/**
 * Add a message to the chat
 */
function addMessage(content, type, options = {}) {
    const { toolCalls = [], iterations = null, isStreaming = false } = options;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    if (isStreaming) messageDiv.id = 'streaming-message';
    
    // Tool calls container (for assistant messages)
    if (type === 'assistant') {
        const toolsDiv = document.createElement('div');
        toolsDiv.className = 'tool-calls';
        if (isStreaming) toolsDiv.id = 'streaming-tools';
        
        toolCalls.forEach((tool, idx) => {
            toolsDiv.appendChild(createToolCallElement(tool.tool, tool.input, idx + 1));
        });
        
        if (toolCalls.length > 0 || isStreaming) {
            messageDiv.appendChild(toolsDiv);
        }
    }
    
    // Message content
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    if (type === 'assistant' && content) {
        contentDiv.innerHTML = renderMarkdown(content);
    } else {
        contentDiv.textContent = content || '';
    }
    
    if (isStreaming && !content) {
        contentDiv.innerHTML = '<span class="typing-indicator">Analyserer dit spørgsmål<span class="dots"><span>.</span><span>.</span><span>.</span></span></span>';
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
    
    let toolsDiv = document.getElementById('streaming-tools');
    
    if (!toolsDiv) {
        const streamingMsg = document.getElementById('streaming-message');
        if (streamingMsg) {
            toolsDiv = document.createElement('div');
            toolsDiv.className = 'tool-calls';
            toolsDiv.id = 'streaming-tools';
            streamingMsg.insertBefore(toolsDiv, streamingMsg.firstChild);
        }
    }
    
    if (toolsDiv) {
        const toolEl = createToolCallElement(tool, input, toolCallCount);
        toolEl.classList.add('tool-call-animate');
        toolsDiv.appendChild(toolEl);
        
        // Update the typing indicator to show we're working
        const typingIndicator = document.querySelector('.typing-indicator');
        if (typingIndicator) {
            typingIndicator.innerHTML = 'Arbejder<span class="dots"><span>.</span><span>.</span><span>.</span></span>';
        }
        
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
}

/**
 * Update the streaming message with final result
 */
function finalizeStreamingMessage(result) {
    const streamingMsg = document.getElementById('streaming-message');
    if (!streamingMsg) return;
    
    streamingMsg.removeAttribute('id');
    
    const contentDiv = streamingMsg.querySelector('.message-content');
    if (contentDiv && result.svar) {
        contentDiv.innerHTML = renderMarkdown(result.svar);
    }
    
    // Add meta info (iterations + tokens + cost)
    const metaDiv = document.createElement('div');
    metaDiv.className = 'message-meta';
    
    let metaText = `${result.iterationer} iteration${result.iterationer > 1 ? 'er' : ''}`;
    
    if (result.tokens) {
        metaText += ` · ${result.tokens.total.toLocaleString('da-DK')} tokens`;
    }
    
    if (result.pris_dkk !== undefined && result.pris_dkk !== null) {
        const prisFormatted = result.pris_dkk < 0.01 
            ? '< 0,01' 
            : result.pris_dkk.toLocaleString('da-DK', { minimumFractionDigits: 2, maximumFractionDigits: 4 });
        metaText += ` · ${prisFormatted} kr`;
    }
    
    metaDiv.textContent = metaText;
    streamingMsg.appendChild(metaDiv);
    
    // Clean up tools div id
    const toolsDiv = document.getElementById('streaming-tools');
    if (toolsDiv) toolsDiv.removeAttribute('id');
    
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

/**
 * Set button loading state
 */
function setLoading(isLoading) {
    messageInput.disabled = isLoading;
    sendBtn.disabled = isLoading;
    
    // Reset tool call counter when starting new query
    if (isLoading) {
        toolCallCount = 0;
    }
    
    const btnText = sendBtn.querySelector('.btn-text');
    const btnLoading = sendBtn.querySelector('.btn-loading');
    
    if (btnText && btnLoading) {
        btnText.style.display = isLoading ? 'none' : 'inline';
        btnLoading.style.display = isLoading ? 'inline-flex' : 'none';
    }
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
                reject(new Error('Forbindelse mistet'));
            }
        });
        
        eventSource.onerror = () => {
            eventSource.close();
            reject(new Error('Forbindelse mistet'));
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
    setLoading(true);
    
    // Show user message
    addMessage(message, 'user');
    messageInput.value = '';
    
    // Create streaming placeholder
    addMessage('', 'assistant', { isStreaming: true });
    
    try {
        // Use streaming endpoint
        const result = await sendMessageStreaming(message);
        
        // Update with final result
        finalizeStreamingMessage(result);
        
    } catch (error) {
        console.error('Fejl:', error);
        
        // Update streaming message with error
        const streamingMsg = document.getElementById('streaming-message');
        if (streamingMsg) {
            const contentDiv = streamingMsg.querySelector('.message-content');
            if (contentDiv) {
                // Determine error type for styling
                const isTimeout = error.message.toLowerCase().includes('timeout') || 
                                  error.message.toLowerCase().includes('forbindelse');
                const errorClass = isTimeout ? 'api-error api-error-timeout' : 'api-error';
                const icon = isTimeout ? '⏱️' : '⚠️';
                
                contentDiv.innerHTML = `
                    <div class="${errorClass}">
                        <span class="error-icon">${icon}</span>
                        <strong>Ups!</strong> ${error.message || 'Der opstod en fejl. Prøv igen.'}
                    </div>
                `;
            }
            streamingMsg.removeAttribute('id');
        }
    }
    
    // Re-enable input
    setLoading(false);
    messageInput.focus();
});

// Focus input on load
messageInput.focus();