/**
 * history.js - Håndtering af søgehistorik
 * 
 * Gemmer brugerens søgninger til history.json via API
 */

const HISTORY_API = '/api/history';

/**
 * Gem en søgning til historikken
 * @param {string} sessionId - Session ID
 * @param {string} query - Brugerens spørgsmål
 */
async function saveToHistory(sessionId, query) {
    try {
        const response = await fetch(HISTORY_API, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: sessionId,
                query: query
            })
        });
        
        if (!response.ok) {
            console.warn('Kunne ikke gemme til historik:', response.status);
        }
    } catch (error) {
        console.warn('Fejl ved gemning til historik:', error);
    }
}

/**
 * Hent hele historikken
 * @returns {Promise<Object>} Historik-data
 */
async function getHistory() {
    try {
        const response = await fetch('/static/history.json');
        return await response.json();
    } catch (error) {
        console.error('Fejl ved hentning af historik:', error);
        return { sessions: [] };
    }
}
