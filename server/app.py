from fastapi import FastAPI, Body, Request
from fastapi.responses import HTMLResponse
import random
from environment import CloudEnv
from grader import grade_scenario

app = FastAPI(title="CloudOps Training Simulator")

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
            }
            
            .glow-btn:hover { box-shadow: 0 0 15px rgba(99, 102, 241, 0.6); transform: translateY(-1px); }
            .transition-all { transition: all 0.2s ease-in-out; }
            
            /* Custom Scrollbar */
            ::-webkit-scrollbar { width: 8px; }
            ::-webkit-scrollbar-track { background: transparent; }
            ::-webkit-scrollbar-thumb { background: #475569; border-radius: 4px; }
            ::-webkit-scrollbar-thumb:hover { background: #64748b; }
            
            .step-result {
                animation: slideIn 0.3s ease-out forwards;
                opacity: 0;
            }
            
            @keyframes slideIn {
                from { transform: translateX(-10px); opacity: 0; }
                to { transform: translateX(0); opacity: 1; }
            }
        </style>
    </head>
    <body class="min-h-screen flex items-center justify-center p-6 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-slate-900 via-[#0f172a] to-black">
        
        <div class="max-w-5xl w-full grid grid-cols-1 lg:grid-cols-12 gap-6">
            
            <!-- Left Side: Controls & Input -->
            <div class="lg:col-span-5 flex flex-col gap-6">
                <!-- Header -->
                <div class="glass-panel rounded-2xl p-6 text-center">
                    <h1 class="text-3xl font-extrabold bg-clip-text text-transparent bg-gradient-to-r from-indigo-400 to-purple-400 mb-2">CloudOps Simulator</h1>
                    <p class="text-slate-400 text-sm">OpenEnv Incident Response Training</p>
                </div>

                <!-- Scenario Controls -->
                <div class="glass-panel rounded-2xl p-6 flex flex-col gap-4">
                    <div class="flex justify-between items-center mb-2">
                        <h2 class="text-lg font-semibold border-b border-indigo-500/30 pb-1 inline-block">1. Select Difficulty</h2>
                    </div>
                    <div class="flex gap-2">
                        <button onclick="generateScenario('easy')" class="flex-1 py-2 rounded bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30 transition-all font-semibold text-sm">EASY</button>
                        <button onclick="generateScenario('medium')" class="flex-1 py-2 rounded bg-yellow-500/20 text-yellow-400 border border-yellow-500/30 hover:bg-yellow-500/30 transition-all font-semibold text-sm">MEDIUM</button>
                        <button onclick="generateScenario('hard')" class="flex-1 py-2 rounded bg-red-500/20 text-red-400 border border-red-500/30 hover:bg-red-500/30 transition-all font-semibold text-sm">HARD</button>
                    </div>
                    
                    <div id="incident-box" class="mt-2 bg-black/40 rounded-lg p-4 border-l-4 border-slate-600 min-h-[100px] hidden">
                        <span id="incident-badge" class="text-xs font-bold px-2 py-1 rounded bg-slate-700 text-white mb-2 inline-block"></span>
                        <p id="incident-text" class="mono text-slate-300 text-sm leading-relaxed"></p>
                    </div>
                </div>

                <!-- Input Area -->
                <div class="glass-panel rounded-2xl p-6 flex flex-col gap-4 relative">
                    <h2 class="text-lg font-semibold border-b border-indigo-500/30 pb-1">2. Operator Response</h2>
                    <p class="text-xs text-slate-400">Enter actions line by line (e.g. diagnose, scale cpu, restart service)</p>
                    <textarea id="action-input" class="w-full h-32 bg-black/40 border border-slate-700 rounded-lg p-3 text-slate-200 mono text-sm focus:outline-none focus:border-indigo-500 transition-colors" placeholder="Waiting for scenario..."></textarea>
                    
                    <div class="flex gap-3 mt-2">
                        <button id="eval-btn" onclick="evaluateActions()" class="flex-[2] bg-indigo-600 hover:bg-indigo-500 text-white font-bold py-3 rounded-lg shadow-lg glow-btn transition-all disabled:opacity-50 disabled:cursor-not-allowed">
                            Execute & Evaluate
                        </button>
                        <button id="agent-btn" onclick="runAI()" class="flex-1 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-bold py-3 rounded-lg shadow-lg glow-btn transition-all disabled:opacity-50 disabled:cursor-not-allowed flex justify-center items-center gap-2">
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
                            AI Agent
                        </button>
                    </div>
                </div>
            </div>

            <!-- Right Side: Evaluation Timeline -->
            <div class="lg:col-span-7 glass-panel rounded-2xl p-6 flex flex-col items-center">
                <h2 class="text-xl font-bold w-full border-b border-slate-700 pb-3 mb-6 flex justify-between items-center">
                    Evaluation Timeline
                    <span id="final-score-badge" class="px-3 py-1 bg-slate-800 rounded-full text-indigo-400 text-lg shadow-inner hidden">Score: <span id="score-val" class="font-bold">0.00</span></span>
                </h2>
                
                <div id="timeline-container" class="w-full flex-1 overflow-y-auto pr-2 space-y-4">
                    <div class="text-center text-slate-500 mt-10 italic w-full">Deploy actions to see real-time state analysis...</div>
                </div>
            </div>
            
        </div>

        <script>
            let currentDifficulty = null;

            async function generateScenario(difficulty) {
                currentDifficulty = difficulty;
                const incidentBox = document.getElementById('incident-box');
                const badge = document.getElementById('incident-badge');
                const text = document.getElementById('incident-text');
                
                incidentBox.classList.remove('hidden');
                badge.innerText = difficulty.toUpperCase() + ' INCIDENT';
                
                // Color mapping
                badge.className = 'text-xs font-bold px-2 py-1 rounded mb-2 inline-block text-white ';
                if(difficulty === 'easy') badge.classList.add('bg-green-600');
                if(difficulty === 'medium') badge.classList.add('bg-yellow-600');
                if(difficulty === 'hard') badge.classList.add('bg-red-600');

                text.innerHTML = '<span class="animate-pulse">Connecting to cluster...</span>';
                document.getElementById('timeline-container').innerHTML = '';
                document.getElementById('final-score-badge').classList.add('hidden');
                document.getElementById('action-input').value = '';

                try {
                    const res = await fetch(`/incident?difficulty=${difficulty}`);
                    const data = await res.json();
                    text.innerText = `> ${data.text}`;
                } catch(e) {
                    text.innerText = "> Failed to fetch incident schema.";
                }
            }

            async function evaluateActions(customActions = null) {
                if(!currentDifficulty) {
                    alert("Select a scenario first.");
                    return;
                }
                
                let actionsInput = document.getElementById('action-input').value;
                if(customActions) actionsInput = customActions;
                
                const actions = actionsInput.split('\\n').filter(a => a.trim() !== '');
                if(actions.length === 0) return;

                const timeline = document.getElementById('timeline-container');
                timeline.innerHTML = '<div class="text-center"><svg class="animate-spin h-6 w-6 text-indigo-500 mx-auto" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg></div>';

                try {
                    const res = await fetch("/evaluate", {
                        method: "POST",
                        headers: {"Content-Type": "application/json"},
                        body: JSON.stringify({
                            actions: actions,
                            difficulty: currentDifficulty
                        })
                    });
                    
                    const data = await res.json();
                    renderTimeline(data);
                    
                } catch(e) {
                    timeline.innerHTML = '<div class="text-red-500 text-center">Evaluation engine offline.</div>';
                }
            }
            
            async function runAI() {
                if(!currentDifficulty) {
                    alert("Select a scenario first for the Agent to solve.");
                    return;
                }
                
                document.getElementById('action-input').value = "Initializing Agent Simulator...";
                
                try {
                    const res = await fetch(`/simulate_agent?difficulty=${currentDifficulty}`);
                    const data = await res.json();
                    
                    document.getElementById('action-input').value = data.actions.join('\\n');
                    
                    // Delay to simulate processing then evaluate
                    setTimeout(() => evaluateActions(data.actions.join('\\n')), 800);
                    
                } catch(e) {
                    console.error(e);
                }
            }

            function renderTimeline(data) {
                const timeline = document.getElementById('timeline-container');
                timeline.innerHTML = '';
                
                let delay = 0;
                
                data.step_results.forEach((step, idx) => {
                    setTimeout(() => {
                        let statusColor = 'text-slate-400';
                        let badgeColor = 'bg-slate-700/50 border-slate-600';
                        let icon = '⚪';
                        
                        if(step.is_correct) {
                            statusColor = 'text-green-400';
                            badgeColor = 'bg-green-900/30 border-green-700';
                            icon = '✅';
                        } else if(step.is_partial) {
                            statusColor = 'text-yellow-400';
                            badgeColor = 'bg-yellow-900/30 border-yellow-700';
                            icon = '⚠️';
                        } else if(step.score_change < 0) {
                            statusColor = 'text-red-400';
                            badgeColor = 'bg-red-900/30 border-red-700';
                            icon = '❌';
                        }
                        
                        const scoreMod = step.score_change > 0 ? `+${step.score_change.toFixed(1)}` : step.score_change.toFixed(1);

                        const cardHTML = `
                        <div class="step-result flex gap-4 bg-black/30 p-4 rounded-lg border-l-4 border-indigo-500/50">
                            <div class="flex-shrink-0 flex items-center justify-center w-8 h-8 rounded-full bg-slate-800 text-sm">
                                ${idx + 1}
                            </div>
                            <div class="flex-1">
                                <div class="flex justify-between items-start mb-1">
                                    <h3 class="mono font-bold text-slate-200">${step.action_str}</h3>
                                    <span class="text-xs font-bold px-2 py-1 rounded border ${badgeColor} ${statusColor}">${icon} ${scoreMod}</span>
                                </div>
                                <p class="text-sm text-slate-400">${step.feedback}</p>
                            </div>
                        </div>
                        `;
                        timeline.insertAdjacentHTML('beforeend', cardHTML);
                        timeline.scrollTop = timeline.scrollHeight;
                        
                        // Show final state if this is the last item
                        if(idx === data.step_results.length -1) {
                            setTimeout(() => showFinalState(data), 400);
                        }
                    }, delay);
                    delay += 400; // staggered animation
                });
            }
            
            function showFinalState(data) {
                const timeline = document.getElementById('timeline-container');
                const badge = document.getElementById('final-score-badge');
                const scoreVal = document.getElementById('score-val');
                
                badge.classList.remove('hidden');
                scoreVal.innerText = data.final_score.toFixed(2);
                
                if(data.final_score >= 0.8) badge.className = 'px-3 py-1 bg-green-900/50 rounded-full text-green-400 text-lg shadow-inner font-bold border border-green-700';
                else if(data.final_score >= 0.5) badge.className = 'px-3 py-1 bg-yellow-900/50 rounded-full text-yellow-400 text-lg shadow-inner font-bold border border-yellow-700';
                else badge.className = 'px-3 py-1 bg-red-900/50 rounded-full text-red-400 text-lg shadow-inner font-bold border border-red-700';
                
                const sysState = data.final_state;
                const stateHTML = `
                <div class="step-result mt-6 bg-slate-800/50 p-4 rounded-lg border border-slate-700">
                    <h3 class="text-sm font-bold text-slate-300 mb-2 uppercase tracking-wide">Final System State Analysis</h3>
                    <div class="grid grid-cols-2 gap-3 text-sm mono">
                        <div class="bg-black/40 p-2 rounded flex justify-between"><span>CPU:</span> <span class="${sysState.cpu > 70 ? 'text-red-400' : 'text-green-400'}">${sysState.cpu}%</span></div>
                        <div class="bg-black/40 p-2 rounded flex justify-between"><span>MEM:</span> <span class="${sysState.memory > 70 ? 'text-red-400' : 'text-green-400'}">${sysState.memory}%</span></div>
                        <div class="bg-black/40 p-2 rounded flex justify-between"><span>SERVICE:</span> <span class="${sysState.service_status === 'healthy' ? 'text-green-400' : 'text-red-400'}">${sysState.service_status.toUpperCase()}</span></div>
                        <div class="bg-black/40 p-2 rounded flex justify-between"><span>ALERTS:</span> <span class="${sysState.active_incidents > 0 ? 'text-red-400' : 'text-green-400'}">${sysState.active_incidents}</span></div>
                    </div>
                </div>
                `;
                timeline.insertAdjacentHTML('beforeend', stateHTML);
                timeline.scrollTop = timeline.scrollHeight;
            }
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
    # Mock AI Agent resolving the task perfectly
    solutions = {
        "easy": ["restart service"],
        "medium": ["scale cpu", "clear memory"],
        "hard": ["diagnose", "scale cpu", "restart service", "clear memory"]
    }
    return {"actions": solutions.get(difficulty, [])}

@app.post("/evaluate")
def evaluate(data: dict = Body(...)):
    actions = data.get("actions", [])
    difficulty = data.get("difficulty", "easy")
    
    # Initialize environment specifically for this evaluation
    env = CloudEnv()
    env.reset(difficulty)
    
    # Grade the full sequence of actions
    result = grade_scenario(env, actions)
    return result