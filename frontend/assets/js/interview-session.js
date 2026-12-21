/**
 * Interactive Interview Session page controller.
 * Includes Camera, Microphone and Voice Interview features.
 */

import { apiRequest, escapeHtml, setLoading, showToast } from "./api.js";
import { initAppLayout } from "./layout.js";

let sessionData = null;
let currentIdx = 0;
let totalElapsedSeconds = 0;
let questionStartElapsed = 0;
let timerInterval = null;
let isDirty = false;
let isCompleting = false;

// Voice and Video variables
let cameraStream = null;
let microphoneStream = null;
let speechRecognition = null;
let isSpeechActive = false;

// Prevent accidental page closing
window.addEventListener("beforeunload", (event) => {
  if (isDirty && !isCompleting && sessionData) {
    event.preventDefault();
    event.returnValue = "";
  }
});

// INITIALIZE PAGE
document.addEventListener("DOMContentLoaded", async () => {

  if (!initAppLayout("Interview Session")) return;

  const params = new URLSearchParams(window.location.search);
  const interviewId = params.get("interview_id");

  if (!interviewId) {
    showToast("Missing interview_id parameter.", "error");
    window.location.href = "/interview-setup.html";
    return;
  }

  document.getElementById("answerTextarea")?.addEventListener("input", () => {
    isDirty = true;
    document.getElementById("saveStatusLabel").textContent = "Unsaved changes";
  });

  await loadSession(interviewId);

  document.getElementById("prevQuestionBtn")
    ?.addEventListener("click", () => navigateQuestion(-1));

  document.getElementById("nextQuestionBtn")
    ?.addEventListener("click", () => saveAndNavigate(1));

  document.getElementById("saveOnlyBtn")
    ?.addEventListener("click", () => saveCurrentAnswer(true));

  document.getElementById("endInterviewBtn")
    ?.addEventListener("click", finishInterview);

  // Initialize Voice and Video
  initializeMediaFeatures();
});

// ENABLE / DISABLE SESSION CONTROLS
function setSessionControlsEnabled(enabled) {

  [
    "prevQuestionBtn",
    "saveOnlyBtn",
    "nextQuestionBtn",
    "endInterviewBtn",
    "answerTextarea"
  ].forEach((id) => {

    const el = document.getElementById(id);

    if (el) el.disabled = !enabled;

  });
}

// LOAD INTERVIEW
async function loadSession(interviewId) {

  try {

    sessionData = await apiRequest(`/interviews/${interviewId}`);

    if (sessionData.status === "completed") {

      window.location.href =
        `/performance-report.html?interview_id=${sessionData.id}`;

      return;
    }

    if (!sessionData.questions || sessionData.questions.length === 0) {

      throw new Error("This interview session has no questions.");

    }

    document.getElementById("sessionMetaTitle").textContent =
      `${sessionData.job_role} — ${sessionData.interview_type}`;

    document.getElementById("sessionMetaSubtitle").textContent =
      `Difficulty: ${sessionData.difficulty_level} • ${sessionData.total_questions} Questions`;

    setSessionControlsEnabled(true);

    totalElapsedSeconds = sessionData.duration_seconds || 0;

    startTimer();

    renderQuestion();

  } catch (err) {

    sessionData = null;

    setSessionControlsEnabled(false);

    document.getElementById("sessionMetaTitle").textContent =
      "Unable to load interview session";

    document.getElementById("sessionMetaSubtitle").innerHTML =
      `<span class="text-danger">${escapeHtml(err.message)}</span> &middot; <a href="/interview-history.html" class="text-purple fw-semibold">Back to History</a>`;

    document.getElementById("questionText").textContent = err.message;

    document.getElementById("saveStatusLabel").textContent = "Unavailable";

    showToast(err.message, "error");

  }

}

// TIMER
function startTimer() {

  if (timerInterval) clearInterval(timerInterval);

  updateTimerDisplay();

  timerInterval = setInterval(() => {

    totalElapsedSeconds += 1;

    updateTimerDisplay();

  }, 1000);

}

function updateTimerDisplay() {

  const mins = String(Math.floor(totalElapsedSeconds / 60)).padStart(2, "0");

  const secs = String(totalElapsedSeconds % 60).padStart(2, "0");

  document.getElementById("sessionTimer").textContent =
    `${mins}:${secs}`;

}

