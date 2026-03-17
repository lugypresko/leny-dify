const STORAGE_KEYS = {
  userId: "lenny.ui.user_id",
  conversationId: "lenny.ui.conversation_id",
  messageCounter: "lenny.ui.message_counter"
};

let pendingClarification = null;
const PROGRESS_LABELS = ["Understood", "Analyzed", "Ready", "Completed"];

const chatService = {
  async sendMessage(text) {
    const userId = getOrCreateStableId(STORAGE_KEYS.userId, "ui:user");
    const conversationId = getOrCreateStableId(STORAGE_KEYS.conversationId, "ui:conv");
    const messageCounter = nextMessageCounter();
    const idempotencyKey = `${conversationId}:msg-${String(messageCounter).padStart(4, "0")}`;

    const response = await fetch("/ui/message", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        user_id: userId,
        channel: "ui",
        message: text,
        conversation_id: conversationId,
        idempotency_key: idempotencyKey
      })
    });

    if (!response.ok) {
      throw createError("network_error", `Lenny returned ${response.status}.`);
    }

    const body = await response.json();
    return normalizeTimelineResponse(body, text);
  }
};

function getOrCreateStableId(storageKey, prefix) {
  const existing = window.localStorage.getItem(storageKey);
  if (existing) {
    return existing;
  }

  const created = `${prefix}-${Math.random().toString(36).slice(2, 10)}`;
  window.localStorage.setItem(storageKey, created);
  return created;
}

function nextMessageCounter() {
  const existing = Number.parseInt(window.localStorage.getItem(STORAGE_KEYS.messageCounter) || "0", 10);
  const next = existing + 1;
  window.localStorage.setItem(STORAGE_KEYS.messageCounter, String(next));
  return next;
}

function createError(kind, message) {
  return { kind, message };
}

function plainAssistant(text) {
  return {
    type: "assistant_message",
    text,
    timestamp: createTimestamp()
  };
}

function captureMessage(text) {
  return {
    type: "capture",
    text,
    timestamp: createTimestamp()
  };
}

function renderProgressIndicator(id) {
  return {
    type: "assistant_progress",
    id,
    stage: PROGRESS_LABELS[0],
    timestamp: createTimestamp()
  };
}

function mergedStateCard(eyebrow, title, body, continuity, actions = []) {
  const timestamp = createTimestamp();
  return {
    type: "merged_state_card",
    timestamp,
    card: {
      kind: "merged-state",
      eyebrow,
      title,
      body,
      continuity,
      actions,
      timestamp
    }
  };
}

function normalizeTimelineResponse(response, originalText) {
  if (!response || typeof response !== "object" || typeof response.assistant_text !== "string" || typeof response.primary_state !== "string") {
    throw createError("malformed_response", "Lenny returned an unexpected payload.");
  }

  const timeline = [
    captureMessage(originalText)
  ];

  const openLoops = Array.isArray(response.open_loops_snapshot)
    ? response.open_loops_snapshot.map((loop) => ({
        id: loop.id,
        title: loop.title,
        dueLabel: loop.dueLabel
      }))
    : [];
  let clarificationContext = null;

  timeline.push(plainAssistant(response.assistant_text));

  if (response.optional_card) {
    timeline.push({
      type: "merged_state_card",
      timestamp: createTimestamp(),
      card: {
        kind: mapCardKind(response.optional_card.kind),
        eyebrow: response.optional_card.eyebrow,
        title: response.optional_card.title,
        body: response.optional_card.body,
        continuity: response.optional_card.continuity,
        actions: normalizeQuickReplies(response.optional_quick_replies),
        timestamp: createTimestamp()
      }
    });
  }

  if (response.primary_state === "clarification_needed") {
    clarificationContext = {
      originalCapture: originalText,
      question: response.assistant_text
    };
  }

  return {
    timeline,
    openLoops,
    clarificationContext,
    completionStage: completionStageForPrimaryState(response.primary_state)
  };
}

function completionStageForPrimaryState(primaryState) {
  if (primaryState === "memory_saved" || primaryState === "open_loop_created") {
    return "Completed";
  }
  return "Ready";
}

function createTimestamp() {
  return new Date().toISOString();
}

