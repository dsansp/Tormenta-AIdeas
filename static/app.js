// Tormenta AIdeas - Frontend JavaScript
// Sistema Multi-Modelo con Juicio y Debate
// Adaptado para agents_judegement.py

// Estado global
const state = {
    mode: 'simple', // 'simple' o 'judgement'
    allModels: [], // Todos los modelos disponibles (Ollama + OpenRouter)
    participants: [], // Modelos participantes (con info completa: {provider, model, name})
    isLoading: false
};

// Inicialización
document.addEventListener('DOMContentLoaded', () => {
    initializeTabs();
    initializeModelSelectors();
    initializeButtons();
    loadAllModels();
});

// ============================================================================
// TABS
// ============================================================================

function initializeTabs() {
    const tabs = document.querySelectorAll('.tab');
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            // Cambiar tab activo
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            // Cambiar modo
            state.mode = tab.dataset.mode;
            
            // Mostrar configuración correspondiente
            document.querySelectorAll('.config-panel').forEach(p => p.classList.remove('active'));
            const panelId = state.mode === 'simple' ? 'simple-config' : 'judgement-config';
            document.getElementById(panelId).classList.add('active');
            
            // Actualizar botón de envío
            updateSendButton();
        });
    });
}

// ============================================================================
// SELECTORES DE MODELOS
// ============================================================================

function initializeModelSelectors() {
    // Botón añadir participante
    document.getElementById('add-participant').addEventListener('click', () => {
        addParticipantSelector();
    });
}

async function loadAllModels() {
    try {
        // Cargar todos los modelos disponibles (Ollama + OpenRouter)
        const res = await fetch('/api/models');
        const data = await res.json();
        
        if (data.success && data.models) {
            state.allModels = data.models;
            console.log('Modelos cargados:', state.allModels.length);
            
            // Actualizar selector simple
            populateModelSelect(document.getElementById('simple-model'));
            
            // Actualizar selector de juez
            populateModelSelect(document.getElementById('judge-model'), true);
            
            // Cargar configuración por defecto para el modo juicio
            loadDefaultJudgementConfig();
        } else {
            console.error('Error cargando modelos:', data.error);
            showNotification('Error cargando modelos. Verifica la conexión con el servidor.', 'error');
        }
    } catch (error) {
        console.error('Error cargando modelos:', error);
        showNotification('Error de conexión con el servidor', 'error');
    }
}

async function loadDefaultJudgementConfig() {
    try {
        const res = await fetch('/api/default-config');
        const data = await res.json();
        
        if (data.success) {
            // Cargar participantes por defecto
            if (data.participants && data.participants.length > 0) {
                // Limpiar participantes existentes
                state.participants = [];
                document.getElementById('participants-list').innerHTML = '';
                
                // Añadir cada participante
                data.participants.forEach(p => {
                    addParticipantSelector(p);
                });
            }
            
            // Cargar juez por defecto
            if (data.judge) {
                const judgeSelect = document.getElementById('judge-model');
                const judgeValue = `${data.judge.provider}|${data.judge.model}|${data.judge.name}`;
                judgeSelect.value = judgeValue;
            }
        }
    } catch (error) {
        console.error('Error cargando configuración por defecto:', error);
    }
}

function populateModelSelect(selectElement, includeEmpty = false) {
    selectElement.innerHTML = '';
    
    if (includeEmpty) {
        const emptyOption = document.createElement('option');
        emptyOption.value = '';
        emptyOption.textContent = 'Sin juez (consenso automático)';
        selectElement.appendChild(emptyOption);
    }
    
    // Agrupar modelos por proveedor
    const modelsByProvider = {};
    state.allModels.forEach(model => {
        const provider = model.provider || 'unknown';
        if (!modelsByProvider[provider]) {
            modelsByProvider[provider] = [];
        }
        modelsByProvider[provider].push(model);
    });
    
    // Crear optgroups por proveedor
    for (const [provider, models] of Object.entries(modelsByProvider)) {
        const optgroup = document.createElement('optgroup');
        optgroup.label = provider.toUpperCase();
        
        models.forEach(model => {
            const option = document.createElement('option');
            // Usar formato: provider|model|name
            option.value = `${model.provider}|${model.id}|${model.name}`;
            option.textContent = model.name;
            optgroup.appendChild(option);
        });
        
        selectElement.appendChild(optgroup);
    }
}