// DISPLAY QUESTION
function renderQuestion() {

  if (!sessionData) return;

  // Stop previous question's speech
  stopQuestionSpeech();

  stopVoiceRecognition();

  const questions = sessionData.questions;

  const q = questions[currentIdx];

  questionStartElapsed = totalElapsedSeconds;

  isDirty = false;

  const answeredCount = questions.filter(
    (item) => item.saved_answer && item.saved_answer.answer_text.trim()
  ).length;

  document.getElementById("questionProgressText").textContent =
    `Question ${currentIdx + 1} of ${questions.length}`;

  document.getElementById("answeredCountText").textContent =
    `${answeredCount} of ${questions.length} answered`;

  document.getElementById("questionProgressBar").style.width =
    `${((currentIdx + 1) / questions.length) * 100}%`;

  document.getElementById("questionTypeBadge").textContent =
    q.question_type;

  document.getElementById("questionTopicBadge").textContent =
    q.topic;

  document.getElementById("questionText").textContent =
    q.question_text;

  const textarea = document.getElementById("answerTextarea");

  textarea.value = q.saved_answer ? q.saved_answer.answer_text : "";

  textarea.classList.toggle(
    "font-mono",
    q.question_type.toLowerCase() === "coding"
  );

  document.getElementById("saveStatusLabel").textContent =
    q.saved_answer ? "Saved" : "Not saved yet";

  document.getElementById("prevQuestionBtn").disabled =
    currentIdx === 0;

  const nextBtn = document.getElementById("nextQuestionBtn");

  if (currentIdx === questions.length - 1) {

    nextBtn.innerHTML =
      `Save &amp; Finish <i class="bi bi-check2-circle ms-1"></i>`;

  } else {

    nextBtn.innerHTML =
      `Next Question <i class="bi bi-arrow-right ms-1"></i>`;

  }

  const speechStatus = document.getElementById("speechStatus");

  if (speechStatus) {
    speechStatus.textContent = "Ready for your answer.";
  }

}

// SAVE ANSWER
async function saveCurrentAnswer(showNotification = false) {

  if (!sessionData) return false;

  const q = sessionData.questions[currentIdx];

  const answerText =
    document.getElementById("answerTextarea").value.trim();

  if (!answerText && !q.saved_answer) {

    if (showNotification) {
      showToast("Please type or speak an answer before saving.", "warning");
    }

    isDirty = false;

    return false;
  }

  const timeDelta = Math.max(
    1,
    totalElapsedSeconds - questionStartElapsed
  );

  const existingTime = q.saved_answer?.time_spent_seconds || 0;

  const res = await apiRequest(
    `/interviews/${sessionData.id}/answers`,
    {
      method: "POST",

      body: JSON.stringify({

        question_id: q.id,

        answer_text: answerText,

        time_spent_seconds: answerText
          ? existingTime + timeDelta
          : 0,

        session_duration_seconds: totalElapsedSeconds,

      }),

    }
  );

  if (!answerText) {

    q.saved_answer = null;

    document.getElementById("saveStatusLabel").textContent =
      "Not saved yet";

    if (showNotification) {
      showToast("Saved answer cleared.", "info");
    }

  } else {

    q.saved_answer = {

      id: res.answer_id,

      question_id: q.id,

      answer_text: res.answer_text,

      time_spent_seconds: res.time_spent_seconds,

    };

    document.getElementById("saveStatusLabel").textContent =
      "Saved";

    if (showNotification) {
      showToast("Answer saved!", "success");
    }

  }

  questionStartElapsed = totalElapsedSeconds;

  isDirty = false;

  return true;

}

// PREVIOUS / NEXT QUESTION
async function navigateQuestion(delta) {

  if (!sessionData) return;

  try {

    await saveCurrentAnswer(false);

    const nextIdx = currentIdx + delta;

    if (nextIdx >= 0 && nextIdx < sessionData.questions.length) {

      currentIdx = nextIdx;

      renderQuestion();

    }

  } catch (err) {

    showToast(err.message, "error");

  }

}

