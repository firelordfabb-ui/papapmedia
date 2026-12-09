const STORAGE_COOKIE_KEY = "papapmedia_terabox_ndus";
const STORAGE_HISTORY_KEY = "papapmedia_history_v1";

const PLATFORM_HINTS = {
  all: "Contoh: <code>https://www.1024terabox.com/s/...</code> atau <code>https://youtu.be/...</code>",
  terabox: "Mendukung <code>terabox.com</code>, <code>1024terabox.com</code>, <code>teraboxapp.com</code>, <code>4funbox.com</code>, dll.",
  youtube: "Mendukung video reguler, Shorts, maupun <code>youtu.be</code> (MP4 &amp; MP3).",
  tiktok: "Mendukung <code>tiktok.com</code>, <code>vt.tiktok.com</code>, dan <code>vm.tiktok.com</code>.",
  instagram: "Mendukung Reels, Post video, maupun <code>instagr.am</code>.",
  facebook: "Mendukung video, Reels, dan tautan <code>facebook.com</code> / <code>fb.watch</code> publik.",
};

const SOCIAL_SPECS_COPY = {
  instagram:
    "<strong>Instagram:</strong> Video 1080p • H.264 High CRF 17 • Preset Medium • 30fps • 8 Mbps • BT.709 &nbsp;|&nbsp; Foto maks. 1080px • JPG 95% 4:4:4",
  tiktok:
    "<strong>TikTok:</strong> Video 1080p • H.264 High CRF 17 • Preset Medium • 12 Mbps • BT.709 &nbsp;|&nbsp; Foto maks. 1080px • JPG 95% 4:4:4",
  whatsapp:
    "<strong>WhatsApp:</strong> Video 1080p • H.264 Main CRF 18 • 30fps • 4.5 Mbps • BT.709 &nbsp;|&nbsp; Foto maks. 2048px • JPG 93% 4:4:4",
  facebook:
    "<strong>Facebook:</strong> Video 1080p • H.264 High CRF 17 • Preset Medium • 30fps • 8 Mbps &nbsp;|&nbsp; Foto maks. 2048px • JPG 95% 4:4:4",
};

const MODE_ORDER = ["downloader", "enhance", "enhance-photo", "social-transcode"];

const state = {
  activeMode: "downloader",
  currentUrl: "",
  selectedPill: "all",
  teraboxDir: "",
  previewUrl: null,
  serverCookieConfigured: false,
  lanUrl: window.location.origin,
  enhanceFile: null,
  enhanceResolution: "1080p",
  enhancePreset: "hd_sharp",
  enhanceFps: "original",
  enhanceHdrMode: "sdr",
  enhanceObjectUrl: null,
  photoFile: null,
  photoScale: "2",
  photoPreset: "hd_sharp",
  photoFormat: "png",
  photoObjectUrl: null,
  socialFile: null,
  socialPlatform: "instagram",
  socialStrength: "balanced",
  socialObjectUrl: null,
};

const modeTabSlider = document.getElementById("modeTabSlider");

// Mode tabs & views
const MODE_VIEWS = {
  downloader: {
    tab: document.getElementById("tabDownloaderBtn"),
    view: document.getElementById("downloaderModeView"),
  },
  enhance: {
    tab: document.getElementById("tabEnhanceBtn"),
    view: document.getElementById("enhanceModeView"),
  },
  "enhance-photo": {
    tab: document.getElementById("tabEnhancePhotoBtn"),
    view: document.getElementById("enhancePhotoModeView"),
  },
  "social-transcode": {
    tab: document.getElementById("tabSocialTranscodeBtn"),
    view: document.getElementById("socialTranscodeModeView"),
  },
};

// Downloader DOM
const urlInput = document.getElementById("urlInput");
const analyzeForm = document.getElementById("analyzeForm");
const analyzeBtn = document.getElementById("analyzeBtn");
const pasteBtn = document.getElementById("pasteBtn");
const clearBtn = document.getElementById("clearBtn");
const detectedPlatformTag = document.getElementById("detectedPlatformTag");
const platformHint = document.getElementById("platformHint");
const errorBanner = document.getElementById("errorBanner");

const serverStatus = document.getElementById("serverStatus");
const serverStatusText = document.getElementById("serverStatusText");
const cookieBadge = document.getElementById("cookieBadge");

const loadingSection = document.getElementById("loadingSection");
const loadingText = document.getElementById("loadingText");

const teraboxSection = document.getElementById("teraboxSection");
const teraboxTitle = document.getElementById("teraboxTitle");
const teraboxOriginalLink = document.getElementById("teraboxOriginalLink");
const teraboxNotice = document.getElementById("teraboxNotice");
const teraboxNoticeText = document.getElementById("teraboxNoticeText");
const teraboxEmbedWrap = document.getElementById("teraboxEmbedWrap");
const teraboxEmbedBody = document.getElementById("teraboxEmbedBody");
const teraboxEmbedFrame = document.getElementById("teraboxEmbedFrame");
const toggleEmbedBtn = document.getElementById("toggleEmbedBtn");
const teraboxBreadcrumbs = document.getElementById("teraboxBreadcrumbs");
const teraboxGrid = document.getElementById("teraboxGrid");
const teraboxEmpty = document.getElementById("teraboxEmpty");

const socialSection = document.getElementById("socialSection");
const socialThumb = document.getElementById("socialThumb");
const socialDuration = document.getElementById("socialDuration");
const socialPlatformBadge = document.getElementById("socialPlatformBadge");
const socialUploader = document.getElementById("socialUploader");
const socialTitle = document.getElementById("socialTitle");
const formatsGrid = document.getElementById("formatsGrid");
const downloadFeedback = document.getElementById("downloadFeedback");
const toggleSocialPreviewBtn = document.getElementById("toggleSocialPreviewBtn");
const socialInlinePlayerWrap = document.getElementById("socialInlinePlayerWrap");
const socialVideoPlayer = document.getElementById("socialVideoPlayer");

const historyList = document.getElementById("historyList");
const clearHistoryBtn = document.getElementById("clearHistoryBtn");

// Enhance Video DOM
const enhanceForm = document.getElementById("enhanceForm");
const enhanceDropZone = document.getElementById("enhanceDropZone");
const enhanceFileInput = document.getElementById("enhanceFileInput");
const enhanceFileTitle = document.getElementById("enhanceFileTitle");
const enhanceFileMeta = document.getElementById("enhanceFileMeta");
const enhanceSubmitBtn = document.getElementById("enhanceSubmitBtn");
const enhanceStatusText = document.getElementById("enhanceStatusText");
const enhanceErrorBanner = document.getElementById("enhanceErrorBanner");
const enhanceResultCard = document.getElementById("enhanceResultCard");
const enhanceResultName = document.getElementById("enhanceResultName");
const enhanceResultMeta = document.getElementById("enhanceResultMeta");
const enhanceDownloadBtn = document.getElementById("enhanceDownloadBtn");
const enhanceResultVideo = document.getElementById("enhanceResultVideo");