function addParticipantSelector(selectedModel = null) {
    const participantsList = document.getElementById('participants-list');
    const index = state.participants.length;
    
    const participantDiv = document.createElement('div');
    participantDiv.className = 'participant-selector';
    participantDiv.dataset.index = index;
    
    participantDiv.innerHTML = `
        <div class="participant-header">
            <span>Participante ${index + 1}</span>
            <button class="remove-btn" onclick="removeParticipant(${index})">✕</button>
        </div>
        <div class="model-selector">
            <select class="participant-model" data-index="${index}">
                <option value="">Selecciona un modelo</option>
            </select>
        </div>
    `;
    
    participantsList.appendChild(participantDiv);
    
    // Poblar select de modelos
    const modelSelect = participantDiv.querySelector('.participant-model');
    populateModelSelect(modelSelect);
    
    // Si hay modelo seleccionado, aplicarlo
    if (selectedModel) {
        const modelValue = `${selectedModel.provider}|${selectedModel.model}|${selectedModel.name}`;
        modelSelect.value = modelValue;
        state.participants.push(selectedModel);
    } else {
        state.participants.push(null);
    }
    
    return participantDiv;
}

function removeParticipant(index) {
    const participantsList = document.getElementById('participants-list');
    const participantDiv = participantsList.querySelector(`[data-index="${index}"]`);
    if (participantDiv) {
        participantDiv.remove();
        state.participants.splice(index, 1);
        // Reindexar
        reindexParticipants();
    }
}

function reindexParticipants() {
    const selectors = document.querySelectorAll('.participant-selector');
    state.participants = [];
    selectors.forEach((sel, i) => {
        sel.dataset.index = i;
        sel.querySelector('.participant-header span').textContent = `Participante ${i + 1}`;
        sel.querySelector('.participant-model').dataset.index = i;
        
        const modelSelect = sel.querySelector('.participant-model');
        if (modelSelect.value) {
            const parts = modelSelect.value.split('|');
            state.participants.push({
                provider: parts[0],
                model: parts[1],
                name: parts[2]
            });
        } else {
            state.participants.push(null);
        }
    });
}

// ============================================================================
// BOTONES
// ============================================================================

function initializeButtons() {
    const sendBtn = document.getElementById('send-btn');
    sendBtn.addEventListener('click', handleSend);
}

function updateSendButton() {
    const btnText = document.getElementById('btn-text');
    if (state.mode === 'simple') {
        btnText.textContent = 'Enviar';
    } else {
        btnText.textContent = 'Ejecutar Juicio';
    }
}

async function handleSend() {
    if (state.isLoading) return;
    
    const prompt = document.getElementById('prompt-input').value.trim();
    if (!prompt) {
        showNotification('Por favor, escribe una pregunta', 'warning');
        return;
    }
    
    if (state.mode === 'simple') {
        await handleSimpleChat(prompt);
    } else {
        await handleJudgement(prompt);
    }
}

// ============================================================================
// CHAT SIMPLE
// ============================================================================

