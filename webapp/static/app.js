/**
 * app.js - Frontend logik til DST Statistik Agent
 */

const messagesContainer = document.getElementById('messages');
const chatForm = document.getElementById('chat-form');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');

/**
 * Tilføj besked til chat
 */
function addMessage(content, type, toolCalls = null, iterations = null) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    
    // Vis tool-kald hvis det er et assistant-svar
    if (type === 'assistant' && toolCalls && toolCalls.length > 0) {
        const toolsDiv = document.createElement('div');
        toolsDiv.className = 'tool-calls';
        
        toolCalls.forEach(tool => {
            const toolDiv = document.createElement('div');
            toolDiv.className = 'tool-call';
            
            // Formatér argumenter
            let argsStr = '';
            if (tool.input) {
                const args = Object.entries(tool.input)
                    .map(([k, v]) => `${k}: ${JSON.stringify(v)}`)
                    .join(', ');
                argsStr = `(${args})`;
            }
            
            toolDiv.innerHTML = `
                <span class="tool-name">🔧 ${tool.tool}</span>
                <span class="tool-args">${argsStr}</span>
            `;
            toolsDiv.appendChild(toolDiv);
        });
        
        messageDiv.appendChild(toolsDiv);
    }
    
    // Selve beskeden
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = content;
    messageDiv.appendChild(contentDiv);
    
    // Vis antal iterationer
    if (type === 'assistant' && iterations) {
        const iterDiv = document.createElement('div');
        iterDiv.className = 'iterations';
        iterDiv.textContent = `${iterations} iteration${iterations > 1 ? 'er' : ''}`;
        messageDiv.appendChild(iterDiv);
    }
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

/**
 * Vis "tænker..." indikator
 */
function showThinking() {
    const thinkingDiv = document.createElement('div');
    thinkingDiv.id = 'thinking';
    thinkingDiv.className = 'thinking';
    thinkingDiv.innerHTML = `
        <span>Agent tænker</span>
        <div class="dots">
            <div class="dot"></div>
            <div class="dot"></div>
            <div class="dot"></div>
        </div>
    `;
    messagesContainer.appendChild(thinkingDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

/**
 * Fjern "tænker..." indikator
 */
function hideThinking() {
    const thinking = document.getElementById('thinking');
    if (thinking) {
        thinking.remove();
    }
}

/**
 * Send besked til backend
 */
async function sendMessage(message) {
    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: message })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('Fejl ved afsendelse:', error);
        throw error;
    }
}

/**
 * Håndtér formular-submit
 */
chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const message = messageInput.value.trim();
    if (!message) return;
    
    // Deaktiver input mens vi venter
    messageInput.disabled = true;
    sendBtn.disabled = true;
    
    // Vis brugerens besked
    addMessage(message, 'user');
    messageInput.value = '';
    
    // Vis "tænker..."
    showThinking();
    
    try {
        // Send til backend
        const result = await sendMessage(message);
        
        // Fjern "tænker..."
        hideThinking();
        
        // Vis svar med tool-kald
        addMessage(result.svar, 'assistant', result.tool_kald, result.iterationer);
        
    } catch (error) {
        hideThinking();
        addMessage('Beklager, der opstod en fejl. Prøv igen.', 'assistant');
    }
    
    // Genaktiver input
    messageInput.disabled = false;
    sendBtn.disabled = false;
    messageInput.focus();
});

// Fokuser på input ved load
messageInput.focus();
