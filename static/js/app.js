const state = {
  playerType: null,
  htmlVideo: null,
  youtubePlayer: null,
  quiz: [],
  quizIndex: 0,
  score: 0,
  answered: false,
};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));

const progressMessages = [
  ["Uploading video...", "Preparing your AI learning workspace."],
  ["Extracting audio...", "Creating clean audio for transcription."],
  ["Generating transcript...", "Whisper is listening locally and adding timestamps."],
  ["Creating summary...", "The transcript is being chunked and summarized."],
  ["Building quiz...", "Turning key ideas into review questions."],
];

let progressTimer;

document.addEventListener("DOMContentLoaded", () => {
  bindTheme();
  bindSourceSwitch();
  bindTabs();
  bindForm();
});

function bindTheme() {
  const button = $("#themeToggle");
  if (!button) return;
  const saved = localStorage.getItem("learnflow-theme");
  if (saved === "dark") document.body.classList.add("dark");
  button.addEventListener("click", () => {
    document.body.classList.toggle("dark");
    localStorage.setItem("learnflow-theme", document.body.classList.contains("dark") ? "dark" : "light");
  });
}

function bindSourceSwitch() {
  // Switch between local upload and YouTube URL input without leaving the page.
  $$(".source-switch button").forEach((button) => {
    button.addEventListener("click", () => {
      $$(".source-switch button").forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      const source = button.dataset.source;
      $("#sourceType").value = source;
      $("#dropZone").classList.toggle("hidden", source === "youtube");
      $("#urlField").classList.toggle("hidden", source !== "youtube");
    });
  });

  const videoInput = $("#videoInput");
  const dropZone = $("#dropZone");
  if (videoInput && dropZone) {
    videoInput.addEventListener("change", () => {
      const file = videoInput.files[0];
      if (file) {
        dropZone.querySelector("strong").textContent = file.name;
        dropZone.querySelector("small").textContent = `${(file.size / 1024 / 1024).toFixed(1)} MB selected`;
      }
    });
  }
}

function bindTabs() {
  $$(".tabs button").forEach((button) => {
    button.addEventListener("click", () => {
      $$(".tabs button").forEach((item) => item.classList.remove("active"));
      $$(".tab-panel").forEach((panel) => panel.classList.remove("active"));
      button.classList.add("active");
      $(`#tab-${button.dataset.tab}`).classList.add("active");
    });
  });
}

function bindForm() {
  // Submit the whole processing job as FormData so file uploads and YouTube links
  // can share the same Flask endpoint.
  const form = $("#processForm");
  if (!form) return;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    startProgress();
    try {
      const response = await fetch("/api/process", { method: "POST", body: data });
      const payload = await response.json();
      if (!payload.ok) throw new Error(payload.error || "Processing failed.");
      renderPayload(payload);
      toast("Study pack generated successfully.");
    } catch (error) {
      toast(error.message || "Something went wrong.");
    } finally {
      stopProgress();
    }
  });
}

function startProgress() {
  // The backend currently returns only when processing is done, so the frontend
  // rotates through friendly status messages while the request is in flight.
  const panel = $("#progressPanel");
  panel.classList.remove("hidden");
  let index = 0;
  setProgress(index);
  clearInterval(progressTimer);
  progressTimer = setInterval(() => {
    index = Math.min(index + 1, progressMessages.length - 1);
    setProgress(index);
  }, 2600);
}

function stopProgress() {
  clearInterval(progressTimer);
  $("#progressPanel").classList.add("hidden");
}

function setProgress(index) {
  $("#progressTitle").textContent = progressMessages[index][0];
  $("#progressText").textContent = progressMessages[index][1];
}

function renderPayload(payload) {
  // Render the single API response into every dashboard region.
  $("#videoTitle").textContent = payload.title;
  renderPlayer(payload.player);
  renderTimestamps(payload.timestamps || []);
  renderTranscript(payload.segments || [], payload.transcript);
  renderSummary(payload.summary || {});
  renderKeyPoints(payload.key_points || []);
  renderNotes(payload.notes || {});
  renderQuiz(payload.quiz || []);
  $("#downloadPdf").href = `/api/download/${payload.job_id}/pdf`;
  $("#downloadTxt").href = `/api/download/${payload.job_id}/txt`;
  $("#downloadPdf").classList.remove("disabled");
  $("#downloadTxt").classList.remove("disabled");
}

function renderPlayer(player) {
  // Uploaded files use an HTML5 video element; YouTube links use the iframe API
  // so timestamp buttons can still seek the player.
  const wrap = $("#playerWrap");
  wrap.innerHTML = "";
  state.playerType = player.type;
  state.htmlVideo = null;
  state.youtubePlayer = null;

  if (player.type === "youtube" && player.embed_url) {
    const iframe = document.createElement("iframe");
    iframe.id = "youtubePlayer";
    iframe.src = player.embed_url;
    iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
    iframe.allowFullscreen = true;
    wrap.appendChild(iframe);
    window.onYouTubeIframeAPIReady = createYoutubePlayer;
    if (window.YT && window.YT.Player) createYoutubePlayer();
    return;
  }

  const video = document.createElement("video");
  video.controls = true;
  video.src = player.video_url;
  wrap.appendChild(video);
  state.htmlVideo = video;
}

function createYoutubePlayer() {
  // Called either by YouTube's global callback or immediately if the API is ready.
  const iframe = $("#youtubePlayer");
  if (!iframe || !window.YT || !window.YT.Player) return;
  state.youtubePlayer = new YT.Player("youtubePlayer");
}