// SAVE AND MOVE NEXT
async function saveAndNavigate(delta) {

  if (!sessionData) return;

  try {

    await saveCurrentAnswer(false);

    if (currentIdx === sessionData.questions.length - 1) {

      await finishInterview();

      return;

    }

    currentIdx += delta;

    renderQuestion();

  } catch (err) {

    showToast(err.message, "error");

  }

}

// FINISH INTERVIEW
async function finishInterview() {

  if (!sessionData) return;

  try {

    await saveCurrentAnswer(false);

  } catch (err) {

    showToast(
      `Could not save your current answer: ${err.message}`,
      "error"
    );

    return;

  }

  isCompleting = true;

  setLoading(
    true,
    "Evaluating your answers and generating report..."
  );

  clearInterval(timerInterval);

  try {

    await apiRequest(
      `/interviews/${sessionData.id}/complete`,
      {
        method: "POST",

        body: JSON.stringify({
          duration_seconds: totalElapsedSeconds
        }),

      }
    );

    isDirty = false;

    cleanupMedia();

    window.location.href =
      `/performance-report.html?interview_id=${sessionData.id}`;

  } catch (err) {

    isCompleting = false;

    setLoading(false);

    startTimer();

    showToast(err.message, "error");

  }

}

// ==========================================
// CAMERA AND MICROPHONE FEATURES
// ==========================================

function initializeMediaFeatures() {

  const cameraBtn = document.getElementById("cameraToggleBtn");

  const micBtn = document.getElementById("micToggleBtn");

  const speakBtn = document.getElementById("speakQuestionBtn");

  const startSpeechBtn = document.getElementById("startSpeechBtn");

  const stopSpeechBtn = document.getElementById("stopSpeechBtn");

  if (cameraBtn) {
    cameraBtn.addEventListener("click", toggleCamera);
  }

  if (micBtn) {
    micBtn.addEventListener("click", toggleMicrophone);
  }

  if (speakBtn) {
    speakBtn.addEventListener("click", speakQuestion);
  }

  if (startSpeechBtn) {
    startSpeechBtn.addEventListener("click", startVoiceRecognition);
  }

  if (stopSpeechBtn) {
    stopSpeechBtn.addEventListener("click", stopVoiceRecognition);
  }

  initializeSpeechRecognition();

}

// CAMERA ON / OFF
async function toggleCamera() {

  const video = document.getElementById("cameraPreview");

  const button = document.getElementById("cameraToggleBtn");

  const status = document.getElementById("mediaStatus");

  if (cameraStream) {

    cameraStream.getTracks().forEach(track => track.stop());

    cameraStream = null;

    video.srcObject = null;

    button.innerHTML =
      '<i class="bi bi-camera-video"></i> Start Camera';

    status.textContent = "Camera is off.";

    return;

  }

  try {

    cameraStream = await navigator.mediaDevices.getUserMedia({

      video: true,

      audio: false

    });

    video.srcObject = cameraStream;

    button.innerHTML =
      '<i class="bi bi-camera-video-off"></i> Stop Camera';

    status.textContent = "Camera is active.";

  } catch (error) {

    showToast(
      "Camera permission denied or camera unavailable.",
      "error"
    );

  }

}

// MICROPHONE ON / OFF
async function toggleMicrophone() {

  const button = document.getElementById("micToggleBtn");

  const status = document.getElementById("mediaStatus");

  if (microphoneStream) {

    microphoneStream.getTracks().forEach(track => track.stop());

    microphoneStream = null;

    button.innerHTML =
      '<i class="bi bi-mic"></i> Start Microphone';

    status.textContent = "Microphone is off.";

    return;

  }

  try {

    microphoneStream = await navigator.mediaDevices.getUserMedia({

      audio: true,

      video: false

    });

    button.innerHTML =
      '<i class="bi bi-mic-mute"></i> Stop Microphone';

    status.textContent = "Microphone permission granted.";

  } catch (error) {

    showToast(
      "Microphone permission denied or unavailable.",
      "error"
    );

  }

}

// ==========================================
// QUESTION VOICE PLAYBACK
// ==========================================

function speakQuestion() {

  if (!("speechSynthesis" in window)) {

    showToast(
      "Speech playback is not supported in this browser.",
      "error"
    );

    return;

  }

  window.speechSynthesis.cancel();

  const question =
    document.getElementById("questionText").textContent;

  const speech = new SpeechSynthesisUtterance(question);

  speech.lang = "en-IN";

  speech.rate = 0.9;

  speech.pitch = 1;

  window.speechSynthesis.speak(speech);

}

