import { useState, useEffect } from 'react';
import { testAiConnection } from '../api/backend';
import './Settings.css';

const BASE_URL = "http://localhost:8000";

// AI Provider definitions
const AI_PROVIDERS = [
    {
        id: 'openai',
        name: 'OpenAI',
        icon: '🟢',
        desc: 'GPT-4, GPT-3.5 Turbo',
        placeholder: 'sk-...',
        helpUrl: 'https://platform.openai.com/api-keys',
        helpText: 'OpenAI Dashboard'
    },
    {
        id: 'anthropic',
        name: 'Anthropic Claude',
        icon: '🟠',
        desc: 'Claude 3 Opus, Sonnet, Haiku',
        placeholder: 'sk-ant-...',
        helpUrl: 'https://console.anthropic.com/settings/keys',
        helpText: 'Anthropic Console'
    },
    {
        id: 'google',
        name: 'Google Gemini',
        icon: '🔵',
        desc: 'Gemini Pro, Gemini Flash',
        placeholder: 'AIza...',
        helpUrl: 'https://aistudio.google.com/app/apikey',
        helpText: 'Google AI Studio'
    },
    {
        id: 'custom',
        name: 'Custom / Local LLM',
        icon: '⚙️',
        desc: 'OpenAI-compatible API (Ollama, LM Studio, etc.)',
        placeholder: 'Enter API key if required...',
        helpUrl: null,
        helpText: null,
        needsEndpoint: true
    }
];