async function handleSimpleChat(prompt) {
    const modelSelect = document.getElementById('simple-model');
    const selectedValue = modelSelect.value;
    
    if (!selectedValue) {
        showNotification('Por favor, selecciona un modelo', 'warning');
        return;
    }
    
    // Parsear el modelo seleccionado
    const parts = selectedValue.split('|');
    const selectedModel = {
        provider: parts[0],
        model: parts[1],
        name: parts[2]
    };
    
    setLoading(true);
    clearResults();
    
    try {
        // Mostrar sección de resultados
        const resultsSection = document.getElementById('results-section');
        resultsSection.classList.remove('hidden');
        
        const resultsContent = resultsSection.querySelector('.results-content');
        resultsContent.innerHTML = '';
        
        const responseDiv = document.createElement('div');
        responseDiv.className = 'response-card';
        responseDiv.innerHTML = `
            <div class="response-header">
                <span class="model-name">${selectedModel.name}</span>
                <span class="provider-badge">${selectedModel.provider}</span>
            </div>
            <div class="response-content streaming"></div>
        `;
        resultsContent.appendChild(responseDiv);
        
        const contentDiv = responseDiv.querySelector('.response-content');
        
        // Por ahora, usar el endpoint de juicio con un solo modelo
        const response = await fetch('/api/run-judgement', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question: prompt,
                participant_models: [selectedModel],
                judge_model: null,
                max_debate_rounds: 0
            })
        });
        
        const data = await response.json();
        
        if (data.success && data.result) {
            // Mostrar la respuesta del primer participante
            const firstResponse = data.result.initial_responses?.[selectedModel.name];
            if (firstResponse) {
                contentDiv.innerHTML = formatMarkdown(firstResponse);
            } else {
                contentDiv.innerHTML = formatMarkdown(data.result.consensus || 'Sin respuesta');
            }
            contentDiv.classList.remove('streaming');
            contentDiv.classList.add('complete');
        } else {
            contentDiv.innerHTML = `<span class="error">Error: ${data.error || 'Error desconocido'}</span>`;
        }
        
    } catch (error) {
        console.error('Error en chat simple:', error);
        showNotification('Error: ' + error.message, 'error');
    } finally {
        setLoading(false);
    }
}

// ============================================================================
// JUDGEMENT SYSTEM - Adaptado para agents_judegement.py
// ============================================================================

async function handleJudgement(prompt) {
    // Recopilar participantes
    const participants = collectParticipants();
    if (participants.length < 2) {
        showNotification('Por favor, añade al menos 2 participantes', 'warning');
        return;
    }
    
    // Recopilar juez (opcional)
    const judgeSelect = document.getElementById('judge-model');
    const judgeValue = judgeSelect.value;
    let judgeModel = null;
    
    if (judgeValue) {
        const parts = judgeValue.split('|');
        judgeModel = {
            provider: parts[0],
            model: parts[1],
            name: parts[2]
        };
    }
    
    // Obtener rondas de debate
    const debateRounds = parseInt(document.getElementById('debate-rounds')?.value || '2');
    
    setLoading(true);
    clearResults();
    
    // Mostrar sección de progreso
    showProgressSection();
    
    try {
        const response = await fetch('/api/run-judgement-stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question: prompt,
                participant_models: participants,
                judge_model: judgeModel,
                max_debate_rounds: debateRounds
            })
        });
        
        // Manejar streaming SSE
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));
                        handleStreamEvent(data);
                    } catch (e) {
                        console.error('Error parsing event:', e);
                    }
                }
            }
        }
        
    } catch (error) {
        console.error('Error en judgement:', error);
        showError('Error: ' + error.message);
    } finally {
        setLoading(false);
    }
}

function handleStreamEvent(data) {
    switch (data.type) {
        case 'start':
            updateProgress('Iniciando proceso de juicio...', 'start');
            break;
            
        case 'phase':
            handlePhaseChange(data);
            break;
            
        case 'initial_response':
            handleInitialResponse(data);
            break;
            
        case 'judge_evaluation':
            handleJudgeEvaluation(data);
            break;
            
        case 'debate_response':
            handleDebateResponse(data);
            break;
            
        case 'round_evaluation':
            handleRoundEvaluation(data);
            break;
            
        case 'consensus':
            handleConsensus(data);
            break;
            
        case 'complete':
            handleComplete(data);
            break;
            
        case 'error':
            handleError(data);
            break;
            
        default:
            console.log('Evento desconocido:', data);
    }
}

function handlePhaseChange(data) {
    const phaseMessages = {
        'initial_responses': '📝 Obteniendo respuestas iniciales...',
        'judge_evaluation': '⚖️ El juez está evaluando...',
        'debate_round': `🔄 Ronda de debate ${data.round}/${data.total_rounds}...`,
        'consensus': '🏆 Generando consenso final...'
    };
    
    const message = phaseMessages[data.phase] || data.message || 'Procesando...';
    updateProgress(message, data.phase);
}