function stopQuestionSpeech() {

  if ("speechSynthesis" in window) {

    window.speechSynthesis.cancel();

  }

}

// ==========================================
// SPEECH TO TEXT
// ==========================================

function initializeSpeechRecognition() {

  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  if (!SpeechRecognition) {

    const status = document.getElementById("speechStatus");

    if (status) {

      status.textContent =
        "Speech recognition is not supported. Please type your answer.";

    }

    const startBtn = document.getElementById("startSpeechBtn");

    if (startBtn) startBtn.disabled = true;

    return;

  }

  speechRecognition = new SpeechRecognition();

  speechRecognition.lang = "en-IN";

  speechRecognition.continuous = true;

  speechRecognition.interimResults = true;

  speechRecognition.onstart = () => {

    isSpeechActive = true;

    document.getElementById("speechStatus").textContent =
      "Listening... Speak your answer.";

    document.getElementById("startSpeechBtn").disabled = true;

    document.getElementById("stopSpeechBtn").disabled = false;

  };

  speechRecognition.onresult = (event) => {

    let finalText = "";

    let interimText = "";

    for (
      let i = event.resultIndex;
      i < event.results.length;
      i++
    ) {

      const transcript = event.results[i][0].transcript;

      if (event.results[i].isFinal) {

        finalText += transcript + " ";

      } else {

        interimText += transcript;

      }

    }

    const textarea = document.getElementById("answerTextarea");

    if (finalText.trim()) {

      textarea.value =
        (textarea.value + " " + finalText).trim();

      textarea.dispatchEvent(
        new Event("input", { bubbles: true })
      );

    }

    const status = document.getElementById("speechStatus");

    status.textContent = interimText
      ? "Hearing: " + interimText
      : "Voice recognized.";

  };

  speechRecognition.onerror = (event) => {

    document.getElementById("speechStatus").textContent =
      "Speech error: " + event.error;

    if (event.error !== "no-speech" && event.error !== "aborted") {

      showToast(
        "Voice recognition error: " + event.error,
        "warning"
      );

    }

  };

  speechRecognition.onend = () => {

    isSpeechActive = false;

    document.getElementById("startSpeechBtn").disabled = false;

    document.getElementById("stopSpeechBtn").disabled = true;

    document.getElementById("speechStatus").textContent =
      "Voice recognition stopped.";

  };

}

// START VOICE RECOGNITION
function startVoiceRecognition() {

  if (!speechRecognition) {

    showToast(
      "Speech recognition is not supported in this browser. Please type your answer.",
      "warning"
    );

    return;

  }

  if (isSpeechActive) return;

  try {

    speechRecognition.start();

  } catch (error) {

    showToast(
      "Unable to start voice recognition. Try again.",
      "error"
    );

  }

}

// STOP VOICE RECOGNITION
function stopVoiceRecognition() {

  if (speechRecognition && isSpeechActive) {

    speechRecognition.stop();

  }

}

// ==========================================
// CLEANUP CAMERA, MICROPHONE AND VOICE
// ==========================================

function cleanupMedia() {

  stopQuestionSpeech();

  if (speechRecognition && isSpeechActive) {

    speechRecognition.stop();

  }

  if (cameraStream) {

    cameraStream.getTracks().forEach(track => track.stop());

    cameraStream = null;

  }

  if (microphoneStream) {

    microphoneStream.getTracks().forEach(track => track.stop());

    microphoneStream = null;

  }

  const video = document.getElementById("cameraPreview");

  if (video) video.srcObject = null;

  const cameraBtn = document.getElementById("cameraToggleBtn");

  if (cameraBtn) {
    cameraBtn.innerHTML =
      '<i class="bi bi-camera-video"></i> Start Camera';
  }

  const micBtn = document.getElementById("micToggleBtn");

  if (micBtn) {
    micBtn.innerHTML =
      '<i class="bi bi-mic"></i> Start Microphone';
  }

}

// CLEANUP WHEN LEAVING PAGE
window.addEventListener("beforeunload", () => {

  cleanupMedia();

  clearInterval(timerInterval);

});