// Enhance Photo DOM
const enhancePhotoForm = document.getElementById("enhancePhotoForm");
const enhancePhotoDropZone = document.getElementById("enhancePhotoDropZone");
const enhancePhotoFileInput = document.getElementById("enhancePhotoFileInput");
const enhancePhotoFileTitle = document.getElementById("enhancePhotoFileTitle");
const enhancePhotoFileMeta = document.getElementById("enhancePhotoFileMeta");
const enhancePhotoSubmitBtn = document.getElementById("enhancePhotoSubmitBtn");
const enhancePhotoStatusText = document.getElementById("enhancePhotoStatusText");
const enhancePhotoErrorBanner = document.getElementById("enhancePhotoErrorBanner");
const enhancePhotoResultCard = document.getElementById("enhancePhotoResultCard");
const enhancePhotoResultName = document.getElementById("enhancePhotoResultName");
const enhancePhotoResultMeta = document.getElementById("enhancePhotoResultMeta");
const enhancePhotoDownloadBtn = document.getElementById("enhancePhotoDownloadBtn");
const enhancePhotoResultImg = document.getElementById("enhancePhotoResultImg");

// Anti-Kompresi Sosmed DOM
const socialTranscodeForm = document.getElementById("socialTranscodeForm");
const socialTranscodeDropZone = document.getElementById("socialTranscodeDropZone");
const socialTranscodeFileInput = document.getElementById("socialTranscodeFileInput");
const socialTranscodeFileTitle = document.getElementById("socialTranscodeFileTitle");
const socialTranscodeFileMeta = document.getElementById("socialTranscodeFileMeta");
const socialSpecSummary = document.getElementById("socialSpecSummary");
const socialTranscodeSubmitBtn = document.getElementById("socialTranscodeSubmitBtn");
const socialTranscodeStatusText = document.getElementById("socialTranscodeStatusText");
const socialTranscodeErrorBanner = document.getElementById("socialTranscodeErrorBanner");
const socialTranscodeResultCard = document.getElementById("socialTranscodeResultCard");
const socialTranscodeResultName = document.getElementById("socialTranscodeResultName");
const socialTranscodeResultMeta = document.getElementById("socialTranscodeResultMeta");
const socialTranscodeDownloadBtn = document.getElementById("socialTranscodeDownloadBtn");
const socialTranscodeResultVideo = document.getElementById("socialTranscodeResultVideo");
const socialTranscodeResultImg = document.getElementById("socialTranscodeResultImg");

// Modals
const mediaModal = document.getElementById("mediaModal");
const mediaModalTitle = document.getElementById("mediaModalTitle");
const mediaModalDownloadBtn = document.getElementById("mediaModalDownloadBtn");
const teraboxVideoPlayer = document.getElementById("teraboxVideoPlayer");
const teraboxAudioPlayer = document.getElementById("teraboxAudioPlayer");
const teraboxImageViewer = document.getElementById("teraboxImageViewer");
const teraboxPdfViewer = document.getElementById("teraboxPdfViewer");
const teraboxTextViewer = document.getElementById("teraboxTextViewer");
const teraboxDocFallback = document.getElementById("teraboxDocFallback");
const docFallbackTitle = document.getElementById("docFallbackTitle");
const docFallbackMeta = document.getElementById("docFallbackMeta");
const docFallbackNote = document.getElementById("docFallbackNote");

const lanModal = document.getElementById("lanModal");
const openLanModalBtn = document.getElementById("openLanModalBtn");
const lanUrlText = document.getElementById("lanUrlText");
const copyLanUrlBtn = document.getElementById("copyLanUrlBtn");

const cookieModal = document.getElementById("cookieModal");
const cookieInput = document.getElementById("cookieInput");
const openCookieModalBtn = document.getElementById("openCookieModalBtn");
const noticeCookieBtn = document.getElementById("noticeCookieBtn");
const saveCookieBtn = document.getElementById("saveCookieBtn");
const removeCookieBtn = document.getElementById("removeCookieBtn");

function formatBytesClient(bytes) {
  if (!bytes || bytes <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let idx = 0;
  let val = bytes;
  while (val >= 1024 && idx < units.length - 1) {
    val /= 1024;
    idx += 1;
  }
  return idx === 0 ? `${val} B` : `${val.toFixed(2)} ${units[idx]}`;
}

function getSavedCookie() {
  return (localStorage.getItem(STORAGE_COOKIE_KEY) || "").trim();
}

function updateCookieBadge() {
  if (getSavedCookie() || state.serverCookieConfigured) {
    cookieBadge.classList.remove("hidden");
  } else {
    cookieBadge.classList.add("hidden");
  }
}

function positionModeSlider(activeTab) {
  if (!modeTabSlider || !activeTab) return;
  modeTabSlider.style.width = `${activeTab.offsetWidth}px`;
  modeTabSlider.style.height = `${activeTab.offsetHeight}px`;
  modeTabSlider.style.transform = `translate3d(${activeTab.offsetLeft}px, ${activeTab.offsetTop}px, 0)`;
}

function switchMode(activeKey) {
  const prevIdx = MODE_ORDER.indexOf(state.activeMode);
  const nextIdx = MODE_ORDER.indexOf(activeKey);
  const slideClass =
    nextIdx !== -1 && prevIdx !== -1 && nextIdx !== prevIdx
      ? nextIdx > prevIdx
        ? "slide-from-right"
        : "slide-from-left"
      : "";

  state.activeMode = activeKey;

  Object.entries(MODE_VIEWS).forEach(([key, entry]) => {
    const isActive = key === activeKey;
    entry.tab.classList.toggle("active", isActive);
    entry.tab.setAttribute("aria-selected", String(isActive));
    entry.view.classList.remove("slide-from-right", "slide-from-left");
    entry.view.classList.toggle("hidden", !isActive);
    if (isActive) {
      if (slideClass) {
        void entry.view.offsetWidth;
        entry.view.classList.add(slideClass);
      }
      positionModeSlider(entry.tab);
    }
  });
}

function detectPlatformClient(rawUrl) {
  if (!rawUrl) return "unknown";
  let candidate = rawUrl.trim();
  if (!candidate.includes("://")) candidate = "https://" + candidate;
  try {
    const host = new URL(candidate).hostname.toLowerCase();
    if (
      /(^|\.)(terabox|1024terabox|teraboxapp|4funbox|mirrobox|nephobox|teraboxlink|freeterabox|1024tera|momerybox|teraboxshare)\./.test(
        host
      ) ||
      host.endsWith("terabox.com") ||
      host.endsWith("1024terabox.com")
    ) {
      return "terabox";
    }
    if (host === "youtu.be" || host.endsWith("youtube.com") || host.endsWith("youtube-nocookie.com")) {
      return "youtube";
    }
    if (host.endsWith("tiktok.com") || host.endsWith("tiktokv.com")) {
      return "tiktok";
    }
    if (host.endsWith("instagram.com") || host.endsWith("instagr.am")) {
      return "instagram";
    }
    if (host.endsWith("facebook.com") || host.endsWith("fb.watch") || host.endsWith("fb.com")) {
      return "facebook";
    }
  } catch (_) {
    return "unknown";
  }
  return "unknown";
}

function showError(msg) {
  errorBanner.textContent = msg;
  errorBanner.classList.remove("hidden");
}

function hideError() {
  errorBanner.classList.add("hidden");
  errorBanner.textContent = "";
}

function setLoading(isLoading, text = "Mengambil informasi tautan...") {
  analyzeBtn.disabled = isLoading;
  const spinner = analyzeBtn.querySelector(".spinner");
  const label = analyzeBtn.querySelector(".btn-label");
  if (isLoading) {
    spinner.classList.remove("hidden");
    label.textContent = "Memproses...";
    loadingText.textContent = text;
    loadingSection.classList.remove("hidden");
  } else {
    spinner.classList.add("hidden");
    label.textContent = "Buka Link";
    loadingSection.classList.add("hidden");
  }
}

function hideResults() {
  teraboxSection.classList.add("hidden");
  teraboxEmbedFrame.src = "about:blank";
  teraboxEmbedBody.classList.add("hidden");
  teraboxEmbedWrap.classList.add("hidden");
  socialSection.classList.add("hidden");
  socialVideoPlayer.pause();
  socialVideoPlayer.removeAttribute("src");
  socialInlinePlayerWrap.classList.add("hidden");
  downloadFeedback.classList.add("hidden");
}

function buildProxyUrl(rawUrl, { download = false, filename = "media" } = {}) {
  const params = new URLSearchParams({
    url: rawUrl,
    download: download ? "true" : "false",
    filename: filename || "media",
  });
  const cookie = getSavedCookie();
  if (cookie) {
    params.set("cookie", cookie);
  }
  return `/api/proxy/stream?${params.toString()}`;
}

async function checkServerHealth() {
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    if (res.ok && data.status === "ok") {
      serverStatus.classList.add("ok");
      serverStatus.classList.remove("err");
      const ff = data.ffmpeg ? "FFmpeg Siap" : "Tanpa FFmpeg";
      serverStatusText.textContent = `Aktif • ${ff}`;
      state.serverCookieConfigured = Boolean(data.terabox_cookie_configured);
      if (data.lan_url) {
        state.lanUrl = data.lan_url;
        lanUrlText.textContent = data.lan_url;
      }
      updateCookieBadge();
    } else {
      throw new Error("Server error");
    }
  } catch (_) {
    serverStatus.classList.add("err");
    serverStatus.classList.remove("ok");
    serverStatusText.textContent = "Server Terputus";
  }
}