function handleInitialResponse(data) {
    const container = getOrCreateResponsesContainer();
    
    // Crear tarjeta para este modelo
    const cardDiv = document.createElement('div');
    cardDiv.className = 'response-card';
    cardDiv.dataset.modelName = data.model;
    cardDiv.innerHTML = `
        <div class="response-header">
            <span class="model-name">${data.model}</span>
        </div>
        <div class="response-content">${formatMarkdown(data.response)}</div>
    `;
    
    container.appendChild(cardDiv);
}

function handleJudgeEvaluation(data) {
    const container = getOrCreateJudgeContainer();
    
    container.innerHTML = `
        <h4>⚖️ Evaluación del Juez</h4>
        <div class="judge-content">${formatMarkdown(data.evaluation)}</div>
    `;
    container.classList.remove('hidden');
}

function handleDebateResponse(data) {
    const container = getOrCreateDebateContainer(data.round);
    
    // Crear tarjeta para este modelo en esta ronda
    const cardDiv = document.createElement('div');
    cardDiv.className = 'response-card';
    cardDiv.dataset.modelName = data.model;
    cardDiv.innerHTML = `
        <div class="response-header">
            <span class="model-name">${data.model}</span>
            <span class="round-badge">Ronda ${data.round}</span>
        </div>
        <div class="response-content">${formatMarkdown(data.response)}</div>
    `;
    
    container.appendChild(cardDiv);
}

function handleRoundEvaluation(data) {
    const container = getOrCreateDebateContainer(data.round);
    
    const evalDiv = document.createElement('div');
    evalDiv.className = 'round-evaluation';
    evalDiv.innerHTML = `
        <h5>⚖️ Evaluación Ronda ${data.round}</h5>
        <div class="evaluation-content">${formatMarkdown(data.evaluation)}</div>
    `;
    
    container.appendChild(evalDiv);
}

function handleConsensus(data) {
    const container = getOrCreateConsensusContainer();
    
    container.innerHTML = `
        <h3>🏆 Consenso Final</h3>
        <div class="consensus-content">${formatMarkdown(data.consensus)}</div>
    `;
    container.classList.remove('hidden');
    
    // Scroll al consenso
    container.scrollIntoView({ behavior: 'smooth' });
}

function handleComplete(data) {
    updateProgress('✅ Proceso completado', 'complete');
    
    // Si hay reporte, mostrarlo
    if (data.report) {
        showReport(data.report);
    }
}

function handleError(data) {
    showError(data.message || 'Error desconocido');
}

// ============================================================================
// FUNCIONES DE UI PARA JUDGEMENT
// ============================================================================

function showProgressSection() {
    const resultsSection = document.getElementById('results-section');
    resultsSection.classList.remove('hidden');
    
    const resultsContent = resultsSection.querySelector('.results-content');
    resultsContent.innerHTML = '';
    
    const progressDiv = document.createElement('div');
    progressDiv.id = 'progress-section';
    progressDiv.className = 'progress-section';
    progressDiv.innerHTML = `
        <div class="progress-spinner"></div>
        <p class="progress-message">Iniciando...</p>
    `;
    
    resultsContent.appendChild(progressDiv);
}

function updateProgress(message, phase) {
    const progressMessage = document.querySelector('.progress-message');
    if (progressMessage) {
        progressMessage.textContent = message;
    }
}

function getOrCreateResponsesContainer() {
    let container = document.getElementById('initial-responses');
    if (!container) {
        const resultsContent = document.querySelector('.results-content');
        
        container = document.createElement('div');
        container.id = 'initial-responses';
        container.className = 'responses-section';
        container.innerHTML = '<h3>📝 Respuestas Iniciales</h3>';
        
        resultsContent.appendChild(container);
    }
    return container;
}