export default function Settings({ isOpen, onClose }) {
    const [activeTab, setActiveTab] = useState('ai');
    const [loading, setLoading] = useState(false);
    const [saved, setSaved] = useState(false);
    const [error, setError] = useState(null);

    // AI Provider settings
    const [aiProvider, setAiProvider] = useState('openai');
    const [aiApiKey, setAiApiKey] = useState('');
    const [showAiKey, setShowAiKey] = useState(false);
    const [customEndpoint, setCustomEndpoint] = useState('');
    const [customModel, setCustomModel] = useState('');

    // Track which keys are already saved (won't show actual value)
    const [aiKeyIsSaved, setAiKeyIsSaved] = useState(false);
    const [googleKeyIsSaved, setGoogleKeyIsSaved] = useState(false);
    const [azureKeyIsSaved, setAzureKeyIsSaved] = useState(false);

    // API Key test state
    const [testingAi, setTestingAi] = useState(false);
    const [aiTestResult, setAiTestResult] = useState(null);

    // OCR Provider settings
    const [ocrProvider, setOcrProvider] = useState('paddle');
    const [googleVisionKey, setGoogleVisionKey] = useState('');
    const [showGoogleKey, setShowGoogleKey] = useState(false);
    const [azureOcrKey, setAzureOcrKey] = useState('');
    const [azureOcrEndpoint, setAzureOcrEndpoint] = useState('');
    const [showAzureKey, setShowAzureKey] = useState(false);

    // Database settings
    const [databaseUrl, setDatabaseUrl] = useState('');
    const [enableHistory, setEnableHistory] = useState(true);
    const [dbTestResult, setDbTestResult] = useState(null);
    const [testingDb, setTestingDb] = useState(false);

    // Load settings on mount
    useEffect(() => {
        if (isOpen) {
            loadSettings();
        }
    }, [isOpen]);

    async function loadSettings() {
        setLoading(true);
        setError(null);
        try {
            const response = await fetch(`${BASE_URL}/api/settings/raw`);
            if (response.ok) {
                const data = await response.json();
                setAiProvider(data.ai_provider || 'openai');
                // Don't load actual key values - just track if they exist
                setAiApiKey(''); // Always empty - user enters new key to update
                setAiKeyIsSaved(Boolean(data.ai_api_key || data.openai_api_key));
                setCustomEndpoint(data.custom_endpoint || '');
                setCustomModel(data.custom_model || '');
                setOcrProvider(data.ocr_provider || 'paddle');
                // Don't load actual key values
                setGoogleVisionKey('');
                setGoogleKeyIsSaved(Boolean(data.google_vision_key));
                setAzureOcrKey('');
                setAzureKeyIsSaved(Boolean(data.azure_ocr_key));
                setAzureOcrEndpoint(data.azure_ocr_endpoint || '');
                // Database settings
                setDatabaseUrl(data.database_url || '');
                setEnableHistory(data.enable_history !== false);
            }
        } catch (err) {
            console.log('Settings not available yet');
        }
        setLoading(false);
    }

    async function handleSave() {
        setLoading(true);
        setError(null);
        try {
            // Only send keys that have been entered (not empty)
            const payload = {
                ai_provider: aiProvider,
                custom_endpoint: customEndpoint,
                custom_model: customModel,
                ocr_provider: ocrProvider,
                azure_ocr_endpoint: azureOcrEndpoint,
                database_url: databaseUrl,
                enable_history: enableHistory
            };

            // Only include keys if user entered a new one
            if (aiApiKey.trim()) {
                payload.ai_api_key = aiApiKey;
                payload.openai_api_key = aiProvider === 'openai' ? aiApiKey : '';
            }
            if (googleVisionKey.trim()) {
                payload.google_vision_key = googleVisionKey;
            }
            if (azureOcrKey.trim()) {
                payload.azure_ocr_key = azureOcrKey;
            }

            const response = await fetch(`${BASE_URL}/api/settings`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (response.ok) {
                // Clear key inputs after successful save (keys are now hidden)
                if (aiApiKey.trim()) {
                    setAiKeyIsSaved(true);
                    setAiApiKey('');
                }
                if (googleVisionKey.trim()) {
                    setGoogleKeyIsSaved(true);
                    setGoogleVisionKey('');
                }
                if (azureOcrKey.trim()) {
                    setAzureKeyIsSaved(true);
                    setAzureOcrKey('');
                }

                setSaved(true);
                setTimeout(() => setSaved(false), 2000);
            } else {
                throw new Error('Failed to save settings');
            }
        } catch (err) {
            setError('Failed to save settings. Make sure the backend is running.');
        }
        setLoading(false);
    }

    function handleClearAll() {
        setAiProvider('openai');
        setAiApiKey('');
        setAiKeyIsSaved(false);
        setCustomEndpoint('');
        setCustomModel('');
        setGoogleVisionKey('');
        setGoogleKeyIsSaved(false);
        setAzureOcrKey('');
        setAzureKeyIsSaved(false);
        setAzureOcrEndpoint('');
        setOcrProvider('paddle');
        setDatabaseUrl('');
        setEnableHistory(true);
        setDbTestResult(null);
        localStorage.removeItem('openai_api_key');
    }

    async function handleTestDatabase() {
        setTestingDb(true);
        setDbTestResult(null);
        try {
            const response = await fetch(`${BASE_URL}/api/database/test`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ database_url: databaseUrl })
            });
            const result = await response.json();
            setDbTestResult(result);
        } catch (err) {
            setDbTestResult({ success: false, message: 'Failed to test connection' });
        }
        setTestingDb(false);
    }

    const currentAiProvider = AI_PROVIDERS.find(p => p.id === aiProvider) || AI_PROVIDERS[0];

    if (!isOpen) return null;

    return (
        <div className="settings-overlay" onClick={onClose}>
            <div className="settings-modal" onClick={(e) => e.stopPropagation()}>
                <div className="settings-header">
                    <h2>⚙️ Settings</h2>
                    <button className="close-btn" onClick={onClose}>✕</button>
                </div>

                {/* Tab Navigation */}
                <div className="settings-tabs">
                    <button
                        className={`settings-tab ${activeTab === 'ai' ? 'active' : ''}`}
                        onClick={() => setActiveTab('ai')}
                    >
                        🤖 AI Provider
                    </button>
                    <button
                        className={`settings-tab ${activeTab === 'ocr' ? 'active' : ''}`}
                        onClick={() => setActiveTab('ocr')}
                    >
                        📷 OCR Provider
                    </button>
                    <button
                        className={`settings-tab ${activeTab === 'database' ? 'active' : ''}`}
                        onClick={() => setActiveTab('database')}
                    >
                        💾 Database
                    </button>
                </div>

                <div className="settings-content">
                    {error && <div className="settings-error">{error}</div>}

                    {/* AI Provider Tab */}
                    {activeTab === 'ai' && (
                        <div className="setting-group">
                            <label>🤖 Select AI Provider</label>
                            <p className="setting-description">
                                Choose your preferred AI/LLM provider for data extraction.
                            </p>

                            <div className="ai-provider-options">
                                {AI_PROVIDERS.map(provider => (
                                    <label key={provider.id} className="provider-option">
                                        <input
                                            type="radio"
                                            name="ai-provider"
                                            value={provider.id}
                                            checked={aiProvider === provider.id}
                                            onChange={(e) => {
                                                setAiProvider(e.target.value);
                                                setAiApiKey(''); // Clear key when switching
                                            }}
                                        />
                                        <div className="provider-info">
                                            <span className="provider-name">{provider.icon} {provider.name}</span>
                                            <span className="provider-desc">{provider.desc}</span>
                                        </div>
                                    </label>
                                ))}
                            </div>

                            {/* API Key Input */}
                            <div className="provider-config">
                                <label htmlFor="ai-key">
                                    🔑 {currentAiProvider.name} API Key
                                    {aiKeyIsSaved && <span style={{ marginLeft: '0.5rem', color: '#48bb78', fontSize: '0.85rem' }}>✓ Saved</span>}
                                </label>
                                <div className="api-key-input-group">
                                    <input
                                        id="ai-key"
                                        type={showAiKey ? "text" : "password"}
                                        value={aiApiKey}
                                        onChange={(e) => {
                                            setAiApiKey(e.target.value);
                                            setAiTestResult(null); // Clear test result when key changes
                                        }}
                                        placeholder={aiKeyIsSaved ? "••••••••••••• (enter new key to replace)" : currentAiProvider.placeholder}
                                        className="api-key-input"
                                    />
                                    <button
                                        type="button"
                                        className="toggle-visibility-btn"
                                        onClick={() => setShowAiKey(!showAiKey)}
                                    >
                                        {showAiKey ? "🙈" : "👁️"}
                                    </button>
                                </div>

                                {/* Test API Key Button */}
                                <div style={{ marginTop: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                                    <button
                                        type="button"
                                        className="test-api-btn"
                                        onClick={async () => {
                                            setTestingAi(true);
                                            setAiTestResult(null);
                                            try {
                                                // If user entered a new key, save it first
                                                if (aiApiKey.trim()) {
                                                    await fetch(`${BASE_URL}/api/settings`, {
                                                        method: 'PUT',
                                                        headers: { 'Content-Type': 'application/json' },
                                                        body: JSON.stringify({ ai_provider: aiProvider, ai_api_key: aiApiKey })
                                                    });
                                                }
                                                const result = await testAiConnection();
                                                setAiTestResult(result);
                                            } catch (err) {
                                                setAiTestResult({ valid: false, message: 'Connection test failed. Check if backend is running.' });
                                            }
                                            setTestingAi(false);
                                        }}
                                        disabled={testingAi || (!aiKeyIsSaved && !aiApiKey.trim())}
                                        style={{
                                            padding: '0.5rem 1rem',
                                            borderRadius: '6px',
                                            border: 'none',
                                            background: testingAi ? '#4a5568' : '#3182ce',
                                            color: 'white',
                                            cursor: testingAi ? 'wait' : 'pointer',
                                            fontSize: '0.9rem',
                                            opacity: (!aiKeyIsSaved && !aiApiKey.trim()) ? 0.5 : 1
                                        }}
                                    >
                                        {testingAi ? '⏳ Testing...' : '🔌 Test API Key'}
                                    </button>

                                    {aiTestResult && (
                                        <span style={{
                                            color: aiTestResult.valid ? '#48bb78' : '#fc8181',
                                            fontSize: '0.9rem'
                                        }}>
                                            {aiTestResult.valid ? '✅' : '❌'} {aiTestResult.message}
                                        </span>
                                    )}
                                </div>

                                {currentAiProvider.helpUrl && (
                                    <p className="setting-hint">
                                        Get your API key from{' '}
                                        <a href={currentAiProvider.helpUrl} target="_blank" rel="noopener noreferrer">
                                            {currentAiProvider.helpText}
                                        </a>
                                    </p>
                                )}

                                {/* Custom endpoint for local LLMs */}
                                {aiProvider === 'custom' && (
                                    <>
                                        <label htmlFor="custom-endpoint" style={{ marginTop: '1rem', display: 'block' }}>
                                            🌐 API Endpoint URL
                                        </label>
                                        <input
                                            id="custom-endpoint"
                                            type="text"
                                            value={customEndpoint}
                                            onChange={(e) => setCustomEndpoint(e.target.value)}
                                            placeholder="http://localhost:11434/v1 (Ollama)"
                                            className="api-key-input"
                                            style={{ marginBottom: '1rem' }}
                                        />

                                        <label htmlFor="custom-model">
                                            🧠 Model Name
                                        </label>
                                        <input
                                            id="custom-model"
                                            type="text"
                                            value={customModel}
                                            onChange={(e) => setCustomModel(e.target.value)}
                                            placeholder="llama3, mistral, etc."
                                            className="api-key-input"
                                        />

                                        <p className="setting-hint" style={{ marginTop: '0.5rem' }}>
                                            Works with any OpenAI-compatible API: Ollama, LM Studio, vLLM, etc.
                                        </p>
                                    </>
                                )}
                            </div>
                        </div>
                    )}

                    {/* OCR Provider Tab */}
                    {activeTab === 'ocr' && (
                        <div className="setting-group">
                            <label>📷 Select OCR Provider</label>
                            <p className="setting-description">
                                Choose the OCR engine for text extraction from images.
                            </p>

                            <div className="ocr-provider-options">
                                <label className="provider-option">
                                    <input
                                        type="radio"
                                        name="ocr-provider"
                                        value="paddle"
                                        checked={ocrProvider === 'paddle'}
                                        onChange={(e) => setOcrProvider(e.target.value)}
                                    />
                                    <div className="provider-info">
                                        <span className="provider-name">🆓 PaddleOCR</span>
                                        <span className="provider-desc">Free, offline, good accuracy</span>
                                    </div>
                                </label>

                                <label className="provider-option">
                                    <input
                                        type="radio"
                                        name="ocr-provider"
                                        value="apple"
                                        checked={ocrProvider === 'apple'}
                                        onChange={(e) => setOcrProvider(e.target.value)}
                                    />
                                    <div className="provider-info">
                                        <span className="provider-name">🍎 Apple Vision</span>
                                        <span className="provider-desc">macOS only, Neural Engine accelerated, offline</span>
                                    </div>
                                </label>

                                <label className="provider-option">
                                    <input
                                        type="radio"
                                        name="ocr-provider"
                                        value="google"
                                        checked={ocrProvider === 'google'}
                                        onChange={(e) => setOcrProvider(e.target.value)}
                                    />
                                    <div className="provider-info">
                                        <span className="provider-name">☁️ Google Vision</span>
                                        <span className="provider-desc">Paid, high accuracy, cloud</span>
                                    </div>
                                </label>

                                <label className="provider-option">
                                    <input
                                        type="radio"
                                        name="ocr-provider"
                                        value="azure"
                                        checked={ocrProvider === 'azure'}
                                        onChange={(e) => setOcrProvider(e.target.value)}
                                    />
                                    <div className="provider-info">
                                        <span className="provider-name">🔷 Azure OCR</span>
                                        <span className="provider-desc">Paid, enterprise-grade, cloud</span>
                                    </div>
                                </label>
                            </div>

                            {/* Google Vision API Key */}
                            {ocrProvider === 'google' && (
                                <div className="provider-config">
                                    <label htmlFor="google-key">
                                        Google Cloud API Key
                                        {googleKeyIsSaved && <span style={{ marginLeft: '0.5rem', color: '#48bb78', fontSize: '0.85rem' }}>✓ Saved</span>}
                                    </label>
                                    <div className="api-key-input-group">
                                        <input
                                            id="google-key"
                                            type={showGoogleKey ? "text" : "password"}
                                            value={googleVisionKey}
                                            onChange={(e) => setGoogleVisionKey(e.target.value)}
                                            placeholder={googleKeyIsSaved ? "••••••••••••• (enter new key to replace)" : "AIza..."}
                                            className="api-key-input"
                                        />
                                        <button
                                            type="button"
                                            className="toggle-visibility-btn"
                                            onClick={() => setShowGoogleKey(!showGoogleKey)}
                                        >
                                            {showGoogleKey ? "🙈" : "👁️"}
                                        </button>
                                    </div>
                                    <p className="setting-hint">
                                        Get your key from{' '}
                                        <a href="https://console.cloud.google.com/apis/credentials" target="_blank" rel="noopener noreferrer">
                                            Google Cloud Console
                                        </a>
                                    </p>
                                </div>
                            )}

                            {/* Azure OCR Configuration */}
                            {ocrProvider === 'azure' && (
                                <div className="provider-config">
                                    <label htmlFor="azure-endpoint">Azure Endpoint URL</label>
                                    <input
                                        id="azure-endpoint"
                                        type="text"
                                        value={azureOcrEndpoint}
                                        onChange={(e) => setAzureOcrEndpoint(e.target.value)}
                                        placeholder="https://YOUR_RESOURCE.cognitiveservices.azure.com"
                                        className="api-key-input"
                                        style={{ marginBottom: '1rem' }}
                                    />

                                    <label htmlFor="azure-key">
                                        Azure API Key
                                        {azureKeyIsSaved && <span style={{ marginLeft: '0.5rem', color: '#48bb78', fontSize: '0.85rem' }}>✓ Saved</span>}
                                    </label>
                                    <div className="api-key-input-group">
                                        <input
                                            id="azure-key"
                                            type={showAzureKey ? "text" : "password"}
                                            value={azureOcrKey}
                                            onChange={(e) => setAzureOcrKey(e.target.value)}
                                            placeholder={azureKeyIsSaved ? "••••••••••••• (enter new key to replace)" : "Enter your Azure key..."}
                                            className="api-key-input"
                                        />
                                        <button
                                            type="button"
                                            className="toggle-visibility-btn"
                                            onClick={() => setShowAzureKey(!showAzureKey)}
                                        >
                                            {showAzureKey ? "🙈" : "👁️"}
                                        </button>
                                    </div>
                                    <p className="setting-hint">
                                        Get credentials from{' '}
                                        <a href="https://portal.azure.com/" target="_blank" rel="noopener noreferrer">
                                            Azure Portal
                                        </a>
                                    </p>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Database Tab */}
                    {activeTab === 'database' && (
                        <div className="setting-group">
                            <label>💾 Extraction History Database</label>
                            <p className="setting-description">
                                Track all extractions in a database. SQLite is used by default (no setup needed).
                            </p>

                            {/* Enable History Toggle */}
                            <div className="toggle-option" style={{ marginBottom: '1.5rem', marginTop: '1rem' }}>
                                <label className="toggle-label">
                                    <input
                                        type="checkbox"
                                        checked={enableHistory}
                                        onChange={(e) => setEnableHistory(e.target.checked)}
                                    />
                                    <span className="toggle-text">
                                        {enableHistory ? '✅ History tracking enabled' : '⏸️ History tracking disabled'}
                                    </span>
                                </label>
                            </div>

                            {enableHistory && (
                                <div className="provider-config">
                                    <label htmlFor="db-url">
                                        🔗 Database URL (optional)
                                    </label>
                                    <input
                                        id="db-url"
                                        type="text"
                                        value={databaseUrl}
                                        onChange={(e) => {
                                            setDatabaseUrl(e.target.value);
                                            setDbTestResult(null);
                                        }}
                                        placeholder="Leave empty for SQLite (recommended)"
                                        className="api-key-input"
                                    />

                                    <div style={{ marginTop: '0.75rem', marginBottom: '0.75rem' }}>
                                        <button
                                            type="button"
                                            className="test-db-btn"
                                            onClick={handleTestDatabase}
                                            disabled={testingDb}
                                            style={{
                                                padding: '0.5rem 1rem',
                                                borderRadius: '6px',
                                                border: 'none',
                                                background: '#4a5568',
                                                color: 'white',
                                                cursor: testingDb ? 'wait' : 'pointer',
                                                fontSize: '0.9rem'
                                            }}
                                        >
                                            {testingDb ? '⏳ Testing...' : '🔌 Test Connection'}
                                        </button>

                                        {dbTestResult && (
                                            <span style={{
                                                marginLeft: '1rem',
                                                color: dbTestResult.success ? '#48bb78' : '#fc8181'
                                            }}>
                                                {dbTestResult.success ? '✅' : '❌'} {dbTestResult.message}
                                            </span>
                                        )}
                                    </div>

                                    <div className="setting-hint" style={{ marginTop: '1rem' }}>
                                        <strong>Examples:</strong>
                                        <ul style={{ margin: '0.5rem 0', paddingLeft: '1.5rem' }}>
                                            <li><code style={{ fontSize: '0.85rem' }}>Empty</code> → SQLite (automatic, recommended)</li>
                                            <li><code style={{ fontSize: '0.85rem' }}>postgresql://user:pass@host:5432/db</code></li>
                                            <li><code style={{ fontSize: '0.85rem' }}>mysql://user:pass@host:3306/db</code></li>
                                        </ul>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </div>

                {/* Footer Actions */}
                <div className="settings-footer">
                    <button className="clear-btn" onClick={handleClearAll}>
                        🗑️ Clear All
                    </button>
                    <button
                        className="save-btn"
                        onClick={handleSave}
                        disabled={loading}
                    >
                        {loading ? '⏳ Saving...' : saved ? '✅ Saved!' : '💾 Save Settings'}
                    </button>
                </div>
            </div>
        </div>
    );
}