function saveHistory(entry) {
  let list = [];
  try {
    list = JSON.parse(localStorage.getItem(STORAGE_HISTORY_KEY) || "[]");
  } catch (_) {
    list = [];
  }
  list = list.filter((item) => item.url !== entry.url);
  list.unshift({ ...entry, timestamp: Date.now() });
  list = list.slice(0, 12);
  localStorage.setItem(STORAGE_HISTORY_KEY, JSON.stringify(list));
  renderHistory();
}

function renderHistory() {
  let list = [];
  try {
    list = JSON.parse(localStorage.getItem(STORAGE_HISTORY_KEY) || "[]");
  } catch (_) {
    list = [];
  }

  historyList.innerHTML = "";
  if (!list.length) {
    historyList.innerHTML = `<p class="muted-text">Belum ada riwayat tautan yang dibuka.</p>`;
    return;
  }

  for (const item of list) {
    const row = document.createElement("div");
    row.className = "history-item";
    row.innerHTML = `
      <div class="history-item-main">
        <span class="tag">${item.platform}</span>
        <div style="min-width:0">
          <div class="history-item-title"></div>
          <div class="history-item-url"></div>
        </div>
      </div>
      <span class="history-item-time">${new Date(item.timestamp).toLocaleTimeString("id-ID", {
        hour: "2-digit",
        minute: "2-digit",
      })}</span>
    `;
    row.querySelector(".history-item-title").textContent = item.title || item.url;
    row.querySelector(".history-item-url").textContent = item.url;
    row.addEventListener("click", () => {
      urlInput.value = item.url;
      updateDetectedBadge();
      analyzeCurrentUrl(item.url, "");
    });
    historyList.appendChild(row);
  }
}

function updateDetectedBadge() {
  const val = urlInput.value.trim();
  clearBtn.classList.toggle("hidden", !val);
  const platform = detectPlatformClient(val);
  if (platform !== "unknown") {
    detectedPlatformTag.textContent = platform;
    detectedPlatformTag.classList.remove("hidden");
  } else {
    detectedPlatformTag.classList.add("hidden");
  }
}

function renderBreadcrumbs(currentDir) {
  teraboxBreadcrumbs.innerHTML = "";
  const rootBtn = document.createElement("button");
  rootBtn.type = "button";
  rootBtn.className = "crumb-btn";
  rootBtn.textContent = "Root";
  rootBtn.addEventListener("click", () => analyzeCurrentUrl(state.currentUrl, ""));
  teraboxBreadcrumbs.appendChild(rootBtn);

  if (!currentDir || currentDir === "/") return;

  const segments = currentDir.split("/").filter(Boolean);
  let acc = "";
  for (const seg of segments) {
    acc += "/" + seg;
    const sep = document.createElement("span");
    sep.className = "crumb-sep";
    sep.textContent = "/";
    teraboxBreadcrumbs.appendChild(sep);

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "crumb-btn";
    btn.textContent = seg;
    const targetDir = acc;
    btn.addEventListener("click", () => analyzeCurrentUrl(state.currentUrl, targetDir));
    teraboxBreadcrumbs.appendChild(btn);
  }
}

function getCategoryIconSvg(category) {
  if (category === "folder") {
    return `<svg class="tb-icon-fallback" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2V7z"/></svg>`;
  }
  if (category === "video") {
    return `<svg class="tb-icon-fallback" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="5" width="14" height="14" rx="2"/><path d="M17 10l4-2v8l-4-2v-4z"/></svg>`;
  }
  if (category === "image") {
    return `<svg class="tb-icon-fallback" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="8.5" cy="10.5" r="1.5"/><path d="M21 16l-5-5-4 4-2-2-7 6"/></svg>`;
  }
  if (category === "audio") {
    return `<svg class="tb-icon-fallback" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`;
  }
  return `<svg class="tb-icon-fallback" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>`;
}

