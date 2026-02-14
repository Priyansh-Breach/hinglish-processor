// Configuration
const API_BASE_URL = 'http://localhost:8000';

// DOM Elements
const modelSelect = document.getElementById('modelSelect');
const cacheStatus = document.getElementById('cacheStatus');
const clearCacheBtn = document.getElementById('clearCacheBtn');
const uploadBox = document.getElementById('uploadBox');
const audioInput = document.getElementById('audioInput');
const selectFileBtn = document.getElementById('selectFileBtn');
const fileInfo = document.getElementById('fileInfo');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const removeFileBtn = document.getElementById('removeFileBtn');
const processBtn = document.getElementById('processBtn');
const processingStatus = document.getElementById('processingStatus');
const processingText = document.getElementById('processingText');
const errorMessage = document.getElementById('errorMessage');
const errorText = document.getElementById('errorText');
const resultsSection = document.getElementById('resultsSection');
const fileSummary = document.getElementById('fileSummary');
const audioPlayer = document.getElementById('audioPlayer');
const currentSegmentInfo = document.getElementById('currentSegmentInfo');
const transcriptContent = document.getElementById('transcriptContent');
const emotionContent = document.getElementById('emotionContent');
const explanationsContent = document.getElementById('explanationsContent');
const viewOriginal = document.getElementById('viewOriginal');
const viewHindi = document.getElementById('viewHindi');
const processAnotherBtn = document.getElementById('processAnotherBtn');
const exportBtn = document.getElementById('exportBtn');

// Processing steps
const steps = ['step1', 'step2', 'step3', 'step4'];

// State
let selectedFile = null;
let currentResult = null;
let currentView = 'original';
let audioObjectURL = null;
let lastActiveIndex = -1;

// Cache (stores last 3 results)
const MAX_CACHE_SIZE = 3;
let resultCache = new Map();

// Hindi word detection patterns
const hindiPatterns = [
    /\b(hum|main|aap|tum|ye|wo|kya|kaise|kab|kahan|kyun|aur|mein|hai|hain|tha|thi|the|ho|hoon|kar|karo|karna|raha|rahi|rahe|wala|wali|wale|ke|ki|ka|se|par|ko|ne|bhi|hi|na|nahi|mat|abhi|bahut|bohot|bahot|kafi|thoda|zyada|sab|kuch|kaun|jab|tab|agar|lekin|magar|isliye|kyunki|phir|fir|baad|pehle|aaj|kal|parso|yaar|bhai|dost|accha|theek|sahi|galat|pata|samajh|dekh|sun|bol|ja|aa|le|de|mil|chal|ruk|baith|khada|ghar|kaam|log|banda|ladka|ladki|aadmi|aurat|baccha|dil|pyaar|khushi|dukh|ummeed|umeed|sapna|zindagi|duniya|waqt|jagah|iske|jisse|jisne|apni|apna|apne|rahengi|rahenge|karenge|milte|dauran|zordar|pradarshan|elaan|aelan|khiladi|bharatiya|ummeede)\b/gi,
    /\b\w*(enge|oge|egi|ogi|ega|onga|unga|ungi|iye|iyega|ana|ane|ata|ate|ati|aya|ayi|aye)\b/gi,
];

// English word patterns
const englishPatterns = [
    /\b(the|is|are|was|were|will|would|could|should|can|have|has|had|do|does|did|this|that|these|those|it|its|and|or|but|if|then|else|when|where|what|who|how|why|because|so|very|much|more|most|just|only|also|too|now|here|there|all|any|some|no|not|yes|ok|okay|well|good|bad|great|nice|cool|awesome|amazing|super|really|actually|basically|literally|seriously|honestly|definitely|probably|maybe|sorry|please|thanks|thank|hello|hi|bye|hey|sure|right|wrong|true|false|new|old|big|small|high|low|fast|slow|easy|hard|simple|complex|first|last|next|before|after|during|while|since|until|about|like|with|without|for|from|into|onto|over|under|above|below|between|among|through|across|around|along|against|toward|towards|away|back|up|down|in|out|on|off|at|by|to|of)\b/gi,
    /\b(world|cup|cricket|match|team|player|game|score|win|lose|update|international|australia|india|performance|entry|announcement|fans|expectations|daily|every|day|today|tomorrow|meet|meeting|against)\b/gi,
];

