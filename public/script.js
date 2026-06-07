const PIPELINE_NODES = [
    { id: "research", label: "Research & Fact-Checking", output_key: null },
    { id: "pestel", label: "PESTEL Analysis", output_key: "pestel_analysis" },
    { id: "porters", label: "Porter's Five Forces", output_key: "porters_analysis" },
    { id: "efe_matrix", label: "External Factor Evaluation (EFE)", output_key: "efe_matrix" },
    { id: "vrio", label: "VRIO Internal Analysis", output_key: "vrio_analysis" },
    { id: "value_chain", label: "Value Chain Analysis", output_key: "value_chain_analysis" },
    { id: "ife_matrix", label: "Internal Factor Evaluation (IFE)", output_key: "ife_matrix" },
    { id: "swot_builder", label: "SWOT Formulation (Top Factors)", output_key: "swot_matrix" },
    { id: "summary", label: "Executive Strategic Summary", output_key: "strategic_summary" },
    { id: "tows", label: "TOWS Strategy Matching", output_key: "tows_strategies" },
    { id: "objectives", label: "SMART Objectives Definition", output_key: "strategic_objectives" },
    { id: "implementation", label: "Implementation Roadmap", output_key: "implementation_roadmap" },
    { id: "assembler", label: "Final Report Compilation", output_key: "final_strategic_plan" }
];