function renderTimestamps(items) {
  // Each timestamp button delegates to seekTo(), which knows the current player type.
  const list = $("#timestampList");
  list.innerHTML = "";
  items.forEach((item) => {
    const button = document.createElement("button");
    button.type = "button";
    button.innerHTML = `<b>${escapeHtml(item.display)}</b><span>${escapeHtml(item.label)}</span>`;
    button.addEventListener("click", () => seekTo(item.time));
    list.appendChild(button);
  });
}

function renderTranscript(segments, fullText) {
  const panel = $("#tab-transcript");
  if (!segments.length) {
    panel.innerHTML = `<div class="content-card"><p>${escapeHtml(fullText || "No transcript was generated.")}</p></div>`;
    return;
  }
  panel.innerHTML = segments
    .map((segment) => `
      <div class="transcript-segment">
        <button type="button" data-seek="${Number(segment.start || 0)}">${formatTime(segment.start || 0)}</button>
        <p>${escapeHtml(segment.text)}</p>
      </div>
    `)
    .join("");
  panel.querySelectorAll("[data-seek]").forEach((button) => {
    button.addEventListener("click", () => seekTo(Number(button.dataset.seek)));
  });
}

function renderSummary(summary) {
  $("#tab-summary").innerHTML = `
    <article class="content-card">
      <h3>Short Summary</h3>
      <p>${escapeHtml(summary.short || "No summary available.")}</p>
    </article>
    <article class="content-card">
      <h3>Detailed Summary</h3>
      <p>${escapeHtml(summary.detailed || "No detailed summary available.")}</p>
    </article>
    <article class="content-card">
      <h3>Bullet Summary</h3>
      <ul>${(summary.bullets || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
    </article>
  `;
}

function renderKeyPoints(points) {
  $("#tab-points").innerHTML = `
    <article class="content-card">
      <h3>Key Learning Points</h3>
      <ul class="key-list">${points.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
    </article>
  `;
}

function renderNotes(notes) {
  $("#tab-notes").innerHTML = `
    <article class="content-card">
      <h3>${escapeHtml(notes.title || "Structured Notes")}</h3>
      <p>${escapeHtml(notes.overview || "")}</p>
    </article>
    ${noteSection("Main Concepts", notes.main_concepts)}
    ${noteSection("Important Definitions", notes.important_definitions)}
    ${noteSection("Examples", notes.examples)}
    <article class="content-card"><h3>Conclusion</h3><p>${escapeHtml(notes.conclusion || "")}</p></article>
  `;
}

function noteSection(title, items = []) {
  return `
    <article class="content-card">
      <h3>${title}</h3>
      <ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
    </article>
  `;
}

function renderQuiz(quiz) {
  // Reset quiz state whenever a newly processed video returns fresh questions.
  state.quiz = quiz;
  state.quizIndex = 0;
  state.score = 0;
  state.answered = false;
  drawQuizQuestion();
}

function drawQuizQuestion() {
  // Render one question at a time so scoring and feedback remain simple.
  const panel = $("#tab-quiz");
  const item = state.quiz[state.quizIndex];
  if (!item) {
    panel.innerHTML = `<div class="content-card"><h3>Quiz complete</h3><p>Your score: ${state.score}/${state.quiz.length}</p></div>`;
    return;
  }
  panel.innerHTML = `
    <article class="content-card quiz-card">
      <p class="eyebrow">Question ${state.quizIndex + 1} of ${state.quiz.length}</p>
      <h3>${escapeHtml(item.question)}</h3>
      <div>${item.options.map((option) => `<button class="option-button" type="button" data-option="${escapeHtml(option)}">${escapeHtml(option)}</button>`).join("")}</div>
      <p id="quizFeedback"></p>
      <button class="button primary" id="nextQuestion" type="button">${state.quizIndex === state.quiz.length - 1 ? "Finish Quiz" : "Next Question"}</button>
    </article>
  `;
  $("#nextQuestion").disabled = true;
  panel.querySelectorAll(".option-button").forEach((button) => {
    button.addEventListener("click", () => answerQuestion(button, item));
  });
  $("#nextQuestion").addEventListener("click", () => {
    state.quizIndex += 1;
    state.answered = false;
    drawQuizQuestion();
  });
}

function answerQuestion(button, item) {
  // Lock the current question after the first answer, then reveal correctness.
  if (state.answered) return;
  state.answered = true;
  const selected = button.dataset.option;
  const correct = selected === item.answer;
  if (correct) state.score += 1;
  $$(".option-button").forEach((option) => {
    if (option.dataset.option === item.answer) option.classList.add("correct");
    else if (option === button) option.classList.add("wrong");
  });
  $("#quizFeedback").textContent = correct ? item.explanation : `Correct answer: ${item.answer}. ${item.explanation}`;
  $("#nextQuestion").disabled = false;
}

function seekTo(seconds) {
  // Timestamp navigation works for both YouTube iframe and uploaded HTML5 video.
  if (state.playerType === "youtube" && state.youtubePlayer && state.youtubePlayer.seekTo) {
    state.youtubePlayer.seekTo(seconds, true);
    state.youtubePlayer.playVideo?.();
    return;
  }
  if (state.htmlVideo) {
    state.htmlVideo.currentTime = seconds;
    state.htmlVideo.play();
  }
}

function formatTime(value) {
  const seconds = Math.max(0, Math.floor(Number(value) || 0));
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}:${String(secs).padStart(2, "0")}`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function toast(message) {
  const node = $("#toast");
  node.textContent = message;
  node.classList.add("show");
  setTimeout(() => node.classList.remove("show"), 3800);
}
