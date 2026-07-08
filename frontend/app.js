// app.js - FIFA 2026 ArenaAssist Logic

let currentView = 'fan';
let isAccessibilityModeActive = false;
let userEcoScore = 0;

let kickoffTimeSeconds = 8100; // 2h 15m remaining
let syncCountdownSeconds = 5;

// On page load initialization
window.addEventListener('DOMContentLoaded', () => {
    // Perform initial stadium status query
    pollStadiumStatus();
    
    // Start dynamic clock loops (every 1 second)
    setInterval(() => {
        // 1. Kickoff countdown update
        if (kickoffTimeSeconds > 0) {
            kickoffTimeSeconds--;
        }
        updateKickoffDisplay();

        // 2. Telemetry polling countdown update
        if (syncCountdownSeconds > 0) {
            syncCountdownSeconds--;
        } else {
            pollStadiumStatus();
            syncCountdownSeconds = 5;
        }
        const syncLabel = document.getElementById('sync-countdown');
        if (syncLabel) {
            syncLabel.innerText = syncCountdownSeconds;
        }
    }, 1000);

    // Initial path settings on the SVG map
    updateMapPathVisibility();
});

// Format and render remaining kickoff time
function updateKickoffDisplay() {
    const hours = Math.floor(kickoffTimeSeconds / 3600);
    const minutes = Math.floor((kickoffTimeSeconds % 3600) / 60);
    const seconds = kickoffTimeSeconds % 60;
    
    const formatted = [
        hours.toString().padStart(2, '0'),
        minutes.toString().padStart(2, '0'),
        seconds.toString().padStart(2, '0')
    ].join(':');

    const kickoffLabel = document.getElementById('metric-transit');
    if (kickoffLabel) {
        kickoffLabel.innerText = formatted;
    }
}

// View Navigation Handler
function switchView(viewName) {
    currentView = viewName;
    
    const fanBtn = document.getElementById('btn-fan-view');
    const staffBtn = document.getElementById('btn-staff-view');
    const fanPanel = document.getElementById('panel-fan-view');
    const staffPanel = document.getElementById('panel-staff-view');
    
    if (viewName === 'fan') {
        fanBtn.classList.add('active');
        staffBtn.classList.remove('active');
        fanPanel.style.display = 'block';
        staffPanel.style.display = 'none';
    } else {
        fanBtn.classList.remove('active');
        staffBtn.classList.add('active');
        fanPanel.style.display = 'none';
        staffPanel.style.display = 'block';
    }
    
    updateMapPathVisibility();
}

// Accessibility toggles helper
function toggleAccessibilitySetting(type) {
    if (type === 'large-text') {
        document.body.classList.toggle('large-text');
    } else if (type === 'high-contrast') {
        document.body.classList.toggle('high-contrast');
        isAccessibilityModeActive = document.body.classList.contains('high-contrast');
        
        // Synchronize switches and update layout displays
        const toggleHC = document.getElementById('toggle-high-contrast');
        toggleHC.checked = isAccessibilityModeActive;
        
        updateMapPathVisibility();
        
        // Notify user about setting state
        speakVoice("Accessibility mode updated.");
    }
}