document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('strategyForm');
    const generateBtn = document.getElementById('generateBtn');
    const outputSection = document.getElementById('outputSection');
    const stepperContainer = document.getElementById('stepperContainer');
    const pipelineStatus = document.getElementById('pipelineStatus');
    const finalActions = document.getElementById('finalActions');

    // Initialize UI Stepper
    function initStepper() {
        stepperContainer.innerHTML = '';
        PIPELINE_NODES.forEach(node => {
            const el = document.createElement('div');
            el.className = 'step-item pending';
            el.id = `step-${node.id}`;
            
            const contentHTML = `
                <div class="step-indicator">
                    <span class="icon">⏳</span>
                </div>
                <div class="step-content">
                    <div class="step-title">${node.label}</div>
                    <div class="step-actions" id="actions-${node.id}"></div>
                </div>
            `;
            el.innerHTML = contentHTML;
            stepperContainer.appendChild(el);
        });
    }

    let stepStartTimes = {};

    function updateStepStatus(nodeId, status, filePaths = {}, attempt = null) {
        const stepEl = document.getElementById(`step-${nodeId}`);
        if (!stepEl) return;
        
        stepEl.className = `step-item ${status}`;
        const iconSpan = stepEl.querySelector('.icon');
        const titleEl = stepEl.querySelector('.step-title');
        const nodeDef = PIPELINE_NODES.find(n => n.id === nodeId);
        
        if (status === 'running') {
            iconSpan.innerText = '🔄';
            stepStartTimes[nodeId] = Date.now();
            titleEl.innerText = nodeDef.label;
        }
        else if (status === 'validating') {
            iconSpan.innerText = '🧐';
            stepEl.className = 'step-item running'; // Keep background active
            titleEl.innerText = `${nodeDef.label} (Validating Attempt ${attempt}...)`;
        }
        else if (status === 'completed') {
            iconSpan.innerText = '✅';
            titleEl.innerText = nodeDef.label;
            
            // Calculate and show elapsed time
            if (stepStartTimes[nodeId]) {
                const elapsedStr = ((Date.now() - stepStartTimes[nodeId]) / 1000).toFixed(1);
                titleEl.innerHTML = `${nodeDef.label} <span class="timer-badge">⏱️ ${elapsedStr}s</span>`;
            }
        }
        else if (status === 'error') {
            iconSpan.innerText = '❌';
            titleEl.innerText = nodeDef.label;
        }

        // Add download button if output file is provided
        if (status === 'completed' && nodeDef && nodeDef.output_key) {
            const filepath = filePaths[nodeDef.output_key];
            if (filepath) {
                const actionsContainer = document.getElementById(`actions-${nodeId}`);
                actionsContainer.innerHTML = `<a href="/api/download?filepath=${encodeURIComponent(filepath)}" target="_blank" class="download-link">📥 Download .md</a>`;
            }
        }
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const companyName = document.getElementById('companyName').value.trim();
        const contextText = document.getElementById('contextText').value.trim();
        const enableValidation = document.getElementById('enableValidation').checked;
        if (!companyName || !contextText) return;

        const errorActions = document.getElementById('errorActions');
        const errorDescription = document.getElementById('errorDescription');
        
        // UI Reset
        generateBtn.disabled = true;
        generateBtn.textContent = 'Pipeline Running...';
        outputSection.style.display = 'block';
        finalActions.style.opacity = '0.5';
        finalActions.style.pointerEvents = 'none';
        document.getElementById('downloadMasterBtn').style.opacity = '0.5';
        if(errorActions) errorActions.style.display = 'none';
        pipelineStatus.textContent = 'Running...';
        pipelineStatus.className = 'status-badge running';
        stepStartTimes = {};
        initStepper();

        try {
            // Initiate SSE
            const response = await fetch('/api/generate_stream', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ company_name: companyName, context_text: contextText, enable_validation: enableValidation })
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.detail || 'Failed to start pipeline.');
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            
            // Set first node to running
            if (PIPELINE_NODES.length > 0) updateStepStatus(PIPELINE_NODES[0].id, 'running');

            let currentNodeIdx = 0;

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;
                
                const chunk = decoder.decode(value, { stream: true });
                const lines = chunk.split('\n');
                
                for (let line of lines) {
                    if (line.startsWith('data: ')) {
                        const dataStr = line.replace('data: ', '').trim();
                        if (!dataStr) continue;
                        
                        try {
                            const data = JSON.parse(dataStr);
                            
                            if (data.error) {
                                throw new Error(data.error);
                            }
                            
                            if (data.status === 'finished') {
                                pipelineStatus.textContent = 'Completed';
                                pipelineStatus.className = 'status-badge success';
                                finalActions.style.opacity = '1';
                                finalActions.style.pointerEvents = 'auto';
                                
                                const dlBtn = document.getElementById('downloadMasterBtn');
                                if (dlBtn && data.final_file) {
                                    dlBtn.href = `/api/download?filepath=${encodeURIComponent(data.final_file)}`;
                                    dlBtn.style.opacity = '1';
                                }
                                break;
                            }
                            
                            if (data.node && data.status === 'validating') {
                                updateStepStatus(data.node, 'validating', {}, data.attempt);
                            }
                            else if (data.node) {
                                // Mark current as complete
                                updateStepStatus(data.node, 'completed', data.files);
                                
                                // Find next node and set it to running
                                const nodeIdx = PIPELINE_NODES.findIndex(n => n.id === data.node);
                                if (nodeIdx >= 0 && nodeIdx + 1 < PIPELINE_NODES.length) {
                                    currentNodeIdx = nodeIdx + 1;
                                    updateStepStatus(PIPELINE_NODES[currentNodeIdx].id, 'running');
                                }
                            }
                        } catch (e) {
                            console.error("JSON parse error on stream chunk:", e);
                        }
                    }
                }
            }
        } catch (error) {
            console.error('Pipeline Error:', error);
            pipelineStatus.textContent = 'Error';
            pipelineStatus.className = 'status-badge error';
            
            // Mark the currently running step as error
            if (PIPELINE_NODES[currentNodeIdx]) {
                updateStepStatus(PIPELINE_NODES[currentNodeIdx].id, 'error');
            }
            
            if (errorActions && errorDescription) {
                errorDescription.textContent = error.message;
                errorActions.style.display = 'block';
            } else {
                alert(`Pipeline Error: ${error.message}`);
            }
        } finally {
            generateBtn.disabled = false;
            generateBtn.textContent = 'Start Pipeline';
        }
    });

    const retryBtn = document.getElementById('retryBtn');
    if (retryBtn) {
        retryBtn.addEventListener('click', () => {
            document.getElementById('errorActions').style.display = 'none';
            form.dispatchEvent(new Event('submit'));
        });
    }
});
