const personaList = document.getElementById("persona-list");
const messagesEl = document.getElementById("messages");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");
const sendBtn = document.getElementById("send-btn");
const chatTitle = document.getElementById("chat-title");
const chatGoal = document.getElementById("chat-goal");
const chatPhase = document.getElementById("chat-phase");
const salesPhaseBar = document.getElementById("sales-phase-bar");
const sellerAgentInfo = document.getElementById("seller-agent-info");
const statusEl = document.getElementById("status");
const sellerSuggestBtn = document.getElementById("seller-suggest-btn");
const demoTurnBtn = document.getElementById("demo-turn-btn");
const analyzeBtn = document.getElementById("analyze-btn");
const analyzeOverlay = document.getElementById("analyze-overlay");
const analyzeContent = document.getElementById("analyze-content");
const analyzeCloseBtn = document.getElementById("analyze-close-btn");
const coachingPanel = document.getElementById("coaching-panel");
const coachingHint = document.getElementById("coaching-hint");
const personaAvatar = document.getElementById("persona-avatar");
const headerPersonaName = document.getElementById("header-persona-name");
const headerPersonaStatus = document.getElementById("header-persona-status");

let selectedPersona = null;
let sellerAgent = null;
let conversation = [];
let allPhases = [];

function showCoachingHint(hint, label, intent) {
  if (!coachingPanel || !coachingHint) return;
  const labelEl = coachingPanel.querySelector(".coaching-label");
  const intentSuffix = intent ? ` · ${intent}` : "";
  if (labelEl) labelEl.textContent = (label || "Coach tipp (javasolt válasz)") + intentSuffix;
  coachingHint.textContent = hint;
  coachingPanel.classList.remove("hidden");
}

function hideCoachingHint() {
  if (!coachingPanel) return;
  coachingPanel.classList.add("hidden");
  if (coachingHint) coachingHint.textContent = "";
}

function personaInitial(name) {
  const n = (name || "?").trim();
  return n ? n.charAt(0).toUpperCase() : "?";
}

function updateHeaderPersona(persona) {
  if (!persona) {
    if (personaAvatar) personaAvatar.textContent = "?";
    if (headerPersonaName) headerPersonaName.textContent = "Válassz perszónát";
    if (headerPersonaStatus) {
      headerPersonaStatus.textContent = "offline";
      headerPersonaStatus.classList.remove("online");
    }
    return;
  }
  if (personaAvatar) personaAvatar.textContent = personaInitial(persona.name);
  if (headerPersonaName) headerPersonaName.textContent = persona.name;
  if (headerPersonaStatus) {
    headerPersonaStatus.textContent = "online";
    headerPersonaStatus.classList.add("online");
  }
}

function showTypingIndicator() {
  if (!selectedPersona) return null;
  const typing = document.createElement("div");
  typing.className = "message assistant typing-bubble message-enter";
  typing.dataset.typing = "true";
  typing.innerHTML = `
    <div class="label">${escapeHtml(selectedPersona.name)}</div>
    <div class="typing-indicator" aria-label="Gép ír...">
      <span></span><span></span><span></span>
    </div>
  `;
  messagesEl.appendChild(typing);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return typing;
}

function removeTypingIndicator(el) {
  if (el?.parentNode) {
    el.remove();
    return;
  }
  const fallback = messagesEl.querySelector('[data-typing="true"]');
  fallback?.remove();
}

function setPhaseBadge(label) {
  if (!chatPhase) return;
  if (!label) {
    chatPhase.classList.add("hidden");
    chatPhase.textContent = "";
    return;
  }
  chatPhase.textContent = label;
  chatPhase.classList.remove("hidden");
}

function renderSalesPhaseBar(phasesCompleted, currentPhase) {
  if (!salesPhaseBar || !allPhases.length) return;
  salesPhaseBar.classList.remove("hidden");
  salesPhaseBar.innerHTML = allPhases
    .map((p) => {
      let cls = "phase-step";
      if (phasesCompleted.includes(p.id)) cls += " done";
      if (p.id === currentPhase) cls += " active";
      return `<span class="${cls}" title="${p.label}">${p.label}</span>`;
    })
    .join("");
}