// Speak text using browser Web Speech API
function speakVoice(text) {
    const isVoiceOn = document.getElementById('toggle-voice-assist').checked;
    if (isVoiceOn && 'speechSynthesis' in window) {
        // Strip markdown formatting simple regex
        const cleanText = text.replace(/[*#`_\-•]/g, '');
        const utterance = new SpeechSynthesisUtterance(cleanText);
        utterance.rate = 1.0;
        window.speechSynthesis.speak(utterance);
    }
}

// Update stadium Map pathing visibility based on current configuration
function updateMapPathVisibility() {
    const generalPath = document.getElementById('path-general');
    const accessPath = document.getElementById('path-accessibility');
    const internalRamp = document.getElementById('path-internal-ramp');
    
    if (isAccessibilityModeActive) {
        // High contrast/wheelchair active: Show accessibility paths, hide general ones
        generalPath.style.display = 'none';
        accessPath.style.display = 'block';
        internalRamp.style.display = 'block';
    } else {
        // Default mode: Show regular entry flow path
        generalPath.style.display = 'block';
        accessPath.style.display = 'none';
        internalRamp.style.display = 'none';
    }
}

// Inspect specific Gate status in bottom layout panel
function inspectGate(gateName) {
    const gateTitle = document.getElementById('inspected-gate-title');
    const gateDetails = document.getElementById('inspected-gate-details');
    
    // Fetch current statuses
    fetch('/api/stadium/status')
        .then(res => res.json())
        .then(data => {
            const gate = data.gates[gateName];
            if (gate) {
                gateTitle.innerText = `${gateName} (${gate.status})`;
                gateDetails.innerHTML = `
                    <strong>Queue Time:</strong> ${gate.wait_time} minutes<br>
                    <strong>Flow Rate:</strong> ${gate.flow_rate} fans/min<br>
                    <strong>Recommended:</strong> ${gate.wait_time > 20 ? 'Congested. Proceed to alternative gates.' : 'Open and streaming normal traffic.'}
                `;
                
                // If fan portal is active, also recommend actions
                if (currentView === 'fan' && gate.wait_time > 20) {
                    appendMessage('assistant', `⚠️ Note: ${gateName} is currently congested with a wait time of ${gate.wait_time} minutes. I suggest using Gate D if you are arriving now.`, 'fan-messages');
                }
            }
        })
        .catch(err => console.error("Error inspecting gate status:", err));
}

// Update live dashboard widgets and SVG maps
function pollStadiumStatus() {
    fetch('/api/stadium/status')
        .then(res => res.json())
        .then(data => {
            // Update metric texts
            document.getElementById('metric-occupancy').innerText = `${data.stadium_occupancy_percent}%`;
            document.getElementById('metric-wait-time').innerText = `${data.avg_wait_minutes} min`;
            document.getElementById('metric-eco').innerText = `${data.sustainability_points} pts`;
            
            // Adjust card warning background color if kickoff is close (less than 30 mins)
            const kickoffCard = document.getElementById('card-transit-delay');
            if (kickoffTimeSeconds < 1800) {
                kickoffCard.classList.remove('gold');
                kickoffCard.classList.add('danger');
            } else {
                kickoffCard.classList.remove('danger');
                kickoffCard.classList.add('gold');
            }
            
            // Dynamically style SVG gates based on congestion levels
            for (const [gateName, gateData] of Object.entries(data.gates)) {
                const gateElement = document.querySelector(`#svg-gate-${gateName.replace(' ', '-')}`);
                if (gateElement) {
                    const outerCircle = gateElement.querySelector('circle:first-child');
                    const pulseCircle = gateElement.querySelector('.gate-pulse');
                    
                    if (gateName === 'Gate B') {
                        // Always keep B labeled cyan (Priority accessibility)
                        outerCircle.setAttribute('stroke', 'var(--accent-cyan)');
                        outerCircle.setAttribute('fill', 'rgba(6, 182, 212, 0.2)');
                        pulseCircle.setAttribute('stroke', 'var(--accent-cyan)');
                    } else if (gateData.wait_time > 22) {
                        // High congestion: Red
                        outerCircle.setAttribute('stroke', 'var(--accent-danger)');
                        outerCircle.setAttribute('fill', 'rgba(239, 68, 68, 0.2)');
                        pulseCircle.setAttribute('stroke', 'var(--accent-danger)');
                    } else if (gateData.wait_time > 12) {
                        // Medium: Amber
                        outerCircle.setAttribute('stroke', 'var(--accent-gold)');
                        outerCircle.setAttribute('fill', 'rgba(245, 158, 11, 0.2)');
                        pulseCircle.setAttribute('stroke', 'var(--accent-gold)');
                    } else {
                        // Normal: Emerald
                        outerCircle.setAttribute('stroke', 'var(--accent-emerald)');
                        outerCircle.setAttribute('fill', 'rgba(16, 185, 129, 0.2)');
                        pulseCircle.setAttribute('stroke', 'var(--accent-emerald)');
                    }
                }
            }
            
            // Re-render Alerts feed list for Staff panel
            renderStaffAlerts(data.active_alerts);
        })
        .catch(err => console.error("Error polling stadium metrics:", err));
}

// Render the active alarm cards inside Staff view
function renderStaffAlerts(alertsList) {
    const alertsFeed = document.getElementById('staff-alerts-list');
    if (!alertsFeed) return;
    
    if (alertsList.length === 0) {
        alertsFeed.innerHTML = `
            <div style="text-align: center; padding: 20px; color: var(--text-muted); font-size: 0.85rem;">
                ✅ All systems running green. No active alerts.
            </div>
        `;
        return;
    }
    
    let html = '';
    alertsList.forEach(alert => {
        html += `
            <div class="alert-item ${alert.severity}">
                <div class="alert-info-box">
                    <span class="alert-title">${alert.title}</span>
                    <span class="alert-desc">${alert.description} (${alert.timestamp})</span>
                </div>
                <div class="alert-actions">
                    <button class="action-btn mitigate" onclick="mitigateAlert('${alert.title}')">AI Plan</button>
                    <button class="action-btn clear" onclick="clearSimulatedAlert(${alert.id})">Clear</button>
                </div>
            </div>
        `;
    });
    alertsFeed.innerHTML = html;
}

// Submit chat questions in Fan Companion view
function submitFanChat() {
    const inputField = document.getElementById('input-fan-query');
    const query = inputField.value.trim();
    if (!query) return;
    
    // Add user bubble
    appendMessage('user', query, 'fan-messages');
    inputField.value = '';
    
    // Add temporary loading indicator
    const loadingId = appendMessage('assistant', '🤖 *ArenaAssist is thinking...*', 'fan-messages');
    
    const language = document.getElementById('select-language').value;
    
    fetch('/api/chat/fan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            user_query: query,
            language: language,
            accessibility_mode: isAccessibilityModeActive
        })
    })
    .then(res => res.json())
    .then(data => {
        // Remove loading bubble
        removeMessage(loadingId);
        // Append response
        appendMessage('assistant', data.response, 'fan-messages');
        // Speech synthesis feedback
        speakVoice(data.response);
    })
    .catch(err => {
        removeMessage(loadingId);
        appendMessage('assistant', 'Sorry, I am facing connectivity issues resolving that.', 'fan-messages');
    });
}

