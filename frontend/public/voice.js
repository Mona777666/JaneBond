(function () {
  const welcomeScreen = document.getElementById("welcome-screen");
  const voiceShell = document.getElementById("voice-shell");
  const appShell = document.getElementById("app-shell");

  const voicePersonaList = document.getElementById("voice-persona-list");
  const voiceMessagesEl = document.getElementById("voice-messages");
  const voiceChatTitle = document.getElementById("voice-chat-title");
  const voiceChatGoal = document.getElementById("voice-chat-goal");
  const voiceChatPhase = document.getElementById("voice-chat-phase");
  const voiceControls = document.getElementById("voice-controls");
  const voiceMicBtn = document.getElementById("voice-mic-btn");
  const voiceStatusText = document.getElementById("voice-status-text");
  const voiceStatusEl = document.getElementById("voice-status");
  const voiceGeminiHint = document.getElementById("voice-gemini-hint");
  const voiceTtsEnabled = document.getElementById("voice-tts-enabled");
  const voicePersonaAvatar = document.getElementById("voice-persona-avatar");
  const voiceHeaderPersonaName = document.getElementById("voice-header-persona-name");
  const voiceHeaderPersonaStatus = document.getElementById("voice-header-persona-status");

  let selectedPersona = null;
  let conversation = [];
  let mediaRecorder = null;
  let audioChunks = [];
  let isRecording = false;
  let isBusy = false;
  let geminiReady = false;
  let sellerAgent = null;
  let currentAudio = null;

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  function personaInitial(name) {
    const n = (name || "?").trim();
    return n ? n.charAt(0).toUpperCase() : "?";
  }

  function updateVoiceHeader(persona) {
    if (!persona) {
      if (voicePersonaAvatar) voicePersonaAvatar.textContent = "?";
      if (voiceHeaderPersonaName) voiceHeaderPersonaName.textContent = "Válassz perszónát";
      if (voiceHeaderPersonaStatus) {
        voiceHeaderPersonaStatus.textContent = "offline";
        voiceHeaderPersonaStatus.classList.remove("online");
      }
      return;
    }
    if (voicePersonaAvatar) voicePersonaAvatar.textContent = personaInitial(persona.name);
    if (voiceHeaderPersonaName) voiceHeaderPersonaName.textContent = persona.name;
    if (voiceHeaderPersonaStatus) {
      voiceHeaderPersonaStatus.textContent = "online";
      voiceHeaderPersonaStatus.classList.add("online");
    }
  }

  function setVoiceStatus(text, ok) {
    if (!voiceStatusEl) return;
    voiceStatusEl.textContent = text;
    voiceStatusEl.className = ok === false ? "status warn" : "status ok";
  }

  async function checkVoiceHealth() {
    try {
      const res = await fetch("/api/health");
      const data = await res.json();
      geminiReady = Boolean(data.gemini);
      if (geminiReady) {
        setVoiceStatus(`v03 · ${data.voice_model || "Gemini"}`, true);
        if (voiceGeminiHint) voiceGeminiHint.classList.add("hidden");
      } else {
        setVoiceStatus("Gemini API hiányzik", false);
        if (voiceGeminiHint) {
          voiceGeminiHint.textContent =
            "Hangfelismeréshez állítsd be a GEMINI_API_KEY-et (Google AI Studio). Lásd: gemini.env.example";
          voiceGeminiHint.classList.remove("hidden");
        }
      }
    } catch {
      setVoiceStatus("Backend nem elérhető", false);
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

  async function loadVoicePersonas() {
    const res = await fetch("/api/personas");
    const personas = await res.json();
    voicePersonaList.innerHTML = "";

    const panelTitle = document.querySelector("#voice-persona-panel h2");
    if (panelTitle) panelTitle.textContent = `Perszónák (${personas.length})`;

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
      li.addEventListener("click", () => selectVoicePersona(p, li));
      voicePersonaList.appendChild(li);
    });
  }

  async function loadSellerAgent() {
    try {
      const res = await fetch("/api/seller-agent");
      sellerAgent = await res.json();
    } catch {
      sellerAgent = { name: "Kovács Anna", company: "TelkoNet" };
    }
  }

  function selectVoicePersona(persona, cardEl) {
    selectedPersona = persona;
    conversation = [];

    document.querySelectorAll("#voice-persona-list .persona-card").forEach((c) => c.classList.remove("active"));
    cardEl.classList.add("active");

    voiceChatTitle.textContent = persona.name;
    voiceChatGoal.textContent = persona.goal;
    voiceControls.classList.remove("hidden");
    updateVoiceHeader(persona);

    if (voiceChatPhase) {
      voiceChatPhase.classList.add("hidden");
      voiceChatPhase.textContent = "";
    }

    voiceMessagesEl.innerHTML = `
      <div class="empty-state">
        Hangos beszélgetés elindítva <strong>${escapeHtml(persona.name)}</strong> ügyféllel.<br>
        <strong>Tartsd nyomva a mikrofon gombot</strong> és mondd el az értékesítői mondatodat magyarul.<br>
        Az ügyfél megérti és magyarul válaszol.
      </div>
    `;
  }

  function appendVoiceMessage(role, content, labelOverride) {
    const empty = voiceMessagesEl.querySelector(".empty-state");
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
    voiceMessagesEl.appendChild(div);
    div.scrollIntoView({ behavior: "smooth", block: "end" });
  }

  function showVoiceTyping() {
    if (!selectedPersona) return null;
    const typing = document.createElement("div");
    typing.className = "message assistant typing-bubble message-enter";
    typing.dataset.typing = "true";
    typing.innerHTML = `
      <div class="label">${escapeHtml(selectedPersona.name)}</div>
      <div class="typing-indicator" aria-label="Gép válaszol...">
        <span></span><span></span><span></span>
      </div>
    `;
    voiceMessagesEl.appendChild(typing);
    voiceMessagesEl.scrollTop = voiceMessagesEl.scrollHeight;
    return typing;
  }

  function removeVoiceTyping(el) {
    if (el?.parentNode) {
      el.remove();
      return;
    }
    voiceMessagesEl.querySelector('[data-typing="true"]')?.remove();
  }

  function stopCustomerAudio() {
    if (currentAudio) {
      currentAudio.pause();
      currentAudio = null;
    }
    window.speechSynthesis?.cancel();
  }

  function pickHungarianVoice() {
    const voices = window.speechSynthesis?.getVoices() || [];
    const huOnly = voices.filter((v) => v.lang && /^hu(-hu)?$/i.test(v.lang.replace("_", "-")));
    return (
      huOnly.find((v) => /hungarian|magyar/i.test(v.name)) ||
      huOnly.find((v) => /google/i.test(v.name)) ||
      huOnly.find((v) => /microsoft/i.test(v.name)) ||
      huOnly[0] ||
      null
    );
  }

  function speakHungarianFallback(text) {
    if (!voiceTtsEnabled?.checked || !window.speechSynthesis) return;
    const huVoice = pickHungarianVoice();
    if (!huVoice) return;
    stopCustomerAudio();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.voice = huVoice;
    utterance.lang = huVoice.lang || "hu-HU";
    utterance.rate = 0.9;
    utterance.pitch = 1;
    window.speechSynthesis.speak(utterance);
  }

  async function playCustomerVoice(text, audioBase64, audioMimeType) {
    if (!voiceTtsEnabled?.checked) return;
    stopCustomerAudio();

    if (audioBase64 && audioMimeType) {
      try {
        const audio = new Audio(`data:${audioMimeType};base64,${audioBase64}`);
        currentAudio = audio;
        await audio.play();
        return;
      } catch {
        /* fallback alább */
      }
    }
    speakHungarianFallback(text);
  }

  function blobToBase64(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onloadend = () => {
        const dataUrl = reader.result || "";
        const base64 = String(dataUrl).split(",")[1] || "";
        resolve(base64);
      };
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  }

  async function sendVoiceTurn(audioBlob, mimeType) {
    if (!selectedPersona || isBusy) return;
    isBusy = true;
    voiceMicBtn.disabled = true;
    voiceStatusText.textContent = "Felismerés és válasz generálása...";

    const typing = showVoiceTyping();

    try {
      const audioBase64 = await blobToBase64(audioBlob);
      const res = await fetch("/api/voice/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          persona_id: selectedPersona.id,
          messages: conversation,
          audio_base64: audioBase64,
          mime_type: mimeType,
        }),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || res.statusText);
      }

      const data = await res.json();
      removeVoiceTyping(typing);

      conversation.push({ role: "user", content: data.transcript });
      appendVoiceMessage("user", data.transcript);

      conversation.push({ role: "assistant", content: data.content });
      appendVoiceMessage("assistant", data.content);

      if (data.sales_phase_label && voiceChatPhase) {
        voiceChatPhase.textContent = data.sales_phase_label;
        voiceChatPhase.classList.remove("hidden");
      }

      await playCustomerVoice(data.content, data.audio_base64, data.audio_mime_type);
      voiceStatusText.textContent = "Tartsd nyomva a gombot és beszélj magyarul";
    } catch (e) {
      removeVoiceTyping(typing);
      appendVoiceMessage("assistant", `Hiba: ${e.message}`, "Rendszer");
      voiceStatusText.textContent = "Hiba történt – próbáld újra";
    } finally {
      isBusy = false;
      voiceMicBtn.disabled = !geminiReady;
    }
  }

  async function startRecording() {
    if (!selectedPersona || isRecording || isBusy || !geminiReady) return;

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioChunks = [];
      const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : "audio/webm";
      mediaRecorder = new MediaRecorder(stream, { mimeType });
      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunks.push(e.data);
      };
      const recordStartedAt = Date.now();
      mediaRecorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(audioChunks, { type: mimeType });
        const durationMs = Date.now() - recordStartedAt;
        if (blob.size > 800 && durationMs >= 600) {
          await sendVoiceTurn(blob, mimeType);
        } else {
          voiceStatusText.textContent = "Túl rövid felvétel – tartsd nyomva legalább 1 másodpercig";
        }
        isRecording = false;
        voiceMicBtn.classList.remove("recording");
      };
      mediaRecorder.start();
      isRecording = true;
      voiceMicBtn.classList.add("recording");
      voiceStatusText.textContent = "Felvétel... engedd el a gombot ha kész";
    } catch {
      voiceStatusText.textContent = "Mikrofon hozzáférés szükséges a hang szimulációhoz";
    }
  }

  function stopRecording() {
    if (!isRecording || !mediaRecorder || mediaRecorder.state === "inactive") return;
    mediaRecorder.stop();
  }

  function bindMicEvents() {
    if (!voiceMicBtn) return;

    voiceMicBtn.addEventListener("mousedown", (e) => {
      e.preventDefault();
      startRecording();
    });
    voiceMicBtn.addEventListener("mouseup", stopRecording);
    voiceMicBtn.addEventListener("mouseleave", stopRecording);

    voiceMicBtn.addEventListener("touchstart", (e) => {
      e.preventDefault();
      startRecording();
    }, { passive: false });
    voiceMicBtn.addEventListener("touchend", (e) => {
      e.preventDefault();
      stopRecording();
    });
  }

  function showWelcome() {
    voiceShell?.classList.add("hidden");
    appShell?.classList.add("hidden");
    welcomeScreen?.classList.remove("hidden");
    if (isRecording) stopRecording();
    stopCustomerAudio();
  }

  document.getElementById("mode-voice-btn")?.addEventListener("click", () => {
    welcomeScreen?.classList.add("hidden");
    voiceShell?.classList.remove("hidden");
    window.JaneBondVoice?.init();
  });

  document.getElementById("back-to-welcome-voice")?.addEventListener("click", showWelcome);

  window.JaneBondVoice = {
    init() {
      if (window.JaneBondVoice._initialized) {
        checkVoiceHealth();
        return;
      }
      window.JaneBondVoice._initialized = true;
      bindMicEvents();
      if (window.speechSynthesis) {
        window.speechSynthesis.getVoices();
        window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
      }
      checkVoiceHealth();
      loadSellerAgent();
      loadVoicePersonas();
      setInterval(checkVoiceHealth, 15000);
    },
  };
})();