// Mixed/Name patterns (proper nouns, abbreviations)
const mixedPatterns = [
    /\b(EAM|ICC|IPL|BCCI|T20|ODI|[A-Z]{2,})\b/g,
    /\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b/g,
];

// Emotion emoji mapping
const emotionEmojis = {
    'casual': '😌',
    'excited': '🎉',
    'frustrated': '😤',
    'stressed': '😰',
    'angry': '😠',
    'sad': '😢',
    'reassuring': '🤗',
    'determined': '💪',
    'confused': '😕',
    'sarcastic': '😏',
    'informative': '📢',
    'enthusiastic': '🔥',
    'neutral': '😐'
};

// ==================== Utility Functions ====================

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

function showError(message) {
    errorText.textContent = message;
    errorMessage.style.display = 'flex';
}

function hideError() {
    errorMessage.style.display = 'none';
}

// ==================== Cache Functions ====================

function updateCacheStatus() {
    const count = resultCache.size;
    cacheStatus.textContent = count === 0 ? 'Empty' : `${count} cached`;
}

function getCacheKey(filename, model) {
    return `${filename}-${model}`;
}

function addToCache(key, result) {
    if (resultCache.size >= MAX_CACHE_SIZE) {
        const firstKey = resultCache.keys().next().value;
        resultCache.delete(firstKey);
    }
    resultCache.set(key, result);
    updateCacheStatus();
}

function getFromCache(key) {
    return resultCache.get(key);
}

function clearCache() {
    resultCache.clear();
    updateCacheStatus();
}

// ==================== Code-Switch Highlighting ====================

function highlightCodeSwitch(text) {
    const words = text.split(/(\s+)/);

    const highlightedWords = words.map(word => {
        if (/^\s+$/.test(word)) return word;

        const cleanWord = word.replace(/[.,!?;:'"()]/g, '');
        if (!cleanWord) return word;

        // Check mixed/names first (proper nouns, abbreviations)
        for (const pattern of mixedPatterns) {
            pattern.lastIndex = 0;
            if (pattern.test(cleanWord)) {
                return word.replace(cleanWord, `<span class="mixed-word">${cleanWord}</span>`);
            }
        }

        // Check Hindi
        let isHindi = false;
        for (const pattern of hindiPatterns) {
            pattern.lastIndex = 0;
            if (pattern.test(cleanWord)) {
                isHindi = true;
                break;
            }
        }

        if (isHindi) {
            return word.replace(cleanWord, `<span class="hindi-word">${cleanWord}</span>`);
        }

        // Check English
        let isEnglish = false;
        for (const pattern of englishPatterns) {
            pattern.lastIndex = 0;
            if (pattern.test(cleanWord)) {
                isEnglish = true;
                break;
            }
        }

        if (isEnglish) {
            return word.replace(cleanWord, `<span class="english-word">${cleanWord}</span>`);
        }

        // Default to Hindi for Hinglish context
        return word.replace(cleanWord, `<span class="hindi-word">${cleanWord}</span>`);
    });

    return highlightedWords.join('');
}

// ==================== Processing Steps UI ====================

function setProcessingStep(stepNum) {
    steps.forEach((step, i) => {
        const el = document.getElementById(step);
        if (i < stepNum - 1) {
            el.className = 'step done';
        } else if (i === stepNum - 1) {
            el.className = 'step active';
        } else {
            el.className = 'step';
        }
    });
}

// ==================== UI State Management ====================

function resetUI() {
    selectedFile = null;
    currentResult = null;
    lastActiveIndex = -1;
    audioInput.value = '';
    fileInfo.style.display = 'none';
    uploadBox.style.display = 'block';
    processingStatus.style.display = 'none';
    resultsSection.style.display = 'none';
    hideError();

    // Reset processing steps
    steps.forEach(step => {
        document.getElementById(step).className = 'step';
    });

    // Clean up audio URL
    if (audioObjectURL) {
        URL.revokeObjectURL(audioObjectURL);
        audioObjectURL = null;
    }

    // Reset audio player
    audioPlayer.src = '';
    currentSegmentInfo.textContent = '▶️ Click play to hear audio with live transcript highlighting';
    currentSegmentInfo.classList.remove('playing');
}

// ==================== Event Listeners ====================

// File selection
selectFileBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    audioInput.click();
});

uploadBox.addEventListener('click', () => {
    audioInput.click();
});

// Drag and drop
uploadBox.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadBox.classList.add('drag-over');
});

