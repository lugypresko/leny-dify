const SEEDED_OPEN_LOOPS = [
  {
    id: "call-dana-tomorrow",
    title: "Call Dana tomorrow"
  }
];

const STORAGE_KEYS = {
  userId: "lenny.ui.user_id",
  conversationId: "lenny.ui.conversation_id",
  messageCounter: "lenny.ui.message_counter"
};

let pendingClarification = null;

const chatService = {
  async sendMessage(text) {
    const userId = getOrCreateStableId(STORAGE_KEYS.userId, "ui:user");
    const conversationId = getOrCreateStableId(STORAGE_KEYS.conversationId, "ui:conv");
    const messageCounter = nextMessageCounter();
    const idempotencyKey = `${conversationId}:msg-${String(messageCounter).padStart(4, "0")}`;

    const response = await fetch("/ingest-message", {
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
  if (!response || typeof response !== "object" || !response.result || typeof response.result.response !== "string") {
    throw createError("malformed_response", "Lenny returned an unexpected payload.");
  }

  const timeline = [
    {
      type: "capture",
      text: originalText,
      timestamp: createTimestamp()
    }
  ];

  const openLoops = [];
  const normalizedResponse = response.result.response;
  let clarificationContext = null;

  if (response.verdict === "STORE") {
    timeline.push(plainAssistant("Saved"));
    timeline.push(
      mergedStateCard(
        "Memory saved",
        inferTitleFromMessage(originalText),
        normalizedResponse,
        "known"
      )
    );
  } else if (response.verdict === "CLARIFY") {
    timeline.push(plainAssistant("Clarification needed"));
    timeline.push(
      mergedStateCard(
        "Clarification needed",
        response.clarification?.question || "More detail needed",
        normalizedResponse,
        "pending",
        guessClarificationActions(response.clarification?.question || normalizedResponse)
      )
    );
    clarificationContext = {
      originalCapture: originalText,
      question: response.clarification?.question || normalizedResponse
    };
  } else if (response.verdict === "EXECUTE" && response.intent === "open_loop_create") {
    timeline.push(plainAssistant("Open loop created"));
    timeline.push(
      mergedStateCard(
        "Open loop created",
        inferTitleFromMessage(originalText),
        normalizedResponse,
        "open"
      )
    );
    openLoops.push({
      id: slugify(originalText),
      title: inferTitleFromMessage(originalText)
    });
  } else if (response.verdict === "RESPOND" && response.intent === "memory_query") {
    timeline.push(plainAssistant(normalizedResponse));
    timeline.push(
      mergedStateCard(
        "Memory recalled",
        normalizedResponse,
        "This answer came from stored memory.",
        normalizedResponse === "No stored answer yet." ? "pending" : "known"
      )
    );
  } else if (response.verdict === "RESPOND" && response.intent === "open_loop_query") {
    timeline.push(plainAssistant(normalizedResponse));
    extractOpenLoopTitles(normalizedResponse).forEach((title) => {
      openLoops.push({ id: slugify(title), title });
    });
  } else {
    timeline.push(plainAssistant(normalizedResponse));
  }

  return {
    timeline,
    openLoops,
    clarificationContext
  };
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

function guessClarificationActions(question) {
  const lowered = question.toLowerCase();
  if (lowered.startsWith("when ")) {
    return [
      { label: "Tomorrow", value: "tomorrow" },
      { label: "Afternoon", value: "today at 15:00" }
    ];
  }
  if (lowered.includes("when should")) {
    return [
      { label: "Tomorrow", value: "tomorrow" },
      { label: "Afternoon", value: "today at 15:00" }
    ];
  }
  return [];
}

function extractOpenLoopTitles(text) {
  if (!text.startsWith("Open: ")) {
    return [];
  }
  return text
    .slice("Open: ".length)
    .split(";")
    .map((part) => part.trim())
    .filter(Boolean);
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
  const timeline = document.getElementById("message-list");
  const retryButton = document.getElementById("retry-button");
  const openLoopsStrip = document.querySelector(".strip-items");

  let inFlight = false;
  let lastSubmittedText = "";

  if (!shell || !form || !input || !sendButton || !timeline || !retryButton || !openLoopsStrip) {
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

  function replaceOpenLoops(openLoops) {
    openLoopsStrip.innerHTML = renderOpenLoops(openLoops);
  }

  replaceOpenLoops(SEEDED_OPEN_LOOPS);

  async function submitText(text) {
    const trimmed = text.trim();
    if (!trimmed || inFlight) {
      return;
    }

    lastSubmittedText = trimmed;
    input.value = "";
    setBusy(true);
    setRetryVisible(false);

    try {
      const normalized = await chatService.sendMessage(trimmed);
      appendTimelineItems(normalized.timeline);
      pendingClarification = normalized.clarificationContext;
      if (normalized.openLoops.length) {
        replaceOpenLoops(normalized.openLoops);
      } else if (!pendingClarification) {
        replaceOpenLoops([]);
      }
    } catch (error) {
      pendingClarification = null;
      appendTimelineItems([
        {
          type: "capture",
          text: trimmed,
          timestamp: createTimestamp()
        },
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
    const nextMessage = composeClarificationReply(pendingClarification, replyValue);
    pendingClarification = null;
    await submitText(nextMessage);
  });
});

function composeClarificationReply(context, replyValue) {
  if (!context || !context.originalCapture) {
    return replyValue;
  }
  return `${context.originalCapture} ${replyValue}`.trim();
}
