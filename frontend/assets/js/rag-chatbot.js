/**
 * RAG Prep Chatbot page controller.
 */

import { apiRequest, escapeHtml, setLoading, showToast } from "./api.js";
import { initAppLayout } from "./layout.js";

document.addEventListener("DOMContentLoaded", async () => {
  if (!initAppLayout("RAG Prep Chatbot")) return;

  await loadDocuments();
  document.getElementById("ragUploadForm")?.addEventListener("submit", handlePdfUpload);
  document.getElementById("ragChatForm")?.addEventListener("submit", handleChatSubmit);
});

async function loadDocuments() {
  try {
    const docs = await apiRequest("/rag/documents");
    const listEl = document.getElementById("ragDocsList");
    if (!docs.length) {
      listEl.innerHTML = `<div class="text-muted">No documents indexed yet.</div>`;
      return;
    }
    listEl.innerHTML = docs
      .map((d) => {
        const isUser = d.scope === "user";
        const badge = isUser
          ? `<span class="badge bg-purple-soft">Uploaded PDF</span>`
          : `<span class="badge text-bg-light border">Starter Guide</span>`;
        const deleteBtn = isUser
          ? `<button type="button" class="btn btn-sm btn-outline-danger rag-delete-btn" data-doc-id="${escapeHtml(d.doc_id)}" title="Delete Document"><i class="bi bi-trash"></i></button>`
          : "";
        return `
          <div class="p-2 px-3 border rounded-3 bg-light d-flex justify-content-between align-items-center gap-2">
            <div class="text-truncate">
              <div class="fw-semibold text-truncate">${escapeHtml(d.file_name)}</div>
              <div class="text-muted" style="font-size:0.75rem;">${d.chunk_count} chunks</div>
            </div>
            <div class="d-flex align-items-center gap-1 flex-shrink-0">
              ${badge}
              ${deleteBtn}
            </div>
          </div>
        `;
      })
      .join("");

    listEl.querySelectorAll(".rag-delete-btn").forEach((btn) => {
      btn.addEventListener("click", () => handleDeleteDocument(btn.dataset.docId));
    });
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleDeleteDocument(docId) {
  if (!window.confirm("Remove this PDF from your ChromaDB knowledge base?")) return;
  try {
    await apiRequest(`/rag/documents/${encodeURIComponent(docId)}`, { method: "DELETE" });
    showToast("Document removed.", "success");
    await loadDocuments();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handlePdfUpload(event) {
  event.preventDefault();
  const input = document.getElementById("ragPdfInput");
  if (!input.files.length) return;

  const formData = new FormData();
  formData.append("file", input.files[0]);

  setLoading(true, "Extracting text, chunking, and storing embeddings in ChromaDB...");
  try {
    const res = await apiRequest("/rag/upload", {
      method: "POST",
      body: formData,
    });
    input.value = "";
    showToast(res.message, "success");
    await loadDocuments();
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    setLoading(false);
  }
}

async function handleChatSubmit(event) {
  event.preventDefault();
  const input = document.getElementById("ragQuestionInput");
  const sendBtn = document.getElementById("ragSendBtn");
  const question = input.value.trim();
  if (!question) return;

  appendChatBubble("user", escapeHtml(question));
  input.value = "";
  sendBtn.disabled = true;

  try {
    const res = await apiRequest("/rag/chat", {
      method: "POST",
      body: JSON.stringify({ question, top_k: 4 }),
    });

    let html = `<div>${escapeHtml(res.answer).replaceAll("\n", "<br>")}</div>`;
    if (!res.sufficient_context) {
      html = `<div class="alert alert-warning py-2 px-3 small mb-2"><i class="bi bi-exclamation-triangle me-1"></i>Insufficient Document Context</div>${html}`;
    } else if (res.sources?.length) {
      const chips = res.sources
        .map((s) => `<span class="badge text-bg-light border text-dark me-1 mb-1">${escapeHtml(s.file_name)}${s.page ? ` (p.${s.page})` : ""}</span>`)
        .join("");
      html += `<div class="mt-2 pt-2 border-top small"><div class="text-muted fw-semibold mb-1">Retrieved Sources:</div>${chips}</div>`;
    }
    appendChatBubble("assistant", html);
  } catch (err) {
    appendChatBubble("assistant", `<span class="text-danger">${escapeHtml(err.message)}</span>`);
  } finally {
    sendBtn.disabled = false;
  }
}

function appendChatBubble(role, innerHtml) {
  const win = document.getElementById("ragChatWindow");
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${role}`;
  bubble.innerHTML = innerHtml;
  win.appendChild(bubble);
  win.scrollTop = win.scrollHeight;
}