uploadBox.addEventListener('dragleave', () => {
    uploadBox.classList.remove('drag-over');
});

uploadBox.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadBox.classList.remove('drag-over');
    if (e.dataTransfer.files.length > 0) {
        handleFileSelection(e.dataTransfer.files[0]);
    }
});

audioInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        handleFileSelection(e.target.files[0]);
    }
});

// File management
removeFileBtn.addEventListener('click', resetUI);

processBtn.addEventListener('click', () => {
    if (selectedFile) {
        processAudio(selectedFile);
    }
});

processAnotherBtn.addEventListener('click', resetUI);

// Cache management
clearCacheBtn.addEventListener('click', clearCache);

// Export
exportBtn.addEventListener('click', () => {
    if (currentResult) {
        const exportData = {
            ...currentResult,
            exported_at: new Date().toISOString(),
            model_used: modelSelect.value
        };
        const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `hinglish-analysis-${currentResult.filename.replace(/\.[^/.]+$/, '')}.json`;
        a.click();
        URL.revokeObjectURL(url);
    }
});

// View toggle (Original vs Hindi)
viewOriginal.addEventListener('click', () => {
    currentView = 'original';
    viewOriginal.classList.add('active');
    viewHindi.classList.remove('active');
    if (currentResult) {
        renderTranscript(currentResult.transcript, currentResult.localized_hindi);
    }
});

viewHindi.addEventListener('click', () => {
    currentView = 'hindi';
    viewHindi.classList.add('active');
    viewOriginal.classList.remove('active');
    if (currentResult) {
        renderTranscript(currentResult.transcript, currentResult.localized_hindi);
    }
});

// ==================== Audio Player - Live Segment Highlighting ====================

audioPlayer.addEventListener('play', () => {
    currentSegmentInfo.classList.add('playing');
});

audioPlayer.addEventListener('pause', () => {
    currentSegmentInfo.classList.remove('playing');
});

audioPlayer.addEventListener('ended', () => {
    currentSegmentInfo.classList.remove('playing');
    currentSegmentInfo.textContent = '✅ Playback complete - All segments processed';
    highlightActiveSegment(-1);
    lastActiveIndex = -1;
});

audioPlayer.addEventListener('timeupdate', () => {
    if (!currentResult) return;

    const currentTime = audioPlayer.currentTime;
    const segments = currentResult.transcript;

    // Find current segment
    let currentSegmentIndex = -1;
    for (let i = 0; i < segments.length; i++) {
        if (currentTime >= segments[i].start_time && currentTime <= segments[i].end_time) {
            currentSegmentIndex = i;
            break;
        }
    }

    // Only update if segment changed (performance optimization)
    if (currentSegmentIndex !== lastActiveIndex) {
        lastActiveIndex = currentSegmentIndex;

        // Update highlighting
        highlightActiveSegment(currentSegmentIndex);

        // Auto-scroll to active segment
        if (currentSegmentIndex >= 0) {
            autoScrollToSegment(currentSegmentIndex);
        }

        // Update info display
        if (currentSegmentIndex >= 0) {
            const seg = segments[currentSegmentIndex];
            const emotion = currentResult.emotion_tags[currentSegmentIndex];
            const emoji = emotion ? (emotionEmojis[emotion.emotion.toLowerCase()] || '🎵') : '🎵';
            const truncatedText = seg.text.length > 60 ? seg.text.substring(0, 60) + '...' : seg.text;
            currentSegmentInfo.innerHTML = `${emoji} <strong>Segment ${currentSegmentIndex + 1}:</strong> ${truncatedText}`;
        } else {
            currentSegmentInfo.textContent = '⏳ Between segments...';
        }
    }
});