async function updateSalesTracker() {
  if (!selectedPersona || conversation.length === 0) {
    if (salesPhaseBar) salesPhaseBar.classList.add("hidden");
    return;
  }
  try {
    const res = await fetch("/api/seller-suggest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        persona_id: selectedPersona.id,
        messages: conversation,
      }),
    });
    if (res.ok) {
      const data = await res.json();
      renderSalesPhaseBar(data.phases_completed || [], data.phase);
      setPhaseBadge(data.phase_label);
    }
  } catch {
    /* tracker optional on error */
  }
}

async function checkHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    statusEl.textContent = `v03 · ${data.model || "szimulátor"}`;
    statusEl.className = "status ok";
  } catch {
    statusEl.textContent = "Backend nem elérhető";
    statusEl.className = "status warn";
  }
}

async function loadSellerAgent() {
  try {
    const res = await fetch("/api/seller-agent");
    sellerAgent = await res.json();
    allPhases = sellerAgent.phases || [];
  } catch {
    sellerAgent = { name: "Kovács Anna", company: "TelkoNet", title: "Telekom értékesítő", phases: [] };
    allPhases = [];
  }
}

function difficultyClass(difficulty) {
  const d = (difficulty || "").toLowerCase();
  if (/neh[eé]z/u.test(d)) return "hard";
  if (/k[oö]nny/u.test(d)) return "easy";
  return "medium";
}

function truncateText(text, maxLen = 100) {
  const t = (text || "").replace(/\s+/g, " ").trim();
  if (t.length <= maxLen) return t;
  return `${t.slice(0, maxLen).trim()}…`;
}

function renderTraits(traits) {
  if (!traits || !traits.length) return "";
  return `<div class="persona-traits">${traits
    .map((t) => `<span class="trait-chip">${escapeHtml(t)}</span>`)
    .join("")}</div>`;
}

async function loadPersonas() {
  const res = await fetch("/api/personas");
  const personas = await res.json();
  personaList.innerHTML = "";

  const panelTitle = document.querySelector("#persona-panel h2");
  if (panelTitle) {
    panelTitle.textContent = `Perszónák (${personas.length})`;
  }

  personas.forEach((p) => {
    const li = document.createElement("li");
    li.className = "persona-card";
    const badgeClass = difficultyClass(p.difficulty);
    const personalitySnippet = p.personality
      ? `<p class="persona-personality">${escapeHtml(truncateText(p.personality))}</p>`
      : "";
    li.innerHTML = `
      <h3>${escapeHtml(p.name)}</h3>
      <div class="role">${escapeHtml(p.role)}</div>
      ${personalitySnippet}
      ${renderTraits(p.traits)}
      <span class="badge badge-${badgeClass}">${escapeHtml(p.difficulty)}</span>
    `;
    li.addEventListener("click", () => selectPersona(p, li));
    personaList.appendChild(li);
  });
}

function selectPersona(persona, cardEl) {
  selectedPersona = persona;
  conversation = [];

  document.querySelectorAll(".persona-card").forEach((c) => c.classList.remove("active"));
  cardEl.classList.add("active");

  chatTitle.textContent = persona.name;
  chatGoal.textContent = persona.goal;
  chatForm.classList.remove("hidden");
  hideCoachingHint();
  setPhaseBadge(null);
  if (salesPhaseBar) salesPhaseBar.classList.add("hidden");

  if (sellerAgentInfo && sellerAgent) {
    sellerAgentInfo.textContent = `Eladó: ${sellerAgent.name} (${sellerAgent.company})`;
    sellerAgentInfo.classList.remove("hidden");
  }

  updateHeaderPersona(persona);

  messagesEl.innerHTML = `
    <div class="empty-state">
      Beszélgetés elindítva <strong>${escapeHtml(persona.name)}</strong> ügyféllel.<br>
      <strong>Te vagy az értékesítő</strong> – te kezdeményezed, az ügyfél reagál.<br>
      Az ügyfél gyanakvóan indul, és mindig az utolsó üzenetedre válaszol.
    </div>
  `;

  messageInput.focus();
}

