from fastapi import FastAPI, Body, Request
from fastapi.responses import HTMLResponse
import random
from datetime import datetime
from environment import CloudEnv
from grader import grade_scenario

app = FastAPI(title="CloudOps Training Simulator")

# Global Persistence Array (In-Memory)
responses_log = []

INCIDENTS = {
    "easy": {"text": "URGENT: Main API gateway is down (502 Bad Gateway). Service needs to be brought online immediately.", "type": "backend_failure"},
    "medium": {"text": "WARNING: High latency spikes. CPU at 95% and Memory at 85%. Traffic is failing.", "type": "resource_exhaustion"},
    "hard": {"text": "CRITICAL: Cascading failure. Unidentified overload. Memory leak suspected. Service is completely unresponsive.", "type": "cascading_failure"}
}

@app.get("/", response_class=HTMLResponse)
def home():
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CloudOps Responder 3000</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;700&display=swap" rel="stylesheet">
        <style>
            :root {
                --theme-bg: #0f172a;
                --theme-panel: #1e293b;
                --theme-primary: #6366f1;
            }
            body { font-family: 'Inter', sans-serif; background-color: var(--theme-bg); color: white; }
            .mono { font-family: 'JetBrains Mono', monospace; }
            
            .glass-panel {
                background: var(--theme-panel);
                border: 1px solid rgba(255,255,255,0.1);
                box-shadow: 0 10px 30px rgba(0,0,0,0.5);
                backdrop-filter: blur(8px);
            }
            
            .glow-btn:hover { box-shadow: 0 0 15px rgba(99, 102, 241, 0.6); transform: translateY(-1px); }
            .transition-all { transition: all 0.2s ease-in-out; }
            
            /* Custom Scrollbar */
            ::-webkit-scrollbar { width: 8px; }
            ::-webkit-scrollbar-track { background: transparent; }
            ::-webkit-scrollbar-thumb { background: #475569; border-radius: 4px; }
            ::-webkit-scrollbar-thumb:hover { background: #64748b; }
            
            .step-result {
                animation: slideIn 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards;
                opacity: 0;
            }
            
            @keyframes slideIn {
                from { transform: translateY(10px); opacity: 0; }
                to { transform: translateY(0); opacity: 1; }
            }
            
            .correct-anim { border-left-color: #22c55e !important; box-shadow: 0 0 15px rgba(34, 197, 94, 0.1); }
            .wrong-anim { border-left-color: #ef4444 !important; box-shadow: 0 0 15px rgba(239, 68, 68, 0.1); }
            .partial-anim { border-left-color: #eab308 !important; box-shadow: 0 0 15px rgba(234, 179, 8, 0.1); }
            
            #modal-overlay {
                backdrop-filter: blur(4px);
            }
        </style>
    </head>
    <body class="min-h-screen flex flex-col p-6 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-slate-900 via-[#0f172a] to-black">
        
        <!-- Top Navigation & Authentication Tracker -->
        <div class="max-w-6xl w-full mx-auto mb-6 glass-panel rounded-2xl p-4 flex flex-wrap justify-between items-center gap-4 border-b border-indigo-500/30">
            <div class="flex items-center gap-4">
                <h1 class="text-xl font-extrabold bg-clip-text text-transparent bg-gradient-to-r from-indigo-400 to-purple-400 tracking-wide">CloudOps Responder</h1>
                <div class="h-6 w-px bg-slate-700"></div>
                <!-- Identity Inputs -->
                <div class="flex gap-2">
                    <input type="text" id="user-name" placeholder="Operator Name" class="bg-black/50 border border-slate-700 rounded px-3 py-1.5 text-sm text-slate-200 outline-none focus:border-indigo-500 transition-colors w-32" value="Anonymous">
                    <input type="text" id="session-id" placeholder="Session ID (Opt)" class="bg-black/50 border border-slate-700 rounded px-3 py-1.5 text-sm text-slate-200 outline-none focus:border-indigo-500 transition-colors w-32">
                </div>
            </div>
            
            <!-- Global Actions -->
            <div class="flex items-center gap-2">
                <button onclick="toggleModal('leaderboard-modal')" class="px-4 py-1.5 bg-yellow-500/20 text-yellow-400 font-bold border border-yellow-500/30 rounded hover:bg-yellow-500/30 transition-all text-sm flex items-center gap-2">
                    🏆 Leaderboard
                </button>
                <button onclick="toggleModal('responses-modal')" class="px-4 py-1.5 bg-blue-500/20 text-blue-400 font-bold border border-blue-500/30 rounded hover:bg-blue-500/30 transition-all text-sm flex items-center gap-2">
                    🌍 Team Responses
                </button>
            </div>
        </div>

        <div class="max-w-6xl w-full mx-auto grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
            
            <!-- Left Side: Controls & Input -->
            <div class="lg:col-span-5 flex flex-col gap-6">

                <!-- Scenario Controls -->
                <div class="glass-panel rounded-2xl p-6 flex flex-col gap-4 relative">
                    <div class="flex justify-between items-center mb-2">
                        <h2 class="text-lg font-semibold border-b border-indigo-500/30 pb-1 inline-block">1. Select Difficulty</h2>
                        <span id="response-count-badge" class="px-2 py-0.5 rounded bg-indigo-900/50 text-indigo-400 text-xs border border-indigo-700 hidden"></span>
                    </div>
                    <div class="flex gap-2">
                        <button onclick="generateScenario('easy')" class="flex-1 py-2 rounded bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30 transition-all font-semibold text-sm focus:outline-none">EASY</button>
                        <button onclick="generateScenario('medium')" class="flex-1 py-2 rounded bg-yellow-500/20 text-yellow-400 border border-yellow-500/30 hover:bg-yellow-500/30 transition-all font-semibold text-sm focus:outline-none">MEDIUM</button>
                        <button onclick="generateScenario('hard')" class="flex-1 py-2 rounded bg-red-500/20 text-red-400 border border-red-500/30 hover:bg-red-500/30 transition-all font-semibold text-sm focus:outline-none">HARD</button>
                    </div>
                    
                    <div id="incident-box" class="mt-2 bg-black/40 rounded-lg p-4 border-l-4 border-slate-600 min-h-[100px] hidden">
                        <span id="incident-badge" class="text-xs font-bold px-2 py-1 rounded bg-slate-700 text-white mb-2 inline-block"></span>
                        <p id="incident-text" class="mono text-slate-300 text-sm leading-relaxed"></p>
                    </div>
                </div>

                <!-- Input Area -->
                <div class="glass-panel rounded-2xl p-6 flex flex-col gap-4 relative">
                    <h2 class="text-lg font-semibold border-b border-indigo-500/30 pb-1">2. Operator Response</h2>
                    <p class="text-xs text-slate-400">Enter actions sequentially (e.g. diagnose, scale cpu, restart service)</p>
                    <textarea id="action-input" class="w-full h-32 bg-black/40 border border-slate-700 rounded-lg p-3 text-slate-200 mono text-sm focus:outline-none focus:border-indigo-500 transition-colors" placeholder="Waiting for scenario initialization..."></textarea>
                    
                    <div class="flex flex-col gap-3 mt-2">
                        <div class="flex gap-3">
                            <button id="eval-btn" onclick="evaluateActions()" class="flex-[2] bg-indigo-600 hover:bg-indigo-500 text-white font-bold py-3 rounded-lg shadow-lg glow-btn transition-all disabled:opacity-50 disabled:cursor-not-allowed">
                                Execute & Evaluate
                            </button>
                            <button id="agent-btn" onclick="runAI()" class="flex-1 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-bold py-3 rounded-lg shadow-lg glow-btn transition-all disabled:opacity-50 disabled:cursor-not-allowed flex justify-center items-center gap-2">
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
                                Run Baseline Agent
                            </button>
                        </div>
                        
                        <!-- Control Buttons -->
                        <div class="flex gap-2 border-t border-slate-700/50 pt-3">
                            <button onclick="resetSimulationUI()" class="flex-1 py-1.5 rounded bg-slate-800 text-slate-300 border border-slate-700 hover:bg-slate-700 transition-all font-semibold text-xs border-dashed">
                                ↺ Reset Board
                            </button>
                            <button id="download-btn" onclick="downloadJSONReport()" class="flex-1 py-1.5 rounded bg-emerald-900/40 text-emerald-400 border border-emerald-700/50 hover:bg-emerald-800/50 transition-all font-semibold text-xs opacity-50 cursor-not-allowed" disabled>
                                ⬇ Download Report Data
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Right Side: Evaluation Timeline -->
            <div class="lg:col-span-7 glass-panel rounded-2xl p-6 flex flex-col items-center max-h-[85vh]">
                <h2 class="text-xl font-bold w-full border-b border-slate-700 pb-3 mb-6 flex justify-between items-center">
                    Evaluation Timeline Map
                    <span id="final-score-badge" class="px-3 py-1 bg-slate-800 rounded-full text-indigo-400 text-lg shadow-inner hidden">Score: <span id="score-val" class="font-bold">0.00</span></span>
                </h2>
                
                <div id="timeline-container" class="w-full flex-1 overflow-y-auto pr-2 space-y-4 pb-12">
                    <div class="text-center text-slate-500 mt-10 italic w-full">Deploy execution sequences to compile programmatic trace outputs...</div>
                </div>
            </div>
            
        </div>
        
        <!-- Leaderboard Modal -->
        <div id="leaderboard-modal" class="fixed inset-0 z-50 hidden flex items-center justify-center p-4">
            <div class="absolute inset-0 bg-black/60 backdrop-blur-sm" onclick="toggleModal('leaderboard-modal')"></div>
            <div class="relative bg-slate-900 border border-indigo-500/30 rounded-xl shadow-2xl w-full max-w-lg overflow-hidden flex flex-col max-h-[80vh]">
                <div class="p-4 border-b border-slate-700 bg-slate-800/50 flex justify-between items-center">
                    <h3 class="text-lg font-bold text-yellow-400 flex items-center gap-2">🏆 Global High Scores</h3>
                    <button onclick="toggleModal('leaderboard-modal')" class="text-slate-400 hover:text-white">✕</button>
                </div>
                <div class="p-4 overflow-y-auto" id="leaderboard-content">
                    <div class="text-center py-8 text-slate-500">Loading Leaderboard...</div>
                </div>
            </div>
        </div>

        <!-- Global Responses Modal -->
        <div id="responses-modal" class="fixed inset-0 z-50 hidden flex items-center justify-center p-4">
            <div class="absolute inset-0 bg-black/60 backdrop-blur-sm" onclick="toggleModal('responses-modal')"></div>
            <div class="relative bg-slate-900 border border-blue-500/30 rounded-xl shadow-2xl w-full max-w-4xl overflow-hidden flex flex-col max-h-[85vh]">
                <div class="p-4 border-b border-slate-700 bg-slate-800/50 flex justify-between items-center">
                    <h3 class="text-lg font-bold text-blue-400 flex items-center gap-2">🌍 Active Network Responses Viewer</h3>
                    <button onclick="toggleModal('responses-modal')" class="text-slate-400 hover:text-white">✕</button>
                </div>
                <div class="p-4 overflow-y-auto space-y-3" id="responses-content">
                    <div class="text-center py-8 text-slate-500">Loading Network Packets...</div>
                </div>
            </div>
        </div>

        <script>
            let currentDifficulty = null;
            let currentEvaluationPayload = null; // Stored payload for JSON Dumps

            function getEndpoint(path) {
                let base = window.location.pathname;
                if (!base.endsWith('/')) base += '/';
                return base + path;
            }

            function resetSimulationUI() {
                document.getElementById('timeline-container').innerHTML = '<div class="text-center text-slate-500 mt-10 italic w-full">Deploy execution sequences to compile programmatic trace outputs...</div>';
                document.getElementById('final-score-badge').classList.add('hidden');
                document.getElementById('action-input').value = '';
                document.getElementById('incident-box').classList.add('hidden');
                document.getElementById('download-btn').disabled = true;
                document.getElementById('download-btn').classList.add('opacity-50', 'cursor-not-allowed');
                currentDifficulty = null;
                currentEvaluationPayload = null;
            }

            async function generateScenario(difficulty) {
                resetSimulationUI();
                currentDifficulty = difficulty;
                
                const incidentBox = document.getElementById('incident-box');
                const badge = document.getElementById('incident-badge');
                const text = document.getElementById('incident-text');
                const inputArea = document.getElementById('action-input');
                
                incidentBox.classList.remove('hidden');
                badge.innerText = difficulty.toUpperCase() + ' INCIDENT';
                
                badge.className = 'text-xs font-bold px-2 py-1 rounded mb-2 inline-block text-white ';
                if(difficulty === 'easy') badge.classList.add('bg-green-600');
                if(difficulty === 'medium') badge.classList.add('bg-yellow-600');
                if(difficulty === 'hard') badge.classList.add('bg-red-600');

                text.innerHTML = '<span class="animate-pulse flex items-center gap-2"><svg class="animate-spin h-4 w-4" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" fill="none" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg> Compiling Incident Vector...</span>';
                
                inputArea.placeholder = 'Fetching incident data...';

                try {
                    const res = await fetch(getEndpoint(`incident?difficulty=${difficulty}`));
                    const data = await res.json();
                    text.innerText = `> ${data.text}`;
                    inputArea.placeholder = 'Enter operational commands line by line (e.g.\\ndiagnose\\nscale cpu\\nrestart service)';
                } catch(e) {
                    text.innerText = "> FATAL: Failed to resolve network proxy request towards the central cluster.";
                }
            }

            async function evaluateActions(customActions = null) {
                if(!currentDifficulty) {
                    alert("Please initialize a scenario configuration parameter.");
                    return;
                }
                
                let actionsInput = document.getElementById('action-input').value;
                if(customActions) actionsInput = customActions;
                
                const actions = actionsInput.split('\\n').filter(a => a.trim() !== '');
                if(actions.length === 0) return;
                
                // Get User Tracking Identifiers
                const userName = document.getElementById('user-name').value.trim() || "Anonymous";
                const sessionId = document.getElementById('session-id').value.trim() || `sess_${Math.random().toString(36).substr(2, 6)}`;

                const timeline = document.getElementById('timeline-container');
                timeline.innerHTML = '<div class="text-center pt-8"><svg class="animate-spin h-8 w-8 text-indigo-500 mx-auto" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg><p class="mt-2 text-indigo-300/60 text-sm mono">Simulating actions across virtualized boundary...</p></div>';

                try {
                    // Send structure compatible with required JSON standard: { response, user_id, difficulty } 
                    // and support fallback 'actions' block for graceful UI translation within FastAPI.
                    const reqBody = {
                        response: actionsInput,
                        actions: actions,
                        difficulty: currentDifficulty,
                        user_id: userName,
                        session_id: sessionId
                    };
                    
                    const res = await fetch(getEndpoint("evaluate"), {
                        method: "POST",
                        headers: {"Content-Type": "application/json"},
                        body: JSON.stringify(reqBody)
                    });
                    
                    const data = await res.json();
                    
                    // Allow UI to offer downloads
                    currentEvaluationPayload = {
                        runtime_context: reqBody,
                        grades: data,
                        timestamp: new Date().toISOString()
                    };
                    document.getElementById('download-btn').disabled = false;
                    document.getElementById('download-btn').classList.remove('opacity-50', 'cursor-not-allowed');

                    // Global tracker updates
                    if(data.all_responses_count !== undefined) {
                        const countBadge = document.getElementById('response-count-badge');
                        countBadge.classList.remove('hidden');
                        countBadge.innerText = `${data.all_responses_count} Global Tracks`;
                    }
                    
                    renderTimeline(data);
                    
                } catch(e) {
                    timeline.innerHTML = '<div class="text-red-500 text-center font-bold bg-red-900/30 p-4 border border-red-500/50 rounded inline-block mt-4">Evaluation Engine Crash Detected. Network Offline.</div>';
                }
            }
            
            async function runAI() {
                if(!currentDifficulty) {
                    alert("Select a scenario parameter mapping for the baseline agent execution profile.");
                    return;
                }
                
                document.getElementById('action-input').value = "Initializing Baseline Determinism Simulator...";
                
                try {
                    const res = await fetch(getEndpoint(`simulate_agent?difficulty=${currentDifficulty}`));
                    const data = await res.json();
                    document.getElementById('action-input').value = data.actions.join('\\n');
                    setTimeout(() => evaluateActions(data.actions.join('\\n')), 600);
                } catch(e) { console.error("Error:", e); }
            }
            
            function downloadJSONReport() {
                if(!currentEvaluationPayload) return;
                
                const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(currentEvaluationPayload, null, 4));
                const anchor = document.createElement('a');
                anchor.setAttribute("href", dataStr);
                anchor.setAttribute("download", `openenv_report_${currentEvaluationPayload.runtime_context.session_id}_${currentEvaluationPayload.runtime_context.difficulty}.json`);
                document.body.appendChild(anchor);
                anchor.click();
                anchor.remove();
            }

            function renderTimeline(data) {
                const timeline = document.getElementById('timeline-container');
                timeline.innerHTML = '';
                
                let delay = 0;
                
                data.step_results.forEach((step, idx) => {
                    setTimeout(() => {
                        let statusColor = 'text-slate-400';
                        let bgHighlightClass = 'bg-black/30 border-slate-700';
                        let badgeColor = 'bg-slate-700/50 border-slate-600';
                        let icon = '⚪';
                        let animClass = '';
                        
                        if(step.is_correct) {
                            statusColor = 'text-green-400';
                            bgHighlightClass = 'bg-green-900/10 border-green-500/50';
                            badgeColor = 'bg-green-900/30 border-green-700';
                            icon = '✅';
                            animClass = 'correct-anim';
                        } else if(step.is_partial) {
                            statusColor = 'text-yellow-400';
                            bgHighlightClass = 'bg-yellow-900/10 border-yellow-500/50';
                            badgeColor = 'bg-yellow-900/30 border-yellow-700';
                            icon = '⚠️';
                            animClass = 'partial-anim';
                        } else if(step.score_change < 0) {
                            statusColor = 'text-red-400';
                            bgHighlightClass = 'bg-red-900/10 border-red-500/50';
                            badgeColor = 'bg-red-900/30 border-red-700';
                            icon = '❌';
                            animClass = 'wrong-anim';
                        }
                        
                        const scoreMod = step.score_change > 0 ? `+${step.score_change.toFixed(1)}` : step.score_change.toFixed(1);

                        const cardHTML = `
                        <div class="step-result flex gap-4 ${bgHighlightClass} p-4 rounded-lg border-l-4 ${animClass}">
                            <div class="flex-shrink-0 flex items-center justify-center w-8 h-8 rounded-full bg-slate-800 text-sm border border-slate-600">
                                ${idx + 1}
                            </div>
                            <div class="flex-1">
                                <div class="flex justify-between items-start mb-1">
                                    <h3 class="mono font-bold ${statusColor}">${step.action_str}</h3>
                                    <span class="text-xs font-bold px-2 py-1 rounded border shadow-inner ${badgeColor} ${statusColor}">${icon} ${scoreMod}</span>
                                </div>
                                <p class="text-sm text-slate-300 italic mb-2">"${step.feedback}"</p>
                            </div>
                        </div>
                        `;
                        timeline.insertAdjacentHTML('beforeend', cardHTML);
                        timeline.scrollTop = timeline.scrollHeight;
                        
                        if(idx === data.step_results.length -1) {
                            setTimeout(() => showFinalState(data), 400);
                        }
                    }, delay);
                    delay += 450;
                });
                
                if (data.step_results.length === 0) {
                    setTimeout(() => showFinalState(data), 400);
                }
            }
            
            function showFinalState(data) {
                // UI Code remains virtually the same structurally for Final Status
                const timeline = document.getElementById('timeline-container');
                const badge = document.getElementById('final-score-badge');
                const scoreVal = document.getElementById('score-val');
                
                badge.classList.remove('hidden');
                scoreVal.innerText = data.final_score.toFixed(2);
                
                let verdictColorStr = 'text-red-500';
                let verdictText = 'FAILED';
                let bgBadge = 'bg-red-900/50 text-red-400';
                let borderBadge = 'border-red-700';

                if(data.final_score >= 0.8 || data.final_verdict === 'RESOLVED') {
                    verdictColorStr = 'text-green-500';
                    verdictText = 'FULLY RESOLVED';
                    bgBadge = 'bg-green-900/50 text-green-400';
                    borderBadge = 'border-green-700';
                } else if(data.final_score >= 0.5 || data.final_verdict === 'PARTIAL') {
                    verdictColorStr = 'text-yellow-500';
                    verdictText = 'PARTIAL RECOVERY';
                    bgBadge = 'bg-yellow-900/50 text-yellow-400';
                    borderBadge = 'border-yellow-700';
                }
                
                badge.className = `px-3 py-1 rounded-full text-lg shadow-inner font-bold border ${bgBadge} ${borderBadge}`;
                
                const sysState = data.final_state;
                let recHTML = '';
                if(data.friendly_rec && data.final_verdict !== 'RESOLVED') {
                    recHTML = `<div class="mt-4 p-3 bg-slate-800/80 rounded border border-indigo-500/30 shadow-inner">
                        <span class="text-sm text-slate-300">💡 Intervention Suggestions: </span>
                        <span class="font-bold text-indigo-400">${data.friendly_rec}</span>
                    </div>`;
                }

                const causeHTML = `
                <div class="mb-4 p-3 bg-slate-800/40 rounded border border-slate-600 border-l-4 border-l-indigo-500">
                    <span class="text-xs uppercase tracking-widest text-slate-400 font-bold block mb-1">🔍 Automatic Issue Signature Vector</span>
                    <span class="text-sm text-slate-200 mono">${data.root_cause || "Analyzing initial system state boundaries..."}</span>
                </div>
                `;
                
                const stateHTML = `
                <div class="step-result mt-6 bg-slate-900 border border-slate-700 p-5 rounded-lg shadow-xl relative overflow-hidden">
                    <div class="absolute inset-0 bg-gradient-to-br from-black/0 to-slate-800/50 pointer-events-none"></div>
                    <div class="relative z-10">
                        <div class="flex justify-between items-center mb-4 border-b border-slate-700 pb-2">
                            <h3 class="text-sm font-bold text-slate-300 uppercase tracking-wide">Final Evaluation Summary</h3>
                            <div class="px-3 py-1 rounded text-sm font-extrabold tracking-widest shadow-inner border ${bgBadge} ${borderBadge}">${verdictText}</div>
                        </div>
                        ${causeHTML}
                        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 text-sm mono">
                            <div class="bg-black/60 p-3 rounded-lg text-center shadow-inner border border-slate-800">
                                <p class="text-slate-500 text-xs mb-1">CPU LOAD</p>
                                <p class="font-bold text-lg ${sysState.cpu > 70 ? 'text-red-400' : 'text-green-400'}">${sysState.cpu}%</p>
                            </div>
                            <div class="bg-black/60 p-3 rounded-lg text-center shadow-inner border border-slate-800">
                                <p class="text-slate-500 text-xs mb-1">MEM USAGE</p>
                                <p class="font-bold text-lg ${sysState.memory > 70 ? 'text-red-400' : 'text-green-400'}">${sysState.memory}%</p>
                            </div>
                            <div class="bg-black/60 p-3 rounded-lg text-center shadow-inner border border-slate-800">
                                <p class="text-slate-500 text-xs mb-1">SVC STATE</p>
                                <p class="font-bold text-sm ${sysState.service_status === 'healthy' ? 'text-green-400' : 'text-red-400'}">${sysState.service_status.toUpperCase()}</p>
                            </div>
                            <div class="bg-black/60 p-3 rounded-lg text-center shadow-inner border border-slate-800">
                                <p class="text-slate-500 text-xs mb-1">EMERGENCIES</p>
                                <p class="font-bold text-lg ${sysState.active_incidents > 0 ? 'text-red-400' : 'text-green-400'}">${sysState.active_incidents}</p>
                            </div>
                        </div>
                        ${recHTML}
                    </div>
                </div>
                `;
                timeline.insertAdjacentHTML('beforeend', stateHTML);
                timeline.scrollTop = timeline.scrollHeight;
            }
            
            // MODALS INTEGRATION
            function toggleModal(id) {
                const el = document.getElementById(id);
                if(el.classList.contains('hidden')) {
                    el.classList.remove('hidden');
                    if(id === 'leaderboard-modal') fetchLeaderboard();
                    if(id === 'responses-modal') fetchTeamResponses();
                } else {
                    el.classList.add('hidden');
                }
            }

            async function fetchLeaderboard() {
                const target = document.getElementById('leaderboard-content');
                target.innerHTML = '<div class="text-center py-8 text-indigo-400 animate-pulse">Aggregating Global Matrix...</div>';
                
                try {
                    const res = await fetch(getEndpoint('leaderboard'));
                    const reqData = await res.json();
                    
                    // Comply with explicit format: {"leaderboard": [...]}
                    const list = reqData.leaderboard || [];
                    
                    if(list.length === 0) {
                        target.innerHTML = '<div class="text-center py-8 text-slate-500">No active Operator entries registered yet.</div>';
                        return;
                    }
                    
                    let html = '<div class="space-y-2">';
                    list.forEach((entry, i) => {
                        const rankColors = i === 0 ? 'text-yellow-400 bg-yellow-900/20 border-yellow-700' : (i === 1 ? 'text-slate-300 bg-slate-800/50 border-slate-600' : (i === 2 ? 'text-amber-600 bg-amber-900/20 border-amber-800' : 'text-slate-400 bg-slate-800/20 border-slate-700'));
                        const medal = i === 0 ? '🥇' : (i === 1 ? '🥈' : (i === 2 ? '🥉' : `${i+1}th`));
                        
                        html += `
                        <div class="flex items-center justify-between p-3 rounded-lg border ${rankColors} shadow-inner transition-transform hover:scale-[1.02]">
                            <div class="flex items-center gap-4">
                                <span class="font-black text-xl w-8 text-center">${medal}</span>
                                <div>
                                    <h4 class="font-bold tracking-wide">${entry.user !== 'Anonymous' ? entry.user : '👻 Anonymous Operative'}</h4>
                                </div>
                            </div>
                            <div class="font-mono font-bold text-lg bg-black/40 px-3 py-1 rounded shadow">
                                ${(entry.score * 100).toFixed(0)}%
                            </div>
                        </div>`;
                    });
                    html += "</div>";
                    target.innerHTML = html;
                    
                } catch(e) {
                    target.innerHTML = '<div class="text-red-500 text-center py-4 text-sm font-bold">Network Connection Extinguished</div>';
                }
            }

            async function fetchTeamResponses() {
                const target = document.getElementById('responses-content');
                target.innerHTML = '<div class="text-center py-8 text-blue-400 animate-pulse">Retrieving Global Event Timelines...</div>';
                
                try {
                    const res = await fetch(getEndpoint('responses'));
                    const reqData = await res.json();
                    
                    // Comply with explicit format: {"responses": [...]}
                    const list = reqData.responses || [];
                    
                    if(list.length === 0) {
                        target.innerHTML = '<div class="text-center py-8 text-slate-500">No evaluations propagated onto distributed ledger.</div>';
                        return;
                    }
                    
                    let html = '';
                    list.forEach(r => {
                        const t = new Date(r.timestamp).toLocaleTimeString();
                        let badgeColor = r.score >= 0.8 ? 'green' : (r.score >= 0.5 ? 'yellow' : 'red');
                        
                        // Parse multiline response block
                        let moves = r.response.split('\\n');
                        let movesHTML = moves.map((m, i) => `<span class="bg-indigo-900/30 border border-indigo-700 rounded px-2 py-0.5 whitespace-nowrap text-xs text-indigo-300 block mb-1 w-max shadow-inner">${i+1}. ${m}</span>`).join('');
                        
                        html += `
                        <div class="bg-black/30 border border-slate-700 rounded-lg p-4 flex gap-4 text-sm">
                            <div class="flex-shrink-0 flex flex-col gap-2 items-center min-w-[100px]">
                                <div class="w-12 h-12 rounded-full flex items-center justify-center font-bold text-lg shadow-inner bg-${badgeColor}-900/50 text-${badgeColor}-400 border border-${badgeColor}-800">
                                    ${(r.score * 10).toFixed(0)}/10
                                </div>
                                <span class="bg-slate-800 border border-slate-600 px-2 rounded text-[10px] text-slate-300 font-bold tracking-widest uppercase">${r.difficulty || 'easy'}</span>
                            </div>
                            <div class="flex-[2]">
                                <h4 class="font-bold text-slate-200 mb-1 flex items-center gap-2">
                                    <svg class="h-4 w-4 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" /></svg>
                                    ${r.user}
                                    <span class="text-xs text-slate-500 font-normal mono ml-auto">${t}</span>
                                </h4>
                                <div class="mt-2 mono flex flex-col">${movesHTML}</div>
                            </div>
                        </div>
                        `;
                    });
                    target.innerHTML = html;
                    
                } catch(e) {
                    target.innerHTML = '<div class="text-red-500 text-center py-4 text-sm font-bold">Network Integration Desync Detected.</div>';
                }
            }
            
            // UI Initialization Start
            window.onload = () => {
                setTimeout(() => generateScenario('easy'), 250);
            };
        </script>
    </body>
    </html>
    """
    return html_content

@app.get("/incident")
def get_incident(difficulty: str = "easy"):
    return INCIDENTS.get(difficulty, INCIDENTS["easy"])

@app.get("/simulate_agent")
def get_agent_solution(difficulty: str = "easy"):
    solutions = {
        "easy": ["restart service"],
        "medium": ["scale cpu", "clear memory"],
        "hard": ["diagnose", "scale cpu", "restart service", "clear memory"]
    }
    return {"actions": solutions.get(difficulty, [])}

@app.post("/evaluate")
def evaluate(data: dict = Body(...)):
    # Support backward compatibility with internal UI vs explicit HTTP format requirement strings
    actions = data.get("actions")
    if not actions:
        raw_response = data.get("response", "")
        # Safely split input by new lines ensuring empty elements are avoided
        actions = [a.strip() for a in raw_response.split('\n') if a.strip()]
        
    difficulty = data.get("difficulty", "easy")
    
    # Collaborative Identifiers Injection - Support strict spec requirements internally mapping user -> user_id
    user_id = data.get("user_id", "Anonymous")
    
    env = CloudEnv()
    env.reset(difficulty)
    result = grade_scenario(env, actions)
    
    # Validate mathematical absolute constraints specified for score properties
    score = max(0.0, min(1.0, result.get("final_score", 0.0)))
    
    # Construct Memory Payload explicit formats
    run_record = {
        "user": user_id,
        "response": "\n".join(actions) if isinstance(actions, list) else actions,
        "score": score,
        "difficulty": difficulty,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    responses_log.append(run_record)
    
    # Strictly Print Debug
    print(f"[STORED RESPONSE] User: {run_record['user']} | Response: {run_record['response']} | Score: {run_record['score']} | Time: {run_record['timestamp']}")
    
    result["status"] = "success"
    result["all_responses_count"] = len(responses_log)
    
    return result

@app.get("/responses")
def get_responses():
    """Endpoint explicitly rendering strict required map syntax formatting."""
    return {"responses": list(reversed(responses_log))[:50]}

@app.get("/leaderboard")
def get_leaderboard():
    """Returns top 5 unique user scores natively formatted explicitly mapping `user` properties."""
    best_scores = {}
    for r in responses_log:
        uid = r["user"]
        if uid not in best_scores or r["score"] > best_scores[uid]["score"]:
            best_scores[uid] = {"user": uid, "score": r["score"]}
            
    sorted_board = sorted(best_scores.values(), key=lambda x: x["score"], reverse=True)
    return {"leaderboard": sorted_board[:5]}