async function openMediaModal(item) {
  mediaModalTitle.textContent = item.filename;

  teraboxVideoPlayer.pause();
  teraboxVideoPlayer.removeAttribute("src");
  teraboxVideoPlayer.classList.add("hidden");

  teraboxAudioPlayer.pause();
  teraboxAudioPlayer.removeAttribute("src");
  teraboxAudioPlayer.classList.add("hidden");

  teraboxImageViewer.removeAttribute("src");
  teraboxImageViewer.classList.add("hidden");

  teraboxPdfViewer.src = "about:blank";
  teraboxPdfViewer.classList.add("hidden");

  teraboxTextViewer.textContent = "";
  teraboxTextViewer.classList.add("hidden");

  teraboxDocFallback.classList.add("hidden");

  if (!item.dlink) {
    mediaModalDownloadBtn.classList.add("hidden");
    mediaModalDownloadBtn.removeAttribute("href");
    docFallbackTitle.textContent = item.filename;
    docFallbackMeta.textContent = `Tipe: ${item.category.toUpperCase()} • Ukuran: ${item.size_formatted}`;
    docFallbackNote.textContent =
      "Tautan unduh langsung belum tersedia untuk file ini. Pastikan cookie `ndus` masih aktif di menu Pengaturan.";
    teraboxDocFallback.classList.remove("hidden");
    mediaModal.classList.remove("hidden");
    return;
  }

  const streamUrl = buildProxyUrl(item.dlink, { download: false, filename: item.filename });
  const dlUrl = buildProxyUrl(item.dlink, { download: true, filename: item.filename });

  mediaModalDownloadBtn.href = dlUrl;
  mediaModalDownloadBtn.classList.remove("hidden");
  mediaModal.classList.remove("hidden");

  if (item.category === "video") {
    teraboxVideoPlayer.src = streamUrl;
    teraboxVideoPlayer.classList.remove("hidden");
  } else if (item.category === "audio") {
    teraboxAudioPlayer.src = streamUrl;
    teraboxAudioPlayer.classList.remove("hidden");
  } else if (item.category === "image") {
    teraboxImageViewer.src = streamUrl;
    teraboxImageViewer.classList.remove("hidden");
  } else if (item.category === "pdf") {
    teraboxPdfViewer.src = streamUrl;
    teraboxPdfViewer.classList.remove("hidden");
  } else if (item.category === "text") {
    teraboxTextViewer.textContent = "Memuat isi file teks...";
    teraboxTextViewer.classList.remove("hidden");
    try {
      const res = await fetch(streamUrl);
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }
      const rawText = await res.text();
      const maxChars = 512000;
      if (rawText.length > maxChars) {
        teraboxTextViewer.textContent =
          rawText.slice(0, maxChars) +
          "\n\n--- [Pratinjau dipotong pada 500 KB. Gunakan tombol Download untuk file lengkap] ---";
      } else {
        teraboxTextViewer.textContent = rawText || "(File kosong)";
      }
    } catch (err) {
      teraboxTextViewer.textContent = `Gagal memuat isi file teks: ${err.message}. Silakan gunakan tombol Download di atas.`;
    }
  } else {
    docFallbackTitle.textContent = item.filename;
    docFallbackMeta.textContent = `Tipe: ${item.category.toUpperCase()} • Ukuran: ${item.size_formatted}`;
    docFallbackNote.textContent =
      "Jenis file ini tidak dapat dipratinjau langsung di browser. Gunakan tombol Download di atas untuk mengunduh file ini.";
    teraboxDocFallback.classList.remove("hidden");
  }
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (!modal) return;
  modal.classList.add("hidden");
  if (modalId === "mediaModal") {
    teraboxVideoPlayer.pause();
    teraboxVideoPlayer.removeAttribute("src");
    teraboxAudioPlayer.pause();
    teraboxAudioPlayer.removeAttribute("src");
    teraboxPdfViewer.src = "about:blank";
    teraboxTextViewer.textContent = "";
  }
}

function renderTeraboxResult(data) {
  teraboxTitle.textContent = data.title || "TeraBox Share";
  teraboxOriginalLink.href = data.webpage_url || state.currentUrl;
  state.teraboxDir = data.current_dir || "";

  if (data.notice) {
    teraboxNoticeText.textContent = data.notice;
    teraboxNotice.classList.remove("hidden");
  } else {
    teraboxNotice.classList.add("hidden");
  }

  if (data.embed_url) {
    teraboxEmbedFrame.src = data.embed_url;
    teraboxEmbedWrap.classList.remove("hidden");
    const autoOpen = Boolean(data.requires_cookie);
    teraboxEmbedBody.classList.toggle("hidden", !autoOpen);
    toggleEmbedBtn.textContent = autoOpen ? "Sembunyikan Pemutar" : "Tampilkan Pemutar";
  } else {
    teraboxEmbedFrame.src = "about:blank";
    teraboxEmbedWrap.classList.add("hidden");
    teraboxEmbedBody.classList.add("hidden");
  }

  renderBreadcrumbs(data.current_dir);

  teraboxGrid.innerHTML = "";
  const items = data.items || [];
  teraboxEmpty.classList.toggle("hidden", items.length > 0);

  for (const item of items) {
    const card = document.createElement("article");
    card.className = "tb-item";

    const thumbBox = document.createElement("div");
    thumbBox.className = "tb-thumb";
    thumbBox.innerHTML = `<span class="tb-type-pill">${item.category}</span>`;

    if (item.thumbnail) {
      const img = document.createElement("img");
      img.src = item.thumbnail;
      img.alt = item.filename;
      img.loading = "lazy";
      img.referrerPolicy = "no-referrer";
      img.addEventListener("error", () => {
        img.remove();
        thumbBox.insertAdjacentHTML("beforeend", getCategoryIconSvg(item.category));
      });
      thumbBox.appendChild(img);
    } else {
      thumbBox.insertAdjacentHTML("beforeend", getCategoryIconSvg(item.category));
    }

    const body = document.createElement("div");
    body.className = "tb-body";

    const nameEl = document.createElement("div");
    nameEl.className = "tb-name";
    nameEl.textContent = item.filename;

    const metaEl = document.createElement("div");
    metaEl.className = "tb-meta";
    metaEl.textContent = item.is_dir ? "Folder" : `Ukuran: ${item.size_formatted}`;

    const actions = document.createElement("div");
    actions.className = "tb-actions";

    if (item.is_dir) {
      const openBtn = document.createElement("button");
      openBtn.type = "button";
      openBtn.className = "btn btn-primary";
      openBtn.textContent = "Buka Folder";
      openBtn.addEventListener("click", () => analyzeCurrentUrl(state.currentUrl, item.path));
      actions.appendChild(openBtn);
    } else {
      const viewBtn = document.createElement("button");
      viewBtn.type = "button";
      viewBtn.className = "btn btn-secondary";
      if (item.category === "video" || item.category === "audio") {
        viewBtn.textContent = "Putar";
      } else if (["image", "pdf", "text"].includes(item.category)) {
        viewBtn.textContent = "Lihat";
      } else {
        viewBtn.textContent = "Detail";
      }
      viewBtn.disabled = !item.dlink && item.category !== "document";
      viewBtn.addEventListener("click", () => openMediaModal(item));
      actions.appendChild(viewBtn);

      if (item.dlink) {
        const dlLink = document.createElement("a");
        dlLink.className = "btn btn-primary";
        dlLink.textContent = "Download";
        dlLink.href = buildProxyUrl(item.dlink, { download: true, filename: item.filename });
        actions.appendChild(dlLink);
      } else if (data.cookie_used) {
        const retryBtn = document.createElement("button");
        retryBtn.type = "button";
        retryBtn.className = "btn btn-ghost";
        retryBtn.textContent = "Muat Ulang";
        retryBtn.addEventListener("click", () => analyzeCurrentUrl(state.currentUrl, state.teraboxDir));
        actions.appendChild(retryBtn);
      } else {
        const lockedBtn = document.createElement("button");
        lockedBtn.type = "button";
        lockedBtn.className = "btn btn-ghost";
        lockedBtn.textContent = "Perlu Cookie";
        lockedBtn.addEventListener("click", () => cookieModal.classList.remove("hidden"));
        actions.appendChild(lockedBtn);
      }
    }

    body.append(nameEl, metaEl, actions);
    card.append(thumbBox, body);
    teraboxGrid.appendChild(card);
  }

  teraboxSection.classList.remove("hidden");
}