// Quick action buttons for Fan chat
function submitQuickPrompt(promptText) {
    const inputField = document.getElementById('input-fan-query');
    inputField.value = promptText;
    submitFanChat();
}

// Submit operations command queries in Staff Control Panel view
function submitStaffChat() {
    const inputField = document.getElementById('input-staff-query');
    const query = inputField.value.trim();
    if (!query) return;
    
    appendMessage('user', query, 'staff-messages');
    inputField.value = '';
    
    const loadingId = appendMessage('assistant', '⚙️ *Computing operational protocols...*', 'staff-messages');
    
    fetch('/api/chat/staff', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ staff_query: query })
    })
    .then(res => res.json())
    .then(data => {
        removeMessage(loadingId);
        appendMessage('assistant', data.response, 'staff-messages');
        speakVoice(data.response);
    })
    .catch(err => {
        removeMessage(loadingId);
        appendMessage('assistant', 'API Error: Staff advisory database offline.', 'staff-messages');
    });
}

// Action button from Alarm Feed list to immediately request AI advisor mitigation steps
function mitigateAlert(alertTitle) {
    // If not on staff view, switch to it
    if (currentView !== 'staff') {
        switchView('staff');
    }
    
    const inputField = document.getElementById('input-staff-query');
    inputField.value = `Provide emergency mitigation response plan for: "${alertTitle}"`;
    submitStaffChat();
}

// Eco checklist scores logic
function toggleEcoPoints(points) {
    // Points are added/removed depending on check state
    const ecoScoreElement = document.getElementById('metric-eco');
    
    // We increment/decrement local tracking
    userEcoScore += points;
    
    // Simple display alert trigger for reward badges
    if (userEcoScore >= 35) {
        appendMessage('assistant', '🌟 **Congratulations!** You have reached the **Green Fan Gold Tier**! Present this screen at any stadium concessions stand to get a 20% discount on food or soft drinks.', 'fan-messages');
        speakVoice("Congratulations! You have unlocked Green Fan rewards.");
    }
}

// Trigger alert simulations
function triggerAlertSimulation(title, severity, description) {
    fetch('/api/alerts/toggle', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            action: 'create',
            title: title,
            severity: severity,
            description: description
        })
    })
    .then(res => res.json())
    .then(data => {
        pollStadiumStatus();
        appendMessage('assistant', `⚠️ **ALERT TRIGGERED**: ${title} (${severity.toUpperCase()}).`, 'staff-messages');
    })
    .catch(err => console.error("Error triggering simulation alert:", err));
}

// Clear simulated alarms
function clearSimulatedAlert(alertId) {
    fetch('/api/alerts/toggle', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            action: 'clear',
            title: '',
            severity: '',
            description: '',
            alert_id: alertId
        })
    })
    .then(res => res.json())
    .then(data => {
        pollStadiumStatus();
    })
    .catch(err => console.error("Error clearing simulation alert:", err));
}