function formatTimestamp(timestamp) {
  const date = new Date(timestamp);
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function timestampLabel(timestamp) {
  return formatTimestamp(timestamp);
}

function inferTitleFromMessage(text) {
  return text.trim().replace(/[.?!]\s*$/u, "");
}

function normalizeQuickReplies(replies) {
  if (!Array.isArray(replies)) {
    return [];
  }
  return replies.map((reply) => ({ label: reply, value: reply }));
}

function mapCardKind(kind) {
  if (kind === "consequence") {
    return "merged-state";
  }
  return kind;
}

function slugify(value) {
  return value.toLowerCase().replace(/[^a-z0-9\u0590-\u05ff]+/g, "-").replace(/^-|-$/g, "");
}

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function renderCard(card) {
  if (!card) {
    return "";
  }

  const actions = Array.isArray(card.actions) ? card.actions : [];

  return `
    <article class="state-card" data-card-kind="${escapeHtml(card.kind)}">
      <time class="timeline-time" datetime="${escapeHtml(card.timestamp || createTimestamp())}">${escapeHtml(
        timestampLabel(card.timestamp || createTimestamp())
      )}</time>
      <p class="card-eyebrow">${escapeHtml(card.eyebrow)}</p>
      <h2>${escapeHtml(card.title)}</h2>
      <p>${escapeHtml(card.body)}</p>
      ${card.continuity ? `<p class="continuity-pill" data-continuity="${escapeHtml(card.continuity)}">${escapeHtml(card.continuity)}</p>` : ""}
      ${
        actions.length
          ? `<div class="quick-replies">${actions
              .map(
                (reply) =>
                  `<button type="button" class="quick-reply" data-quick-reply="${escapeHtml(
                    reply.label || reply
                  )}" data-quick-reply-value="${escapeHtml(reply.value || reply)}">${escapeHtml(reply.label || reply)}</button>`
              )
              .join("")}</div>`
          : ""
      }
    </article>
  `;
}

function renderTimelineItem(item) {
  if (item.type === "capture") {
    return `
      <li class="timeline-item capture-item" data-turn-part="capture">
        <time class="timeline-time" datetime="${escapeHtml(item.timestamp)}">${escapeHtml(
          timestampLabel(item.timestamp)
        )}</time>
        <p>${escapeHtml(item.text)}</p>
      </li>
    `;
  }

  if (item.type === "assistant_message") {
    return `
      <li class="timeline-item assistant-item" data-turn-part="assistant-message">
        <time class="timeline-time" datetime="${escapeHtml(item.timestamp)}">${escapeHtml(
          timestampLabel(item.timestamp)
        )}</time>
        <p>${escapeHtml(item.text)}</p>
      </li>
    `;
  }

  if (item.type === "assistant_progress") {
    return `
      <li class="timeline-item assistant-item progress-item" data-turn-part="assistant-progress" data-progress-id="${escapeHtml(
        item.id
      )}">
        <time class="timeline-time" datetime="${escapeHtml(item.timestamp)}">${escapeHtml(
          timestampLabel(item.timestamp)
        )}</time>
        <p class="progress-copy">${escapeHtml(item.stage)}<span class="progress-dots" aria-hidden="true">...</span></p>
      </li>
    `;
  }

  return `
    <li class="timeline-item state-item">
      ${renderCard(item.card)}
    </li>
  `;
}

function renderOpenLoops(openLoops) {
  if (!openLoops.length) {
    return `
      <article class="strip-loop strip-loop-empty" data-open-loop-id="none">
        <h2>No open loops</h2>
      </article>
    `;
  }

  return openLoops
    .map(
      (loop) => `
        <article class="strip-loop" data-open-loop-id="${escapeHtml(loop.id)}">
          <h2>${escapeHtml(loop.title)}</h2>
        </article>
      `
    )
    .join("");
}

document.addEventListener("DOMContentLoaded", () => {
  const shell = document.querySelector('[data-testid="chat-shell"]');
  const form = document.getElementById("composer-form");
  const input = document.getElementById("composer-input");
  const sendButton = document.getElementById("send-button");
  const resetSessionButton = document.getElementById("reset-session-button");
  const timeline = document.getElementById("message-list");
  const retryButton = document.getElementById("retry-button");
  const openLoopsStrip = document.querySelector(".strip-items");

  let inFlight = false;
  let lastSubmittedText = "";

  if (!shell || !form || !input || !sendButton || !resetSessionButton || !timeline || !retryButton || !openLoopsStrip) {
    return;
  }

  shell.dataset.ready = "true";

  function setBusy(nextBusy) {
    inFlight = nextBusy;
    input.disabled = nextBusy;
    sendButton.disabled = nextBusy;
  }

  function setRetryVisible(visible) {
    retryButton.hidden = !visible;
  }

  function appendTimelineItems(items) {
    items.forEach((item) => {
      timeline.insertAdjacentHTML("beforeend", renderTimelineItem(item));
    });
    timeline.scrollTop = timeline.scrollHeight;
  }

  function advanceProgressState(progressId, stage) {
    const node = timeline.querySelector(`[data-progress-id="${CSS.escape(progressId)}"]`);
    if (!node) {
      return;
    }
    const label = node.querySelector(".progress-copy");
    if (!label) {
      return;
    }
    label.innerHTML = `${escapeHtml(stage)}<span class="progress-dots" aria-hidden="true">...</span>`;
  }

  function replaceProgressIndicator(progressId, items) {
    const node = timeline.querySelector(`[data-progress-id="${CSS.escape(progressId)}"]`);
    if (!node) {
      appendTimelineItems(items);
      return;
    }

    const html = items.map((item) => renderTimelineItem(item)).join("");
    node.insertAdjacentHTML("afterend", html);
    node.remove();
    timeline.scrollTop = timeline.scrollHeight;
  }

  function replaceOpenLoops(openLoops) {
    openLoopsStrip.innerHTML = renderOpenLoops(openLoops);
  }

  function resetSessionState() {
    pendingClarification = null;
    window.localStorage.removeItem(STORAGE_KEYS.userId);
    window.localStorage.removeItem(STORAGE_KEYS.conversationId);
    window.localStorage.removeItem(STORAGE_KEYS.messageCounter);
    timeline.innerHTML = "";
    replaceOpenLoops([]);
    setRetryVisible(false);
    input.value = "";
  }

  replaceOpenLoops([]);

  async function submitText(text) {
    const trimmed = text.trim();
    if (!trimmed || inFlight) {
      return;
    }

    lastSubmittedText = trimmed;
    input.value = "";
    setBusy(true);
    setRetryVisible(false);
    const progressId = `progress-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    appendTimelineItems([captureMessage(trimmed), renderProgressIndicator(progressId)]);
    window.setTimeout(() => advanceProgressState(progressId, "Analyzed"), 180);

    try {
      const normalized = await chatService.sendMessage(trimmed);
      advanceProgressState(progressId, normalized.completionStage);
      replaceProgressIndicator(progressId, normalized.timeline.slice(1));
      pendingClarification = normalized.clarificationContext;
      if (normalized.openLoops.length) {
        replaceOpenLoops(normalized.openLoops);
      } else if (!pendingClarification) {
        replaceOpenLoops([]);
      }
    } catch (error) {
      pendingClarification = null;
      advanceProgressState(progressId, "Analyzed");
      replaceProgressIndicator(progressId, [
        plainAssistant("Error"),
        {
          type: "merged_state_card",
          timestamp: createTimestamp(),
          card: {
            kind: "error",
            eyebrow: "Error",
            title: "Request failed",
            body: error && error.message ? error.message : "Lenny could not complete the request.",
            continuity: "pending",
            actions: [],
            timestamp: createTimestamp()
          }
        }
      ]);
      setRetryVisible(true);
    } finally {
      setBusy(false);
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    await submitText(input.value);
  });

  input.addEventListener("keydown", async (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      await submitText(input.value);
    }
  });

  retryButton.addEventListener("click", async () => {
    if (!lastSubmittedText || inFlight) {
      return;
    }
    await submitText(lastSubmittedText);
  });

  resetSessionButton.addEventListener("click", () => {
    if (inFlight) {
      return;
    }
    resetSessionState();
  });

  timeline.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-quick-reply]");
    if (!button || inFlight) {
      return;
    }
    const replyLabel = button.dataset.quickReply || "";
    const replyValue = button.dataset.quickReplyValue || replyLabel;
    const card = button.closest(".state-card");
    if (card) {
      const replies = card.querySelector(".quick-replies");
      if (replies) {
        replies.remove();
      }
      card.insertAdjacentHTML("beforeend", `<p class="selected-reply">Selected: ${escapeHtml(replyLabel)}</p>`);
    }
    const nextMessage = replyValue;
    pendingClarification = null;
    await submitText(nextMessage);
  });
});