function parseFilenameFromHeader(disposition, fallback) {
  const match = (disposition || "").match(/filename="?([^"]+)"?/i);
  return match ? match[1] : fallback;
}

async function triggerSocialDownload(url, fmt, btn) {
  const originalHtml = btn.innerHTML;
  const allBtns = formatsGrid.querySelectorAll("button");
  allBtns.forEach((b) => (b.disabled = true));
  btn.innerHTML = `<span class="format-btn-title">Memproses...</span><span class="format-btn-sub">Mengunduh di server</span>`;

  downloadFeedback.textContent = `Menyiapkan ${fmt.label}. Mohon tunggu...`;
  downloadFeedback.className = "alert alert-info";
  downloadFeedback.classList.remove("hidden");

  try {
    const params = new URLSearchParams({
      url,
      format_id: fmt.format_id,
      audio_only: fmt.audio_only ? "true" : "false",
    });
    const res = await fetch(`/api/download?${params.toString()}`);
    if (!res.ok) {
      let detail = "Gagal mengunduh media.";
      try {
        const errData = await res.json();
        detail = errData.detail || detail;
      } catch (_) {}
      throw new Error(detail);
    }

    const filename = parseFilenameFromHeader(
      res.headers.get("Content-Disposition"),
      `media.${fmt.ext}`
    );
    const blob = await res.blob();
    const objectUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = objectUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(objectUrl), 10000);

    downloadFeedback.textContent = `Selesai: "${filename}" berhasil diunduh.`;
  } catch (err) {
    downloadFeedback.textContent = err.message || "Terjadi kesalahan saat mengunduh.";
    downloadFeedback.className = "alert alert-error";
  } finally {
    btn.innerHTML = originalHtml;
    allBtns.forEach((b) => (b.disabled = false));
  }
}

function renderSocialResult(data) {
  socialPlatformBadge.textContent = data.platform;
  socialPlatformBadge.className = "tag tag-accent";
  socialUploader.textContent = data.uploader && data.uploader !== "-" ? `@${data.uploader}` : "";
  socialTitle.textContent = data.title || "Media";
  socialDuration.textContent = data.duration_formatted || "-";

  if (data.thumbnail) {
    socialThumb.src = data.thumbnail;
    socialThumb.classList.remove("hidden");
  } else {
    socialThumb.removeAttribute("src");
  }

  state.previewUrl = data.preview_url || null;
  if (state.previewUrl) {
    toggleSocialPreviewBtn.classList.remove("hidden");
    toggleSocialPreviewBtn.textContent = "Putar Pratinjau";
  } else {
    toggleSocialPreviewBtn.classList.add("hidden");
  }

  formatsGrid.innerHTML = "";
  for (const fmt of data.formats || []) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "format-btn";
    btn.innerHTML = `
      <span class="format-btn-title">${fmt.label}</span>
      <span class="format-btn-sub">${fmt.ext.toUpperCase()} • ${fmt.size_formatted || "Otomatis"}</span>
    `;
    btn.addEventListener("click", () => triggerSocialDownload(data.webpage_url || state.currentUrl, fmt, btn));
    formatsGrid.appendChild(btn);
  }

  socialSection.classList.remove("hidden");
}

async function analyzeCurrentUrl(url, dirPath = "") {
  const cleanUrl = (url || "").trim();
  if (!cleanUrl) return;

  hideError();
  hideResults();
  state.currentUrl = cleanUrl;
  setLoading(true, dirPath ? `Membuka folder ${dirPath}...` : "Menganalisis tautan media...");

  const headers = { "Content-Type": "application/json" };
  const cookie = getSavedCookie();
  if (cookie) {
    headers["X-Terabox-Cookie"] = cookie;
  }

  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers,
      body: JSON.stringify({ url: cleanUrl, dir: dirPath }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Gagal memproses tautan.");
    }

    if (data.platform === "terabox") {
      renderTeraboxResult(data);
    } else {
      renderSocialResult(data);
    }

    if (!dirPath) {
      saveHistory({
        platform: data.platform,
        title: data.title,
        url: cleanUrl,
      });
    }
  } catch (err) {
    showError(err.message || "Terjadi kesalahan saat menganalisis tautan.");
  } finally {
    setLoading(false);
  }
}

const MOBILE_FILE_SNAPSHOT_MAX_BYTES = 45 * 1024 * 1024;

function snapshotFileIfSmall(file) {
  if (file && file.size > 0 && file.size <= MOBILE_FILE_SNAPSHOT_MAX_BYTES) {
    file._snapshotPromise = file
      .arrayBuffer()
      .then(
        (buf) =>
          new File([buf], file.name || "media", {
            type: file.type || "",
            lastModified: file.lastModified || Date.now(),
          })
      )
      .catch(() => file);
  }
  return file;
}

// Shared upload zone & segmented button binding
function bindUploadZone(dropZoneEl, inputEl, onSelect) {
  inputEl.addEventListener("change", () => {
    const file = inputEl.files && inputEl.files[0];
    onSelect(file ? snapshotFileIfSmall(file) : null);
  });
  dropZoneEl.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZoneEl.classList.add("drag-over");
  });
  dropZoneEl.addEventListener("dragleave", () => {
    dropZoneEl.classList.remove("drag-over");
  });
  dropZoneEl.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZoneEl.classList.remove("drag-over");
    const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (file) onSelect(snapshotFileIfSmall(file));
  });
}

document.querySelectorAll(".segmented").forEach((groupEl) => {
  const groupName = groupEl.dataset.group;
  groupEl.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      groupEl.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const val = btn.dataset.value;
      if (groupName === "resolution") state.enhanceResolution = val;
      if (groupName === "preset") state.enhancePreset = val;
      if (groupName === "fps") state.enhanceFps = val;
      if (groupName === "hdrMode") state.enhanceHdrMode = val;
      if (groupName === "photoScale") state.photoScale = val;
      if (groupName === "photoPreset") state.photoPreset = val;
      if (groupName === "photoFormat") state.photoFormat = val;
      if (groupName === "socialPlatform") {
        state.socialPlatform = val;
        socialSpecSummary.innerHTML = SOCIAL_SPECS_COPY[val] || SOCIAL_SPECS_COPY.instagram;
      }
      if (groupName === "socialStrength") state.socialStrength = val;
    });
  });
});