// Generate announcements using Gemini translation API
function generateAnnouncements() {
    const rawText = document.getElementById('announcement-raw-text').value.trim();
    if (!rawText) return;
    
    const resultBox = document.getElementById('announcement-result');
    resultBox.innerText = 'Translating and formatting broadcast...';
    
    // Find active checked languages
    const targetLangs = [];
    if (document.getElementById('lang-es').checked) targetLangs.push('Spanish');
    if (document.getElementById('lang-fr').checked) targetLangs.push('French');
    if (document.getElementById('lang-ja').checked) targetLangs.push('Japanese');
    if (document.getElementById('lang-de').checked) targetLangs.push('German');
    
    if (targetLangs.length === 0) {
        resultBox.innerText = 'Please select at least one language.';
        return;
    }
    
    fetch('/api/announcements/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            scenario: 'Safety safety broadcast',
            raw_text: rawText,
            target_languages: targetLangs
        })
    })
    .then(res => res.json())
    .then(data => {
        resultBox.innerHTML = '';
        for (const [lang, translation] of Object.entries(data.translations)) {
            const block = document.createElement('div');
            block.style.marginBottom = '10px';
            block.style.borderBottom = '1px solid rgba(255, 255, 255, 0.05)';
            block.style.paddingBottom = '5px';
            block.innerHTML = `<strong>${lang}:</strong><br>${translation}`;
            resultBox.appendChild(block);
        }
    })
    .catch(err => {
        resultBox.innerText = 'Error compiling broadcast: Backend offline.';
    });
}

// Helper: Append chat bubbles dynamically
function appendMessage(sender, text, targetContainerId) {
    const chatContainer = document.getElementById(targetContainerId);
    if (!chatContainer) return null;
    
    const msgId = 'msg-' + Date.now() + '-' + Math.floor(Math.random() * 1000);
    
    const msgBubble = document.createElement('div');
    msgBubble.id = msgId;
    msgBubble.className = `message-bubble ${sender}`;
    
    // Simplistic Markdown parser formatting (renders bold, emoji, lists)
    let formattedText = text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/•\s?(.*?)(\n|$)/g, '<li>$1</li>')
        .replace(/\n/g, '<br>');
        
    // Wrap lists in a container if they exist
    if (formattedText.includes('<li>')) {
        formattedText = formattedText.replace(/(<li>.*?<\/li>)/gs, '<ul>$1</ul>');
    }
        
    msgBubble.innerHTML = formattedText;
    chatContainer.appendChild(msgBubble);
    
    // Auto-scroll chat
    chatContainer.scrollTop = chatContainer.scrollHeight;
    
    return msgId;
}

// Helper: Remove messages (e.g. loading bubbles)
function removeMessage(msgId) {
    if (!msgId) return;
    const bubble = document.getElementById(msgId);
    if (bubble) {
        bubble.remove();
    }
}

// Submit incident report from Fan Portal
function submitIncidentReport() {
    const typeSelect = document.getElementById('incident-type');
    const locationInput = document.getElementById('incident-location');
    const descInput = document.getElementById('incident-desc');
    
    const type = typeSelect.value;
    const location = locationInput.value.trim();
    const desc = descInput.value.trim();
    
    if (!location) {
        alert("Please specify the location of the incident.");
        return;
    }
    if (!desc) {
        alert("Please provide some description details of the incident.");
        return;
    }
    
    // Map incident type to severity
    let severity = 'low';
    if (type === 'Medical Concern' || type === 'Security Threat') {
        severity = 'high';
    } else if (type === 'Crowd Congestion') {
        severity = 'medium';
    }
    
    const title = `${type} reported at ${location}`;
    
    fetch('/api/alerts/toggle', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            action: 'create',
            title: title,
            severity: severity,
            description: desc
        })
    })
    .then(res => res.json())
    .then(data => {
        // Sync telemetry immediately to populate list
        pollStadiumStatus();
        
        // Append confirmation in chat
        appendMessage('assistant', `✅ **Incident Report Logged**: Your alert regarding *"${title}"* has been sent directly to the Control Room. Stadium stewards are responding.`, 'fan-messages');
        speakVoice("Incident reported successfully. Help is on the way.");
        
        // Clear inputs
        locationInput.value = '';
        descInput.value = '';
    })
    .catch(err => {
        console.error("Error reporting incident:", err);
        alert("Failed to submit report. Please check server connection.");
    });
}