function autoScrollToSegment(index) {
    // Scroll transcript panel
    const transcriptSegment = transcriptContent.querySelector(`.segment[data-index="${index}"]`);
    if (transcriptSegment) {
        transcriptSegment.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    // Scroll emotion panel
    const emotionSegment = emotionContent.querySelector(`.emotion-segment[data-index="${index}"]`);
    if (emotionSegment) {
        emotionSegment.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
}

function highlightActiveSegment(index) {
    // Update transcript segments
    document.querySelectorAll('.segment').forEach(el => {
        const elIndex = parseInt(el.dataset.index);
        el.classList.toggle('active', elIndex === index);
    });

    // Update emotion segments
    document.querySelectorAll('.emotion-segment').forEach(el => {
        const elIndex = parseInt(el.dataset.index);
        el.classList.toggle('active', elIndex === index);
    });
}

// Click on segment to seek audio
function setupSegmentClickHandlers() {
    document.querySelectorAll('.segment[data-start]').forEach(el => {
        el.addEventListener('click', () => {
            const startTime = parseFloat(el.dataset.start);
            audioPlayer.currentTime = startTime;
            audioPlayer.play();
        });
    });

    document.querySelectorAll('.emotion-segment[data-start]').forEach(el => {
        el.addEventListener('click', () => {
            const startTime = parseFloat(el.dataset.start);
            audioPlayer.currentTime = startTime;
            audioPlayer.play();
        });
    });
}

// ==================== File Selection ====================

function handleFileSelection(file) {
    const validExtensions = ['.mp3', '.wav', '.m4a', '.ogg', '.webm', '.flac'];
    const fileExtension = '.' + file.name.split('.').pop().toLowerCase();

    if (!validExtensions.includes(fileExtension)) {
        showError('Invalid file type. Please upload an audio file (MP3, WAV, M4A, OGG, WebM, FLAC).');
        return;
    }

    const maxSize = 25 * 1024 * 1024;
    if (file.size > maxSize) {
        showError('File too large. Maximum size is 25MB.');
        return;
    }

    selectedFile = file;
    fileName.textContent = file.name;
    fileSize.textContent = formatFileSize(file.size);

    uploadBox.style.display = 'none';
    fileInfo.style.display = 'block';
    hideError();
}

// ==================== Process Audio ====================

async function processAudio(file) {
    const selectedModel = modelSelect.value;
    const cacheKey = getCacheKey(file.name, selectedModel);

    // Check cache first
    const cachedResult = getFromCache(cacheKey);
    if (cachedResult) {
        console.log('📦 Using cached result');
        displayResults(cachedResult, file);
        return;
    }

    // Show processing status
    fileInfo.style.display = 'none';
    processingStatus.style.display = 'block';
    hideError();

    // Step messages
    const stepMessages = [
        '📝 Uploading and transcribing audio...',
        '😊 Analyzing emotions in speech...',
        '🇮🇳 Localizing to Hindi...',
        '💡 Extracting cultural explanations...'
    ];

    let currentStep = 0;
    setProcessingStep(1);
    processingText.textContent = stepMessages[0];

    const stepInterval = setInterval(() => {
        if (currentStep < 3) {
            currentStep++;
            setProcessingStep(currentStep + 1);
            processingText.textContent = stepMessages[currentStep];
        }
    }, 4000);

    try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch(`${API_BASE_URL}/process-audio?model=${selectedModel}`, {
            method: 'POST',
            body: formData
        });

        clearInterval(stepInterval);

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Processing failed');
        }

        const result = await response.json();

        // Cache the result
        addToCache(cacheKey, result);

        // Mark all steps as done
        steps.forEach(step => {
            document.getElementById(step).className = 'step done';
        });
        processingText.textContent = '✅ Processing complete!';

        setTimeout(() => {
            displayResults(result, file);
        }, 500);

    } catch (error) {
        clearInterval(stepInterval);
        console.error('Processing error:', error);
        processingStatus.style.display = 'none';
        fileInfo.style.display = 'block';
        showError(error.message || 'Failed to process audio. Please try again.');
    }
}

// ==================== Display Results ====================