function uploadFormDataWithProgress(url, formData, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", url, true);

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && typeof onProgress === "function") {
        const pct = Math.min(100, Math.round((e.loaded / e.total) * 100));
        onProgress(pct);
      }
    };

    xhr.onload = () => {
      let data = {};
      try {
        data = JSON.parse(xhr.responseText || "{}");
      } catch (_) {}
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(data);
      } else {
        reject(new Error(data.detail || `Server menolak permintaan (HTTP ${xhr.status}).`));
      }
    };

    xhr.onerror = () => {
      reject(new Error("Koneksi internet terputus saat mengunggah. Cek sinyal HP lalu coba lagi."));
    };
    xhr.onabort = () => {
      reject(new Error("Unggahan dibatalkan."));
    };
    xhr.send(formData);
  });
}

function sleepMs(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function uploadFileInChunks(file, kind, onProgress) {
  let safeFile = file;
  if (file && file._snapshotPromise) {
    safeFile = await file._snapshotPromise;
  }
  if (!safeFile || !safeFile.size) {
    throw new Error("File kosong atau tidak terbaca dari penyimpanan HP.");
  }

  const initRes = await fetch("/api/uploads/init", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      filename: safeFile.name || "media",
      total_size: safeFile.size,
      content_type: safeFile.type || "",
      kind,
    }),
  });

  let initData = {};
  try {
    initData = await initRes.json();
  } catch (_) {}
  if (!initRes.ok || !initData.upload_id) {
    throw new Error(initData.detail || `Gagal memulai unggahan (HTTP ${initRes.status}).`);
  }

  const uploadId = initData.upload_id;
  const chunkSize = initData.chunk_size || 2 * 1024 * 1024;
  let offset = 0;
  let index = 0;

  while (offset < safeFile.size) {
    const end = Math.min(offset + chunkSize, safeFile.size);
    let buffer;
    try {
      buffer = await safeFile.slice(offset, end).arrayBuffer();
    } catch (_) {
      throw new Error(
        "Izin baca file dari galeri HP kedaluwarsa. Pilih ulang file-nya lalu langsung tekan tombol proses."
      );
    }

    let lastErr = null;
    for (let attempt = 1; attempt <= 4; attempt += 1) {
      try {
        const res = await fetch(
          `/api/uploads/${encodeURIComponent(uploadId)}/chunk?index=${index}`,
          {
            method: "POST",
            headers: { "Content-Type": "application/octet-stream" },
            body: buffer,
          }
        );
        if (res.ok) {
          lastErr = null;
          break;
        }
        let errData = {};
        try {
          errData = await res.json();
        } catch (_) {}
        const msg = errData.detail || `Server menolak potongan ke-${index + 1} (HTTP ${res.status}).`;
        if (res.status < 500) {
          throw new Error(msg);
        }
        lastErr = new Error(msg);
      } catch (err) {
        if (err && err.message && err.message.startsWith("Server menolak")) {
          throw err;
        }
        lastErr = new Error(
          "Koneksi internet terputus saat mengunggah. Cek sinyal HP lalu coba lagi."
        );
      }
      if (attempt < 4) {
        await sleepMs(600 * attempt);
      }
    }

    if (lastErr) {
      throw lastErr;
    }

    offset = end;
    index += 1;
    if (typeof onProgress === "function") {
      onProgress(Math.min(100, Math.round((end / safeFile.size) * 100)));
    }
  }

  return uploadId;
}

async function startJobFromUpload(url, payload) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  let data = {};
  try {
    data = await res.json();
  } catch (_) {}
  if (!res.ok) {
    throw new Error(data.detail || `Gagal memulai proses di server (HTTP ${res.status}).`);
  }
  return data;
}

async function pollJobUntilDone(jobId, onTick) {
  const startedAt = Date.now();
  let consecutiveFailures = 0;

  while (true) {
    const elapsedSecs = Math.floor((Date.now() - startedAt) / 1000);
    if (typeof onTick === "function") {
      onTick(elapsedSecs);
    }

    try {
      const res = await fetch(`/api/jobs/${jobId}`, { cache: "no-store" });
      if (!res.ok) {
        if (res.status === 502 || res.status === 503 || res.status === 504) {
          consecutiveFailures += 1;
          if (consecutiveFailures >= 3) {
            throw new Error(
              "Server cloud sempat restart karena ukuran/resolusi video terlalu berat untuk RAM gratis. Coba gunakan 1080p SDR atau video yang lebih pendek."
            );
          }
          await sleepMs(1500);
          continue;
        }
        let detail = `Gagal memeriksa status proses (HTTP ${res.status}).`;
        try {
          detail = (await res.json()).detail || detail;
        } catch (_) {}
        throw new Error(detail);
      }
      consecutiveFailures = 0;
      const data = await res.json();
      if (data.status === "done") return data;
      if (data.status === "error") {
        throw new Error(data.error || "Gagal memproses media di server.");
      }
    } catch (err) {
      if (err instanceof TypeError || /fetch|network/i.test(err.message || "")) {
        consecutiveFailures += 1;
        if (consecutiveFailures > 5) {
          throw new Error("Koneksi ke server terputus saat memproses. Coba periksa jaringan Wi-Fi Anda.");
        }
      } else {
        throw err;
      }
    }

    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
}

// 1) HD-in Video
bindUploadZone(enhanceDropZone, enhanceFileInput, (file) => {
  enhanceErrorBanner.classList.add("hidden");
  if (!file) {
    state.enhanceFile = null;
    enhanceFileTitle.textContent = "Pilih atau jatuhkan video dari Galeri / PC";
    enhanceFileMeta.textContent = "Format MP4, MOV, MKV, WebM • Maksimal 500 MB";
    enhanceSubmitBtn.disabled = true;
    return;
  }
  state.enhanceFile = file;
  enhanceFileTitle.textContent = file.name;
  enhanceFileMeta.textContent = `Ukuran asli: ${formatBytesClient(file.size)}`;
  enhanceSubmitBtn.disabled = false;
});

enhanceForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.enhanceFile) return;

  enhanceErrorBanner.classList.add("hidden");
  enhanceResultCard.classList.add("hidden");
  enhanceResultVideo.pause();
  enhanceResultVideo.removeAttribute("src");

  const spinner = enhanceSubmitBtn.querySelector(".spinner");
  const label = enhanceSubmitBtn.querySelector(".btn-label");
  enhanceSubmitBtn.disabled = true;
  spinner.classList.remove("hidden");
  label.textContent = "Memproses HD...";

  const hdrLabel = state.enhanceHdrMode === "hdr10plus" ? " • HDR10+ 10-bit" : "";
  enhanceStatusText.textContent = "Mengunggah 0%...";

  try {
    const uploadId = await uploadFileInChunks(state.enhanceFile, "enhance", (pct) => {
      enhanceStatusText.textContent =
        pct < 100
          ? `Mengunggah ${pct}%...`
          : `Memproses ke ${state.enhanceResolution}${hdrLabel} di server...`;
    });

    const startedJob = await startJobFromUpload("/api/jobs/enhance-video/from-upload", {
      upload_id: uploadId,
      resolution: state.enhanceResolution,
      preset: state.enhancePreset,
      fps: state.enhanceFps,
      hdr_mode: state.enhanceHdrMode,
    });

    const jobResult = await pollJobUntilDone(startedJob.job_id, (secs) => {
      enhanceStatusText.textContent = `Memproses ${state.enhanceResolution}${hdrLabel} (${secs} detik)...`;
    });

    enhanceResultName.textContent = jobResult.filename;
    enhanceResultMeta.textContent = `Resolusi ${state.enhanceResolution}${hdrLabel} • Ukuran hasil: ${formatBytesClient(jobResult.file_size)}`;
    enhanceDownloadBtn.href = jobResult.download_url;
    enhanceDownloadBtn.download = jobResult.filename;
    enhanceResultVideo.src = jobResult.preview_url;
    enhanceResultCard.classList.remove("hidden");
    enhanceStatusText.textContent = "Selesai diproses.";
  } catch (err) {
    enhanceErrorBanner.textContent = err.message || "Terjadi kesalahan saat memproses video.";
    enhanceErrorBanner.classList.remove("hidden");
    enhanceStatusText.textContent = "";
  } finally {
    enhanceSubmitBtn.disabled = false;
    spinner.classList.add("hidden");
    label.textContent = "Proses Jadi HD";
  }
});