function getOrCreateJudgeContainer() {
    let container = document.getElementById('judge-section');
    if (!container) {
        const resultsContent = document.querySelector('.results-content');
        
        container = document.createElement('div');
        container.id = 'judge-section';
        container.className = 'judge-section hidden';
        
        resultsContent.appendChild(container);
    }
    return container;
}

function getOrCreateDebateContainer(round) {
    let container = document.getElementById(`debate-round-${round}`);
    if (!container) {
        const resultsContent = document.querySelector('.results-content');
        
        container = document.createElement('div');
        container.id = `debate-round-${round}`;
        container.className = 'debate-section';
        container.innerHTML = `<h3>🔄 Ronda de Debate ${round}</h3>`;
        
        resultsContent.appendChild(container);
    }
    return container;
}

function getOrCreateConsensusContainer() {
    let container = document.getElementById('consensus-section');
    if (!container) {
        const resultsContent = document.querySelector('.results-content');
        
        container = document.createElement('div');
        container.id = 'consensus-section';
        container.className = 'consensus-section hidden';
        
        resultsContent.appendChild(container);
    }
    return container;
}

function showReport(report) {
    const container = getOrCreateConsensusContainer();
    
    const reportDiv = document.createElement('div');
    reportDiv.className = 'report-section';
    reportDiv.innerHTML = `
        <details>
            <summary>📄 Ver reporte completo</summary>
            <div class="report-content"><pre>${escapeHtml(report)}</pre></div>
        </details>
    `;
    
    container.appendChild(reportDiv);
}

function showError(message) {
    const resultsContent = document.querySelector('.results-content');
    if (!resultsContent) {
        const resultsSection = document.getElementById('results-section');
        resultsSection.classList.remove('hidden');
    }
    
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-card';
    errorDiv.innerHTML = `<h4>❌ Error</h4><p>${message}</p>`;
    
    document.querySelector('.results-content').appendChild(errorDiv);
}

// ============================================================================
// COLECCIÓN DE DATOS
// ============================================================================

function collectParticipants() {
    const participants = [];
    const participantSelectors = document.querySelectorAll('.participant-selector');
    
    participantSelectors.forEach(selector => {
        const modelSelect = selector.querySelector('.participant-model');
        const value = modelSelect.value;
        
        if (value) {
            const parts = value.split('|');
            participants.push({
                provider: parts[0],
                model: parts[1],
                name: parts[2]
            });
        }
    });
    
    return participants;
}

// ============================================================================
// UTILIDADES
// ============================================================================

function clearResults() {
    const resultsSection = document.getElementById('results-section');
    resultsSection.classList.add('hidden');
    
    // Limpiar contenido previo
    const resultsContent = resultsSection.querySelector('.results-content');
    if (resultsContent) {
        resultsContent.innerHTML = '';
    }
}

function setLoading(loading) {
    state.isLoading = loading;
    const sendBtn = document.getElementById('send-btn');
    const btnText = document.getElementById('btn-text');
    const btnLoading = document.getElementById('btn-loading');
    
    if (loading) {
        sendBtn.disabled = true;
        btnText.classList.add('hidden');
        btnLoading.classList.remove('hidden');
    } else {
        sendBtn.disabled = false;
        btnText.classList.remove('hidden');
        btnLoading.classList.add('hidden');
    }
}

function scrollToBottom(element) {
    element.scrollTop = element.scrollHeight;
}

function formatMarkdown(text) {
    if (!text) return '';
    
    // Simple formateo de markdown
    return text
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/`(.+?)`/g, '<code>$1</code>')
        .replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code class="language-$1">$2</code></pre>')
        .replace(/^### (.+)$/gm, '<h3>$1</h3>')
        .replace(/^## (.+)$/gm, '<h2>$1</h2>')
        .replace(/^# (.+)$/gm, '<h1>$1</h1>')
        .replace(/^- (.+)$/gm, '<li>$1</li>')
        .replace(/\n/g, '<br>');
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showNotification(message, type = 'info') {
    // Crear notificación temporal
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.classList.add('show');
    }, 10);
    
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}