function appendMessage(role, content, labelOverride) {
  const empty = messagesEl.querySelector(".empty-state");
  if (empty) empty.remove();

  const div = document.createElement("div");
  div.className = `message ${role} message-enter`;
  let label;
  if (labelOverride) {
    label = labelOverride;
  } else if (role === "user") {
    label = sellerAgent ? `${sellerAgent.name} (eladó)` : "Te (eladó)";
  } else {
    label = selectedPersona.name;
  }
  div.innerHTML = `<div class="label">${escapeHtml(label)}</div><div class="message-body">${escapeHtml(content)}</div>`;
  messagesEl.appendChild(div);
  div.scrollIntoView({ behavior: "smooth", block: "end" });
}

async function fetchSellerSuggestion() {
  const res = await fetch("/api/seller-suggest", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      persona_id: selectedPersona.id,
      messages: conversation,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

async function fetchCustomerReply() {
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      persona_id: selectedPersona.id,
      messages: conversation,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

function setBusy(busy) {
  sendBtn.disabled = busy;
  if (sellerSuggestBtn) sellerSuggestBtn.disabled = busy;
  if (demoTurnBtn) demoTurnBtn.disabled = busy;
  if (analyzeBtn) analyzeBtn.disabled = busy;
}

function formatCategoryDelta(catId, comparison) {
  const comp = comparison?.[catId];
  if (!comp || comp.delta === undefined) return "";
  const d = comp.delta;
  const sign = d > 0 ? "+" : "";
  const cls = d > 0 ? "delta-up" : d < 0 ? "delta-down" : "delta-same";
  return `<span class="score-delta ${cls}" title="Előző értékelés: ${comp.previous_score}/100">${sign}${d} előzőhöz képest</span>`;
}

function renderProgressCurve(curve) {
  const points = curve?.points || [];
  if (!points.length) {
    return '<p class="progress-empty">Az első értékelésed elmentve. A fejlődési görbe a következő sessionöktől jelenik meg.</p>';
  }

  const w = 620;
  const h = 200;
  const padL = 44;
  const padR = 16;
  const padT = 20;
  const padB = 36;
  const chartW = w - padL - padR;
  const chartH = h - padT - padB;
  const scores = points.map((p) => p.overall_score ?? 0);
  const min = Math.max(0, Math.min(...scores, 50) - 8);
  const max = Math.min(100, Math.max(...scores, 50) + 8);
  const range = Math.max(max - min, 1);

  const toXY = (score, i) => {
    const x = padL + (points.length === 1 ? chartW / 2 : (i / (points.length - 1)) * chartW);
    const y = padT + chartH - ((score - min) / range) * chartH;
    return { x, y };
  };

  const linePts = points.map((p, i) => {
    const { x, y } = toXY(p.overall_score ?? 0, i);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ");

  const dots = points
    .map((p, i) => {
      const { x, y } = toXY(p.overall_score ?? 0, i);
      const label = escapeHtml(p.date || `#${i + 1}`);
      const tip = escapeHtml(`${p.persona_name || ""} · ${p.overall_score}/100`);
      return `<circle class="progress-dot" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5" data-tip="${tip}"><title>${label} – ${tip}</title></circle>`;
    })
    .join("");

  const xLabels = points
    .map((p, i) => {
      const { x } = toXY(p.overall_score ?? 0, i);
      return `<text class="progress-label" x="${x.toFixed(1)}" y="${h - 8}" text-anchor="middle">${escapeHtml(p.date?.slice(5) || String(i + 1))}</text>`;
    })
    .join("");

  const yTicks = [min, min + range / 2, max]
    .map((v) => {
      const y = padT + chartH - ((v - min) / range) * chartH;
      return `<text class="progress-tick" x="8" y="${(y + 4).toFixed(1)}">${Math.round(v)}</text>`;
    })
    .join("");

  const sessionInfo = dataSavedSessionLabel(curve);
  return `
    <div class="progress-chart-wrap">
      <p class="progress-chart-sub">${sessionInfo}</p>
      <svg class="progress-chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="Fejlődési görbe összteljesítmény">
        <line x1="${padL}" y1="${padT + chartH}" x2="${w - padR}" y2="${padT + chartH}" class="progress-axis" />
        <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + chartH}" class="progress-axis" />
        ${yTicks}
        <polyline class="progress-line" points="${linePts}" />
        ${dots}
        ${xLabels}
      </svg>
    </div>
  `;
}

function dataSavedSessionLabel(curve) {
  const n = curve?.total_sessions || 0;
  if (n <= 1) return `${n}. mentett értékelés – a görbe a következő sessionökkel bővül.`;
  return `${n} mentett értékelés – összteljesítmény alakulása`;
}

function renderAnalyzeReport(data) {
  const cats = data.categories || [];
  const metrics = data.metrics || {};
  const summary = data.summary || {};
  const comparison = data.category_comparison || {};
  const saved = data.saved_evaluation || {};

  let html = "";
  if (saved.session_number) {
    html += `<div class="analyze-saved-banner">Értékelés elmentve (#${saved.session_number}) · ${escapeHtml((saved.timestamp || "").slice(0, 16).replace("T", " "))}</div>`;
  }

  html += '<div class="analyze-section"><h3>Kategóriák (0–100)</h3>';
  cats.forEach((c) => {
    const deltaHtml = formatCategoryDelta(c.id, comparison);
    html += `
      <div class="category-row">
        <div class="category-header">
          <span class="category-name">${escapeHtml(c.name)}</span>
          <span class="category-score-wrap">
            <span class="category-score">${c.score}/100</span>
            ${deltaHtml}
          </span>
        </div>
        <div class="progress-bar"><div class="progress-fill" style="width:${c.score}%"></div></div>
        <div class="category-detail"><strong>Indoklás:</strong> ${escapeHtml(c.justification)}</div>
        <div class="category-detail"><strong>Javaslat:</strong> ${escapeHtml(c.improvement)}</div>
      </div>
    `;
  });
  html += "</div>";

  html += '<div class="analyze-section"><h3>Mérőszámok</h3><div class="metrics-grid">';
  const metricItems = [
    ["Nyitott kérdések", metrics.open_questions],
    ["Zárt kérdések", metrics.closed_questions],
    ["Feltáró kérdések", metrics.probing_questions],
    ["Összefoglalások", metrics.summaries],
    ["Problémák felismerése", `${metrics.pain_point_recognition_pct}%`],
    ["Beszédarány (eladó)", `${metrics.talk_ratio_pct}%`],
  ];
  metricItems.forEach(([label, val]) => {
    html += `<div class="metric-card"><div class="metric-value">${val ?? 0}</div><div class="metric-label">${escapeHtml(label)}</div></div>`;
  });
  html += "</div></div>";

  html += '<div class="analyze-section"><h3>ERŐSSÉGEK</h3><ul class="summary-list">';
  (summary.strengths || []).forEach((s) => {
    html += `<li>${escapeHtml(s)}</li>`;
  });
  html += "</ul></div>";

  html += '<div class="analyze-section"><h3>FEJLESZTENDŐ TERÜLETEK</h3><ul class="summary-list">';
  (summary.areas_for_improvement || []).forEach((s) => {
    html += `<li>${escapeHtml(s)}</li>`;
  });
  html += "</ul></div>";

  html += `<div class="analyze-section"><h3>KÖVETKEZŐ GYAKORLÁSI CÉL</h3><p>${escapeHtml(summary.next_practice_goal || "")}</p></div>`;

  html += '<div class="analyze-section progress-section"><h3>Fejlődési görbe</h3>';
  html += renderProgressCurve(data.progress_curve || {});
  html += "</div>";

  analyzeContent.innerHTML = html;
  analyzeOverlay.classList.remove("hidden");
}

async function runAnalyze() {
  if (!selectedPersona || conversation.length < 2) {
    alert("Legalább 2 üzenet kell az értékeléshez (egy eladó + egy ügyfél).");
    return;
  }
  setBusy(true);
  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        persona_id: selectedPersona.id,
        messages: conversation,
      }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || res.statusText);
    }
    const data = await res.json();
    renderAnalyzeReport(data);
  } catch (e) {
    alert(`Értékelés hiba: ${e.message}`);
  } finally {
    setBusy(false);
  }
}

sellerSuggestBtn?.addEventListener("click", async () => {
  if (!selectedPersona) return;
  setBusy(true);
  try {
    const data = await fetchSellerSuggestion();
    messageInput.value = data.content;
    setPhaseBadge(data.phase_label);
    renderSalesPhaseBar(data.phases_completed || [], data.phase);
    showCoachingHint(data.content, `Eladó agent – ${data.phase_label}`);
    messageInput.focus();
  } catch (e) {
    showCoachingHint(`Hiba: ${e.message}`, "Eladó agent");
  } finally {
    setBusy(false);
  }
});

demoTurnBtn?.addEventListener("click", async () => {
  if (!selectedPersona) return;
  setBusy(true);
  try {
    const sellerData = await fetchSellerSuggestion();
    conversation.push({ role: "user", content: sellerData.content });
    appendMessage("user", sellerData.content);
    setPhaseBadge(sellerData.phase_label);
    renderSalesPhaseBar(sellerData.phases_completed || [], sellerData.phase);

    const typing = showTypingIndicator();

    const customerData = await fetchCustomerReply();
    removeTypingIndicator(typing);
    conversation.push({ role: "assistant", content: customerData.content });
    appendMessage("assistant", customerData.content);
    if (customerData.coaching_hint) {
      showCoachingHint(customerData.coaching_hint, null, customerData.intent);
    }
    if (customerData.sales_phase_label) setPhaseBadge(customerData.sales_phase_label);
    await updateSalesTracker();
  } catch (e) {
    removeTypingIndicator();
    appendMessage("assistant", `Hiba: ${e.message}`);
    if (conversation.length && conversation[conversation.length - 1].role === "user") {
      conversation.pop();
    }
  } finally {
    setBusy(false);
    messageInput.focus();
  }
});

chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = messageInput.value.trim();
  if (!text || !selectedPersona) return;

  messageInput.value = "";
  setBusy(true);

  conversation.push({ role: "user", content: text });
  appendMessage("user", text);
  await updateSalesTracker();

  const typing = showTypingIndicator();

  try {
    const data = await fetchCustomerReply();
    removeTypingIndicator(typing);
    conversation.push({ role: "assistant", content: data.content });
    appendMessage("assistant", data.content);
    if (data.coaching_hint) {
      showCoachingHint(data.coaching_hint, null, data.intent);
    }
    if (data.sales_phase_label) setPhaseBadge(data.sales_phase_label);
    await updateSalesTracker();
  } catch (e) {
    removeTypingIndicator(typing);
    appendMessage("assistant", `Hiba: ${e.message}`);
    conversation.pop();
  } finally {
    setBusy(false);
    messageInput.focus();
  }
});

analyzeBtn?.addEventListener("click", runAnalyze);
analyzeCloseBtn?.addEventListener("click", () => analyzeOverlay.classList.add("hidden"));
analyzeOverlay?.addEventListener("click", (e) => {
  if (e.target === analyzeOverlay) analyzeOverlay.classList.add("hidden");
});

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

const welcomeScreen = document.getElementById("welcome-screen");
const appShell = document.getElementById("app-shell");
let chatModeInitialized = false;

function showWelcomeFromChat() {
  appShell?.classList.add("hidden");
  welcomeScreen?.classList.remove("hidden");
}

function initChatMode() {
  if (chatModeInitialized) {
    checkHealth();
    return;
  }
  chatModeInitialized = true;
  checkHealth();
  loadSellerAgent();
  loadPersonas();
  setInterval(checkHealth, 15000);
}

document.getElementById("mode-chat-btn")?.addEventListener("click", () => {
  welcomeScreen?.classList.add("hidden");
  appShell?.classList.remove("hidden");
  initChatMode();
});

document.getElementById("back-to-welcome-chat")?.addEventListener("click", showWelcomeFromChat);