// 2) HD-in Foto
bindUploadZone(enhancePhotoDropZone, enhancePhotoFileInput, (file) => {
  enhancePhotoErrorBanner.classList.add("hidden");
  if (!file) {
    state.photoFile = null;
    enhancePhotoFileTitle.textContent = "Pilih atau jatuhkan foto dari Galeri / PC";
    enhancePhotoFileMeta.textContent = "Format JPG, PNG, WebP • Maksimal 100 MB";
    enhancePhotoSubmitBtn.disabled = true;
    return;
  }
  state.photoFile = file;
  enhancePhotoFileTitle.textContent = file.name;
  enhancePhotoFileMeta.textContent = `Ukuran asli: ${formatBytesClient(file.size)}`;
  enhancePhotoSubmitBtn.disabled = false;
});

enhancePhotoForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.photoFile) return;

  enhancePhotoErrorBanner.classList.add("hidden");
  enhancePhotoResultCard.classList.add("hidden");
  if (state.photoObjectUrl) {
    URL.revokeObjectURL(state.photoObjectUrl);
    state.photoObjectUrl = null;
  }

  const spinner = enhancePhotoSubmitBtn.querySelector(".spinner");
  const label = enhancePhotoSubmitBtn.querySelector(".btn-label");
  enhancePhotoSubmitBtn.disabled = true;
  spinner.classList.remove("hidden");
  label.textContent = "Memproses Foto...";
  enhancePhotoStatusText.textContent = "Mengunggah 0%...";

  try {
    const uploadId = await uploadFileInChunks(state.photoFile, "photo", (pct) => {
      enhancePhotoStatusText.textContent =
        pct < 100
          ? `Mengunggah ${pct}%...`
          : `Meningkatkan skala ${state.photoScale}x di server...`;
    });

    const startedJob = await startJobFromUpload("/api/jobs/enhance-photo/from-upload", {
      upload_id: uploadId,
      scale: Number(state.photoScale),
      preset: state.photoPreset,
      output_format: state.photoFormat,
    });

    const jobResult = await pollJobUntilDone(startedJob.job_id, (secs) => {
      enhancePhotoStatusText.textContent = `Meningkatkan foto ${state.photoScale}x (${secs} detik)...`;
    });

    enhancePhotoResultName.textContent = jobResult.filename;
    const dimText = jobResult.dimensions || `${state.photoScale}x`;
    enhancePhotoResultMeta.textContent = `Dimensi ${dimText} • Ukuran hasil: ${formatBytesClient(jobResult.file_size)}`;
    enhancePhotoDownloadBtn.href = jobResult.download_url;
    enhancePhotoDownloadBtn.download = jobResult.filename;
    enhancePhotoResultImg.src = jobResult.preview_url;
    enhancePhotoResultCard.classList.remove("hidden");
    enhancePhotoStatusText.textContent = "Selesai diproses.";
  } catch (err) {
    enhancePhotoErrorBanner.textContent = err.message || "Terjadi kesalahan saat memproses foto.";
    enhancePhotoErrorBanner.classList.remove("hidden");
    enhancePhotoStatusText.textContent = "";
  } finally {
    enhancePhotoSubmitBtn.disabled = false;
    spinner.classList.add("hidden");
    label.textContent = "Proses Foto HD";
  }
});

// 3) Anti-Kompresi Sosmed
bindUploadZone(socialTranscodeDropZone, socialTranscodeFileInput, (file) => {
  socialTranscodeErrorBanner.classList.add("hidden");
  if (!file) {
    state.socialFile = null;
    socialTranscodeFileTitle.textContent = "Pilih video atau foto dari Galeri / PC";
    socialTranscodeFileMeta.textContent = "Otomatis mendeteksi Video (maks. 500 MB) atau Foto (maks. 100 MB)";
    socialTranscodeSubmitBtn.disabled = true;
    return;
  }
  state.socialFile = file;
  const kind = (file.type || "").startsWith("image/") ? "Foto" : "Video";
  socialTranscodeFileTitle.textContent = file.name;
  socialTranscodeFileMeta.textContent = `${kind} • Ukuran asli: ${formatBytesClient(file.size)}`;
  socialTranscodeSubmitBtn.disabled = false;
});

socialTranscodeForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.socialFile) return;

  socialTranscodeErrorBanner.classList.add("hidden");
  socialTranscodeResultCard.classList.add("hidden");
  socialTranscodeResultVideo.pause();
  socialTranscodeResultVideo.classList.add("hidden");
  socialTranscodeResultVideo.removeAttribute("src");
  socialTranscodeResultImg.classList.add("hidden");
  socialTranscodeResultImg.removeAttribute("src");

  const spinner = socialTranscodeSubmitBtn.querySelector(".spinner");
  const label = socialTranscodeSubmitBtn.querySelector(".btn-label");
  socialTranscodeSubmitBtn.disabled = true;
  spinner.classList.remove("hidden");
  label.textContent = "Mengoptimalkan...";
  socialTranscodeStatusText.textContent = "Mengunggah 0%...";

  try {
    const uploadId = await uploadFileInChunks(state.socialFile, "social", (pct) => {
      socialTranscodeStatusText.textContent =
        pct < 100
          ? `Mengunggah ${pct}%...`
          : `Mengoptimalkan untuk ${state.socialPlatform} di server...`;
    });

    const startedJob = await startJobFromUpload("/api/jobs/transcode-social/from-upload", {
      upload_id: uploadId,
      platform: state.socialPlatform,
      strength: state.socialStrength,
    });

    const jobResult = await pollJobUntilDone(startedJob.job_id, (secs) => {
      socialTranscodeStatusText.textContent = `Mengoptimalkan untuk ${state.socialPlatform} (${secs} detik)...`;
    });

    socialTranscodeResultName.textContent = jobResult.filename;
    const dimText = jobResult.dimensions ? ` • Dimensi ${jobResult.dimensions}` : "";
    socialTranscodeResultMeta.textContent = `Target ${state.socialPlatform.toUpperCase()}${dimText} • Ukuran hasil: ${formatBytesClient(jobResult.file_size)}`;
    socialTranscodeDownloadBtn.href = jobResult.download_url;
    socialTranscodeDownloadBtn.download = jobResult.filename;

    if (jobResult.media_type === "photo") {
      socialTranscodeResultImg.src = jobResult.preview_url;
      socialTranscodeResultImg.classList.remove("hidden");
    } else {
      socialTranscodeResultVideo.src = jobResult.preview_url;
      socialTranscodeResultVideo.classList.remove("hidden");
    }

    socialTranscodeResultCard.classList.remove("hidden");
    socialTranscodeStatusText.textContent = "Siap diunggah.";
  } catch (err) {
    socialTranscodeErrorBanner.textContent = err.message || "Terjadi kesalahan saat transcode.";
    socialTranscodeErrorBanner.classList.remove("hidden");
    socialTranscodeStatusText.textContent = "";
  } finally {
    socialTranscodeSubmitBtn.disabled = false;
    spinner.classList.add("hidden");
    label.textContent = "Optimalkan Siap Upload";
  }
});