function displayResults(result, file) {
    currentResult = result;
    lastActiveIndex = -1;
    processingStatus.style.display = 'none';
    resultsSection.style.display = 'block';

    // Set up audio player with the file
    if (audioObjectURL) {
        URL.revokeObjectURL(audioObjectURL);
    }
    audioObjectURL = URL.createObjectURL(file);
    audioPlayer.src = audioObjectURL;
    currentSegmentInfo.textContent = '▶️ Click play to hear audio with live transcript highlighting';
    currentSegmentInfo.classList.remove('playing');

    // File summary
    fileSummary.innerHTML = `
        <strong>${result.filename}</strong> • 
        Duration: ${formatTime(result.duration_seconds)} • 
        Model: <code>${modelSelect.value}</code> •
        <span style="color: #68d391;">✓ ${result.status}</span>
    `;

    // Reset view toggle
    currentView = 'original';
    viewOriginal.classList.add('active');
    viewHindi.classList.remove('active');

    // Render all sections
    renderTranscript(result.transcript, result.localized_hindi);
    renderEmotionTags(result.emotion_tags);
    renderExplanations(result.explanations);

    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ==================== Render Functions ====================

function renderTranscript(segments, localized) {
    if (!segments || segments.length === 0) {
        transcriptContent.innerHTML = '<p class="no-explanations">No transcript available</p>';
        return;
    }

    if (currentView === 'hindi' && localized && localized.length > 0) {
        // Show Hindi (Devanagari) version
        transcriptContent.innerHTML = localized.map((loc, i) => {
            const seg = segments[i];
            return `
                <div class="segment" data-start="${seg?.start_time || 0}" data-index="${i}">
                    <div class="segment-header">
                        <span class="segment-time">${formatTime(seg?.start_time || 0)} - ${formatTime(seg?.end_time || 0)}</span>
                        ${seg?.speaker ? `<span class="segment-speaker">${seg.speaker}</span>` : ''}
                    </div>
                    <div class="segment-text-hindi">${loc.localized_hindi}</div>
                </div>
            `;
        }).join('');
    } else {
        // Show original with code-switch highlighting
        transcriptContent.innerHTML = segments.map((seg, i) => `
            <div class="segment" data-start="${seg.start_time}" data-index="${i}">
                <div class="segment-header">
                    <span class="segment-time">${formatTime(seg.start_time)} - ${formatTime(seg.end_time)}</span>
                    ${seg.speaker ? `<span class="segment-speaker">${seg.speaker}</span>` : ''}
                </div>
                <div class="segment-text">${highlightCodeSwitch(seg.text)}</div>
            </div>
        `).join('');
    }

    setupSegmentClickHandlers();

    // Re-apply active state if audio is playing
    if (lastActiveIndex >= 0) {
        highlightActiveSegment(lastActiveIndex);
    }
}

function renderEmotionTags(emotions) {
    if (!emotions || emotions.length === 0) {
        emotionContent.innerHTML = '<p class="no-explanations">No emotion data available</p>';
        return;
    }

    emotionContent.innerHTML = emotions.map((em, i) => {
        const emotionLower = em.emotion.toLowerCase().replace(/\s+/g, '-');
        const emotionClass = `emotion-${emotionLower}`;
        const emoji = emotionEmojis[em.emotion.toLowerCase()] || '😐';
        const confidencePercent = Math.round(em.confidence * 100);

        return `
            <div class="emotion-segment" data-start="${em.start_time}" data-index="${i}">
                <div class="emotion-header">
                    <span class="emotion-badge ${emotionClass}">
                        <span class="emotion-emoji">${emoji}</span>
                        ${em.emotion}
                    </span>
                    <span class="confidence-badge">${confidencePercent}%</span>
                </div>
                <div class="emotion-text">${em.text}</div>
            </div>
        `;
    }).join('');

    setupSegmentClickHandlers();

    // Re-apply active state if audio is playing
    if (lastActiveIndex >= 0) {
        highlightActiveSegment(lastActiveIndex);
    }
}

function renderExplanations(explanations) {
    if (!explanations || explanations.length === 0) {
        explanationsContent.innerHTML = `
            <p class="no-explanations">
                No cultural or slang terms requiring explanation were detected in this audio.
            </p>
        `;
        return;
    }

    explanationsContent.innerHTML = explanations.map(exp => `
        <div class="explanation-card">
            <div class="explanation-term">${exp.term}</div>
            <div class="explanation-text">${exp.explanation}</div>
            ${exp.context ? `<div class="explanation-context">${exp.context}</div>` : ''}
        </div>
    `).join('');
}

// ==================== Initialization ====================

async function init() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();
        console.log('🏥 API Health:', data);

        // Set model dropdown to match server
        if (data.components && data.components.model) {
            const serverModel = data.components.model;
            const option = modelSelect.querySelector(`option[value="${serverModel}"]`);
            if (option) {
                modelSelect.value = serverModel;
            }
        }

        if (data.components && data.components.vertex_ai === 'not_configured') {
            showError('⚠️ Backend not fully configured. Please check server configuration.');
        }
    } catch (error) {
        console.warn('API not reachable:', error.message);
        showError('🔌 Backend API is not running. Please start the server with: python main.py');
    }

    updateCacheStatus();
}

// Start the app
init();