// Tab & Downloader Event Listeners
Object.entries(MODE_VIEWS).forEach(([key, entry]) => {
  entry.tab.addEventListener("click", () => switchMode(key));
});

analyzeForm.addEventListener("submit", (e) => {
  e.preventDefault();
  analyzeCurrentUrl(urlInput.value, "");
});

urlInput.addEventListener("input", updateDetectedBadge);

pasteBtn.addEventListener("click", async () => {
  try {
    const text = await navigator.clipboard.readText();
    if (text) {
      urlInput.value = text.trim();
      updateDetectedBadge();
      urlInput.focus();
    }
  } catch (_) {
    showError("Browser tidak mengizinkan tempel otomatis. Silakan tempel manual.");
  }
});

clearBtn.addEventListener("click", () => {
  urlInput.value = "";
  updateDetectedBadge();
  hideError();
  urlInput.focus();
});

document.querySelectorAll(".pill").forEach((pill) => {
  pill.addEventListener("click", () => {
    document.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
    pill.classList.add("active");
    const key = pill.dataset.platform || "all";
    state.selectedPill = key;
    platformHint.innerHTML = PLATFORM_HINTS[key] || PLATFORM_HINTS.all;
  });
});

toggleEmbedBtn.addEventListener("click", () => {
  const isHidden = teraboxEmbedBody.classList.contains("hidden");
  teraboxEmbedBody.classList.toggle("hidden", !isHidden);
  toggleEmbedBtn.textContent = isHidden ? "Sembunyikan Pemutar" : "Tampilkan Pemutar";
});

toggleSocialPreviewBtn.addEventListener("click", () => {
  if (!state.previewUrl) return;
  const isHidden = socialInlinePlayerWrap.classList.contains("hidden");
  if (isHidden) {
    socialVideoPlayer.src = buildProxyUrl(state.previewUrl, { download: false, filename: "preview.mp4" });
    socialInlinePlayerWrap.classList.remove("hidden");
    socialVideoPlayer.play().catch(() => {});
    toggleSocialPreviewBtn.textContent = "Tutup Pratinjau";
  } else {
    socialVideoPlayer.pause();
    socialVideoPlayer.removeAttribute("src");
    socialInlinePlayerWrap.classList.add("hidden");
    toggleSocialPreviewBtn.textContent = "Putar Pratinjau";
  }
});

openLanModalBtn.addEventListener("click", () => {
  lanUrlText.textContent = state.lanUrl || window.location.origin;
  lanModal.classList.remove("hidden");
});

copyLanUrlBtn.addEventListener("click", async () => {
  const txt = lanUrlText.textContent || "";
  try {
    await navigator.clipboard.writeText(txt);
    copyLanUrlBtn.textContent = "Tersalin";
    setTimeout(() => {
      copyLanUrlBtn.textContent = "Salin Link";
    }, 1500);
  } catch (_) {}
});

openCookieModalBtn.addEventListener("click", () => {
  cookieInput.value = getSavedCookie();
  cookieModal.classList.remove("hidden");
});

noticeCookieBtn.addEventListener("click", () => {
  cookieInput.value = getSavedCookie();
  cookieModal.classList.remove("hidden");
});

saveCookieBtn.addEventListener("click", () => {
  const val = cookieInput.value.trim();
  if (val) {
    localStorage.setItem(STORAGE_COOKIE_KEY, val);
  } else {
    localStorage.removeItem(STORAGE_COOKIE_KEY);
  }
  updateCookieBadge();
  closeModal("cookieModal");
  if (state.currentUrl && detectPlatformClient(state.currentUrl) === "terabox") {
    analyzeCurrentUrl(state.currentUrl, state.teraboxDir);
  }
});

removeCookieBtn.addEventListener("click", () => {
  localStorage.removeItem(STORAGE_COOKIE_KEY);
  cookieInput.value = "";
  updateCookieBadge();
  closeModal("cookieModal");
});

clearHistoryBtn.addEventListener("click", () => {
  localStorage.removeItem(STORAGE_HISTORY_KEY);
  renderHistory();
});

document.querySelectorAll("[data-close-modal]").forEach((el) => {
  el.addEventListener("click", () => closeModal(el.dataset.closeModal));
});

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    closeModal("mediaModal");
    closeModal("lanModal");
    closeModal("cookieModal");
  }
});

// Horizontal iPhone-style swipe between main tabs on mobile
let touchStartX = 0;
let touchStartY = 0;
let touchIgnore = false;
const mainEl = document.querySelector("main");

mainEl.addEventListener(
  "touchstart",
  (e) => {
    if (e.touches.length !== 1) return;
    const tgt = e.target;
    touchIgnore = Boolean(
      tgt.closest("input, textarea, select, video, iframe, pre, .breadcrumbs")
    );
    touchStartX = e.touches[0].clientX;
    touchStartY = e.touches[0].clientY;
  },
  { passive: true }
);

mainEl.addEventListener(
  "touchend",
  (e) => {
    if (touchIgnore || e.changedTouches.length !== 1) return;
    const dx = e.changedTouches[0].clientX - touchStartX;
    const dy = e.changedTouches[0].clientY - touchStartY;
    if (Math.abs(dx) >= 64 && Math.abs(dy) < 45) {
      const idx = MODE_ORDER.indexOf(state.activeMode);
      if (dx < 0 && idx < MODE_ORDER.length - 1) {
        switchMode(MODE_ORDER[idx + 1]);
      } else if (dx > 0 && idx > 0) {
        switchMode(MODE_ORDER[idx - 1]);
      }
    }
  },
  { passive: true }
);

window.addEventListener("resize", () => {
  const activeEntry = MODE_VIEWS[state.activeMode];
  if (activeEntry) positionModeSlider(activeEntry.tab);
});

// Init
updateCookieBadge();
renderHistory();
checkServerHealth();
requestAnimationFrame(() => positionModeSlider(MODE_VIEWS[state.activeMode].tab));
