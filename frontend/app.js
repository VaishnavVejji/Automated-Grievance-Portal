// ============================================================
//  CONFIGURATION
// ============================================================
const API = "http://127.0.0.1:8000";

// ============================================================
//  NAVIGATION HISTORY (for back button)
// ============================================================
const navHistory = [];

function goBack() {
    if (navHistory.length > 1) {
        navHistory.pop(); // remove current
        const prev = navHistory.pop(); // get previous
        navigateTo(prev, false); // false = don't push to history
    }
    updateBackBtn();
}

function updateBackBtn() {
    const btn = document.getElementById("back-btn");
    if (!btn) return;
    const currentScreen = navHistory[navHistory.length - 1];
    const showBack = navHistory.length > 1 && currentScreen !== "home";
    btn.style.display = showBack ? "flex" : "none";
}

// ============================================================
//  AUTH HELPERS
// ============================================================
let authMode = "login";

function setAuthMode(mode) {
    authMode = mode;
    const isSignup = mode === "signup";
    document.getElementById("name-group").style.display = isSignup ? "block" : "none";
    document.getElementById("confirm-group").style.display = isSignup ? "block" : "none";
    document.getElementById("location-group").style.display = isSignup ? "block" : "none";
    document.getElementById("forgot-link").style.display = isSignup ? "none" : "block";
    document.getElementById("auth-btn-label").textContent = isSignup ? "Create Account" : "Login Securely";
    document.getElementById("pass-label").textContent = isSignup ? "Create Password" : "Password";
    document.getElementById("btn-login").classList.toggle("active", !isSignup);
    document.getElementById("btn-signup").classList.toggle("active", isSignup);
}

function showAuthError(msg) {
    const box = document.getElementById("auth-error");
    if (box) { box.textContent = msg; box.style.display = "block"; }
}
function clearAuthError() {
    const box = document.getElementById("auth-error");
    if (box) { box.style.display = "none"; box.textContent = ""; }
}

async function handleAuth(event) {
    event.preventDefault();
    clearAuthError();
    const phone = document.getElementById("phone").value.trim();
    const password = document.getElementById("password").value;
    const btn = document.getElementById("auth-submit");
    const label = document.getElementById("auth-btn-label");
    btn.disabled = true;
    label.textContent = authMode === "signup" ? "Creating…" : "Logging in…";

    try {
        if (authMode === "signup") {
            const name = document.getElementById("full-name").value.trim();
            const district = document.getElementById("user-district").value;
            const locality = document.getElementById("user-locality")?.value || "";
            const confirm = document.getElementById("confirm-pass").value;
            if (password !== confirm) { showAuthError("Passwords do not match."); return; }
            if (!name || !district) { showAuthError("Please fill all fields."); return; }

            const res = await fetch(`${API}/auth/citizen/register`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name, phone, password, district, locality }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Registration failed.");
            alert("Account created! Please login.");
            setAuthMode("login");
            return;
        }

        // Login
        const res = await fetch(`${API}/auth/citizen/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ phone, password }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Login failed.");

        localStorage.setItem("citizen_session", JSON.stringify(data.user));
        enterApp();

    } catch (err) {
        showAuthError(err.message);
    } finally {
        btn.disabled = false;
        label.textContent = authMode === "signup" ? "Create Account" : "Login Securely";
    }
}

function enterApp() {
    const session = JSON.parse(localStorage.getItem("citizen_session") || "{}");

    // Null-safe helper — won't crash if profile modal IDs are missing
    const setEl = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };

    // Update avatar / name in profile panel
    const initial = (session.name || "C")[0].toUpperCase();
    document.querySelectorAll(".avatar, #pm-avatar").forEach(el => el.textContent = initial);
    setEl("pm-name", session.name || "Citizen");
    setEl("pm-phone", session.phone || "—");
    setEl("pm-district", session.district || "—");
    setEl("pm-locality", session.locality || "—");
    setEl("pm-joined", session.joined || "—");

    document.getElementById("screen-auth").classList.remove("active");
    document.getElementById("global-navbar").classList.remove("hidden");
    document.getElementById("bottom-nav").classList.remove("hidden");
    window.scrollTo(0, 0);
    navHistory.length = 0;
    navigateTo("home");
    loadRecentActivity();
}

function logoutCitizen() {
    localStorage.removeItem("citizen_session");
    closeProfileModal();

    // Reset auth form so user can log in fresh
    const form = document.getElementById("auth-form");
    if (form) form.reset();
    authMode = "login";
    setAuthMode("login");

    document.getElementById("global-navbar").classList.add("hidden");
    document.getElementById("bottom-nav").classList.add("hidden");
    document.querySelectorAll(".screen").forEach(s => s.classList.remove("active"));
    document.getElementById("screen-auth").classList.add("active");
    window.scrollTo(0, 0);
}


function togglePass() {
    const input = document.getElementById("password");
    input.type = input.type === "password" ? "text" : "password";
}

// District → Locality data
const LOCALITIES = {
    "Thiruvananthapuram": ["Kazhakoottam", "Pattom", "Kesavadasapuram", "Nemom", "Vanchiyoor"],
    "Kollam": ["Chinnakada", "Polayathode", "Kottiyam", "Kundara"],
    "Ernakulam": ["Kakkanad", "Edapally", "Aluva", "Perumbavoor", "Thrikkakara"],
    "Kozhikode": ["Calicut Beach", "Mavoor Road", "Nadakkavu", "Feroke"],
    "Thrissur": ["Thrissur City", "Irinjalakuda", "Chalakudy"],
};

function populateUserLocality() {
    const district = document.getElementById("user-district").value;
    const group = document.getElementById("locality-group-user");
    const sel = document.getElementById("user-locality");
    const locs = LOCALITIES[district];
    if (locs) {
        sel.innerHTML = `<option value="">Select locality…</option>` + locs.map(l => `<option>${l}</option>`).join("");
        group.style.display = "block";
    } else {
        group.style.display = "none";
    }
}

// ============================================================
//  NAVIGATION
// ============================================================
function navigateTo(screen, pushHistory = true) {
    document.querySelectorAll(".screen").forEach(s => s.classList.remove("active"));
    document.getElementById("screen-" + screen).classList.add("active");
    document.querySelectorAll(".nav-tab").forEach(t => t.classList.remove("active"));
    const tab = document.getElementById("tab-" + screen);
    if (tab) tab.classList.add("active");
    // Scroll to top so the login screen never bleeds through
    window.scrollTo({ top: 0, behavior: "instant" });
    // Track history
    if (pushHistory) navHistory.push(screen);
    updateBackBtn();
    if (screen === "tracker") loadTrackerComplaints();
}

function afterSuccess() {
    document.getElementById("success-overlay").classList.add("hidden");
    navigateTo("tracker");
}

// ============================================================
//  COMPLAINT SUBMISSION
// ============================================================
let uploadedFiles = [];
let taggedLocation = null; // stores "lat,lng" string after GPS tag

// What to do after warning is accepted (upload or camera)
let _pendingPhotoAction = null;

function triggerImageUpload() {
    _pendingPhotoAction = "upload";
    showPhotoWarning();
}

function showPhotoWarning() {
    const m = document.getElementById("photo-warning-modal");
    if (m) m.style.display = "flex";
}

function closePhotoWarning() {
    const m = document.getElementById("photo-warning-modal");
    if (m) m.style.display = "none";
    _pendingPhotoAction = null;
}

function proceedWithPhoto() {
    const action = _pendingPhotoAction; // save before closePhotoWarning nulls it
    closePhotoWarning();
    if (action === "upload") {
        document.getElementById("image-upload").click();
    } else if (action === "camera") {
        _openCameraStream();
    }
}

function showPhotoPreview(files) {
    const wrap = document.getElementById("image-preview-wrap");
    wrap.innerHTML = "";
    wrap.classList.remove("hidden");
    files.forEach(file => {
        const reader = new FileReader();
        reader.onload = e => {
            const img = document.createElement("img");
            img.src = e.target.result;
            img.className = "preview-img";
            img.style.cssText = "width:100%;max-height:220px;object-fit:cover;border-radius:10px;border:2px solid #3b82f6;display:block;margin-bottom:6px";
            wrap.appendChild(img);
        };
        reader.readAsDataURL(file);
    });
    const removeRow = document.getElementById("remove-photo-row");
    if (removeRow) removeRow.style.display = "block";
}

function previewImages(event) {
    uploadedFiles = Array.from(event.target.files);
    showPhotoPreview(uploadedFiles);
}

function removePhoto() {
    uploadedFiles = [];
    const wrap = document.getElementById("image-preview-wrap");
    if (wrap) { wrap.innerHTML = ""; wrap.classList.add("hidden"); }
    const removeRow = document.getElementById("remove-photo-row");
    if (removeRow) removeRow.style.display = "none";
    const inp = document.getElementById("image-upload");
    if (inp) inp.value = "";
}

let cameraStream = null;

async function openCameraModal() {
    _pendingPhotoAction = "camera";
    showPhotoWarning();
}

async function _openCameraStream() {
    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
        const video = document.getElementById("camera-feed");
        video.srcObject = cameraStream;
        document.getElementById("camera-modal").classList.remove("hidden");
    } catch (err) {
        alert("Camera access denied or unavailable.");
    }
}

function closeCameraModal() {
    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
    }
    const video = document.getElementById("camera-feed");
    video.srcObject = null;
    document.getElementById("camera-modal").classList.add("hidden");
}

function closeCameraModalContainer(e) {
    if (e.target.id === "camera-modal") closeCameraModal();
}

function capturePhoto() {
    const video = document.getElementById("camera-feed");
    if (!video.videoWidth) return;
    const canvas = document.getElementById("camera-canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob((blob) => {
        const file = new File([blob], "camera_capture_" + Date.now() + ".jpg", { type: "image/jpeg" });
        uploadedFiles.push(file);
        showPhotoPreview(uploadedFiles);
        closeCameraModal();
    }, "image/jpeg", 0.8);
}

function tagLocation() {
    if (!navigator.geolocation) { alert("Geolocation not supported."); return; }
    const btn = document.querySelector('button[onclick="tagLocation()"]');
    if (btn) btn.textContent = "📍 Getting location…";
    navigator.geolocation.getCurrentPosition(async pos => {
        const lat = pos.coords.latitude.toFixed(6);
        const lng = pos.coords.longitude.toFixed(6);
        try {
            const res = await fetch(
                `https://nominatim.openstreetmap.org/reverse?lat=${lat}&lon=${lng}&format=json`,
                { headers: { "Accept-Language": "en" } }
            );
            const data = await res.json();
            const addr = data.address || {};
            // Build a concise readable name: suburb/village, city/town, state
            const parts = [
                addr.suburb || addr.village || addr.neighbourhood || addr.county,
                addr.city || addr.town || addr.district,
                addr.state
            ].filter(Boolean);
            taggedLocation = parts.length ? parts.join(", ") : `${lat},${lng}`;
        } catch {
            taggedLocation = `${lat},${lng}`; // fallback to coords if geocoding fails
        }
        if (btn) btn.innerHTML = taggedLocation;
    }, () => {
        if (btn) btn.innerHTML = 'Tag Location';
        alert("Could not get location. Please allow location access.");
    });
}

// ── Real Voice Recording + Live SpeechRecognition ────────────
let mediaRecorder = null;
let audioChunks = [];
let recordedBlob = null;
let recordingTimer = null;
let recordingSeconds = 0;
let speechRecognizer = null;
let liveTranscript = "";
let isRecording = false;        // module-level — used to control SpeechRecognition restart
const voiceLang = navigator.language || "ml-IN"; // use browser/OS language automatically



async function toggleRecording() {
    if (mediaRecorder && mediaRecorder.state === "recording") {
        // Stop both recorder and speech recognition
        isRecording = false;  // prevent onend from restarting
        mediaRecorder.stop();
        if (speechRecognizer) { try { speechRecognizer.stop(); } catch (e) { } }
        return;
    }

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        audioChunks = [];
        recordedBlob = null;
        recordingSeconds = 0;
        liveTranscript = "";
        isRecording = true;  // allow SpeechRecognition onend to restart

        // ── SpeechRecognition (Chrome/Edge native, real-time) ──
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;

        if (!SpeechRec) {
            document.getElementById("voice-status").textContent = "🎙 Recording… (transcription not supported in this browser)";
        } else {
            speechRecognizer = new SpeechRec();
            speechRecognizer.continuous = false; // false + onend restart is more reliable than continuous=true
            speechRecognizer.interimResults = true;
            speechRecognizer.lang = voiceLang; // auto from browser language

            speechRecognizer.onresult = (e) => {
                let interim = "";
                for (let i = e.resultIndex; i < e.results.length; i++) {
                    const t = e.results[i][0].transcript;
                    if (e.results[i].isFinal) liveTranscript += t + " ";
                    else interim = t;
                }
                const descBox = document.getElementById("description");
                descBox.value = (liveTranscript + interim).trim();
            };

            speechRecognizer.onerror = (e) => {
                console.warn("SpeechRecognition error:", e.error);
                if (e.error === "not-allowed") {
                    document.getElementById("voice-status").textContent = "⛔ Microphone blocked — allow mic access in browser settings";
                } else if (e.error === "network") {
                    document.getElementById("voice-status").textContent = "⚠ No internet for speech recognition — voice saved, no transcript";
                }
                // other errors (no-speech, aborted) are recoverable via onend
            };

            // Auto-restart on silence — Chrome stops SpeechRecognition after ~5s of silence
            speechRecognizer.onend = () => {
                if (isRecording) {
                    try { speechRecognizer.start(); } catch (e) { }
                }
            };

            speechRecognizer.start();
        }

        // Override stop to also flip the flag
        const origStop = () => {
            isRecording = false;
            if (speechRecognizer) { try { speechRecognizer.stop(); } catch (e) { } }
        };


        // ── MediaRecorder (saves the actual audio file) ────────
        mediaRecorder = new MediaRecorder(stream);
        mediaRecorder.ondataavailable = e => { if (e.data.size > 0) audioChunks.push(e.data); };
        mediaRecorder.onstop = () => {
            recordedBlob = new Blob(audioChunks, { type: "audio/webm" });
            stream.getTracks().forEach(t => t.stop());
            clearInterval(recordingTimer);

            // Show playback preview marker (audio player not inline anymore)
            const playerWrap = document.getElementById("voice-recorded");
            playerWrap.classList.remove("hidden");

            document.getElementById("mic-btn").classList.remove("recording");
            document.getElementById("voice-wave").classList.add("hidden");

            const hasText = liveTranscript.trim().length > 0;
            document.getElementById("voice-status").textContent = hasText
                ? `Transcribed (${recordingSeconds}s)`
                : `Voice note saved (${recordingSeconds}s)`;

        };

        mediaRecorder.start();
        document.getElementById("mic-btn").classList.add("recording");
        document.getElementById("voice-wave").classList.remove("hidden");
        document.getElementById("voice-status").style.display = "inline-block";
        document.getElementById("voice-recorded").classList.add("hidden");

        // Live timer
        recordingTimer = setInterval(() => {
            recordingSeconds++;
            document.getElementById("voice-status").textContent = `🎙 Recording… ${recordingSeconds}s`;
            if (recordingSeconds >= 120) toggleRecording(); // max 2 min
        }, 1000);

    } catch (err) {
        alert("Microphone access denied. Please allow microphone in browser settings.");
    }
}


function clearRecording() {
    recordedBlob = null;
    audioChunks = [];
    liveTranscript = "";
    clearInterval(recordingTimer);
    recordingSeconds = 0;
    if (mediaRecorder && mediaRecorder.state === "recording") mediaRecorder.stop();
    if (speechRecognizer) { try { speechRecognizer.stop(); } catch (e) { } }
    document.getElementById("voice-recorded").classList.add("hidden");
    document.getElementById("voice-status").textContent = "Record Voice";
    document.getElementById("mic-btn").classList.remove("recording");
    document.getElementById("voice-wave").classList.add("hidden");
    // Hide translate row
    const tRow = document.getElementById("translate-row");
    if (tRow) tRow.style.display = "none";
}

// ── Invalid complaint warning helpers ───────────────────────
function showInvalidWarning(message, textColor = "#fca5a5", bgColor = null, borderColor = "#ef4444") {
    let banner = document.getElementById("invalid-complaint-banner");
    if (!banner) {
        banner = document.createElement("div");
        banner.id = "invalid-complaint-banner";
        banner.style.cssText = [
            "display:flex", "gap:12px", "align-items:flex-start",
            "border-radius:14px",
            "padding:16px 18px", "margin-bottom:16px",
            "animation:shake 0.4s ease"
        ].join(";");
        if (!document.getElementById("shake-style")) {
            const s = document.createElement("style");
            s.id = "shake-style";
            s.textContent = `@keyframes shake{
                0%{transform:translateX(0)} 20%{transform:translateX(-8px)}
                40%{transform:translateX(8px)} 60%{transform:translateX(-5px)}
                80%{transform:translateX(5px)} 100%{transform:translateX(0)}}`;
            document.head.appendChild(s);
        }
        const form = document.getElementById("report-form");
        form.prepend(banner);
    }
    const bg = bgColor || "linear-gradient(135deg,#7f1d1d,#991b1b)";
    banner.style.background = bg;
    banner.style.border = `1.5px solid ${borderColor}`;
    banner.innerHTML = `
        <div>
            <p style="margin:0 0 4px;font-weight:700;color:${textColor};font-size:0.88rem">${bgColor ? "⚠️ Notice" : "❌ Invalid Submission"}</p>
            <p style="margin:0;color:${textColor};font-size:0.82rem;line-height:1.5;opacity:0.9">${message}</p>
        </div>`;
    banner.style.display = "flex";
    banner.scrollIntoView({ behavior: "smooth", block: "center" });
}

function hideInvalidWarning() {
    const banner = document.getElementById("invalid-complaint-banner");
    if (banner) banner.style.display = "none";
}

async function submitComplaint(event) {
    event.preventDefault();
    const text = document.getElementById("description").value.trim();
    const hasText = text.length > 0;
    const hasImage = uploadedFiles.length > 0;
    const hasVoice = !!recordedBlob;

    if (!hasText && !hasImage && !hasVoice) {
        alert("Please add a description, attach an image, or record a voice note.");
        return;
    }

    const btn = document.getElementById("submit-btn");
    const label = document.getElementById("submit-label");
    const spinner = document.getElementById("submit-spinner");

    // ── Pre-validate text with Gemini before submitting ───────
    if (hasText) {
        btn.disabled = true;
        label.textContent = "Checking…";
        try {
            const vRes = await fetch(`${API}/validate-complaint`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text }),
            });
            if (vRes.ok) {
                const vData = await vRes.json();
                if (!vData.valid) {
                    showInvalidWarning(vData.reason);
                    btn.disabled = false;
                    label.textContent = "Submit Complaint";
                    return; // block submission
                }
            }
        } catch (e) {
            console.warn("[Validate] Could not reach backend:", e);
            // On network error, allow submission — don't block the user
        } finally {
            btn.disabled = false;
            label.textContent = "Submit Complaint";
        }
    }
    hideInvalidWarning();

    btn.disabled = true;
    label.textContent = "Submitting…";
    spinner.classList.remove("hidden");

    try {
        const formData = new FormData();
        if (hasText) formData.append("text", text);
        // Attach logged-in user's phone for DB linking
        const session = JSON.parse(localStorage.getItem("citizen_session") || "{}");
        if (session.phone) formData.append("user_phone", session.phone);
        // Attach GPS location if tagged
        if (taggedLocation) formData.append("location", taggedLocation);
        if (hasImage) {
            formData.append("file", uploadedFiles[0]);
        }
        if (recordedBlob) {
            formData.append("voice_file", recordedBlob, `voice_${Date.now()}.webm`);
        }


        const response = await fetch(`${API}/submit`, {
            method: "POST",
            body: formData,
        });

        if (!response.ok) {
            let errMsg = "Submission failed. Please try again.";
            try {
                const errData = await response.json();
                errMsg = errData.detail || errMsg;
            } catch { }

            if (response.status === 503) {
                // Transient AI failure — yellow notice, not a red rejection
                showInvalidWarning("⚠️ AI image validation is temporarily unavailable. Please try again in a moment, or add a text description alongside your photo.", "#92400e", "#fef9c3", "#f59e0b");
            } else {
                // 400 — actual invalid submission
                showInvalidWarning(errMsg);
            }
            return;
        }
        const result = await response.json();

        // Save to local tracker
        saveComplaintLocally(result);

        // Show success overlay
        document.getElementById("ref-num").textContent = String(result.id).padStart(4, "0");
        document.getElementById("success-overlay").classList.remove("hidden");
        document.getElementById("success-desc").innerHTML =
            `Routed to: <strong>${result.department}</strong><br>Category: ${result.category} · Priority: ${result.priority}`;

        // Reset form
        document.getElementById("report-form").reset();
        uploadedFiles = [];
        taggedLocation = null;
        const locBtn = document.querySelector('button[onclick="tagLocation()"]');
        if (locBtn) locBtn.innerHTML = 'Tag Location';
        document.getElementById("image-preview-wrap").classList.add("hidden");
        document.getElementById("image-preview-wrap").innerHTML = "";

    } catch (err) {
        alert("Submission failed. Make sure the backend is running on port 8000.\n\n" + err.message);

    } finally {
        btn.disabled = false;
        label.textContent = "Submit Complaint";
        spinner.classList.add("hidden");
    }
}

// Character counter
document.addEventListener("DOMContentLoaded", () => {
    const textarea = document.getElementById("description");
    if (textarea) {
        textarea.addEventListener("input", () => {
            document.getElementById("char-num").textContent = textarea.value.length;
        });
    }

    // Auto-enter if already logged in
    if (localStorage.getItem("citizen_session")) {
        enterApp();
    }

    // Notifications
    document.getElementById("notif-btn")?.addEventListener("click", () => {
        document.getElementById("notif-panel").classList.toggle("hidden");
        document.getElementById("notif-overlay").classList.toggle("hidden");
    });
    document.getElementById("profile-btn")?.addEventListener("click", () => {
        document.getElementById("profile-modal").classList.remove("hidden");
    });
});

// ============================================================
//  TRACKER — load from backend
// ============================================================
let allComplaints = [];
let currentFilter = "all";

function saveComplaintLocally(c) {
    const key = "complaints_cache";
    const cached = JSON.parse(localStorage.getItem(key) || "[]");
    cached.push(c);
    localStorage.setItem(key, JSON.stringify(cached));
}

async function loadTrackerComplaints() {
    const session = JSON.parse(localStorage.getItem("citizen_session") || "{}");
    const phone = session.phone;
    try {
        // Fetch only this user's complaints
        const url = phone ? `${API}/my-complaints/${encodeURIComponent(phone)}` : `${API}/complaints/all`;
        const res = await fetch(url);
        if (!res.ok) throw new Error("fetch failed");
        allComplaints = await res.json();
        // Update local cache
        localStorage.setItem("complaints_cache", JSON.stringify(allComplaints));
        renderTrackerFeed(allComplaints);
        updateTrackerStats(allComplaints);
    } catch {
        // Fallback to local cache if backend unreachable
        allComplaints = JSON.parse(localStorage.getItem("complaints_cache") || "[]");
        renderTrackerFeed(allComplaints);
        updateTrackerStats(allComplaints);
    }
}

function updateTrackerStats(list) {
    const pending = list.filter(c => c.status === "Pending" || c.status === "In-Progress").length;
    const resolved = list.filter(c => c.status === "Resolved").length;
    document.querySelector(".stat-card.processing .stat-card-num").textContent = pending;
    document.querySelector(".stat-card.solved .stat-card-num").textContent = resolved;
}

function setFilter(filter, el) {
    currentFilter = filter;
    document.querySelectorAll(".chip").forEach(c => c.classList.remove("active"));
    el.classList.add("active");
    filterComplaints();
}

function filterComplaints() {
    const query = document.getElementById("tracker-search")?.value.toLowerCase() || "";
    let filtered = allComplaints;
    if (currentFilter !== "all") filtered = filtered.filter(c => c.status === currentFilter);
    if (query) filtered = filtered.filter(c => c.text.toLowerCase().includes(query) || c.category.toLowerCase().includes(query));
    renderTrackerFeed(filtered);
}

const PRIORITY_COLORS = { High: "#ef4444", Medium: "#f59e0b", Low: "#10b981" };
const STATUS_COLORS = { Pending: "#f59e0b", "In-Progress": "#6366f1", Resolved: "#10b981", Escalated: "#ef4444", Duplicate: "#64748b", Cancelled: "#94a3b8" };

function renderTrackerFeed(list) {
    const feed = document.getElementById("complaints-feed");
    if (!list.length) {
        feed.innerHTML = `<div class="empty-state-msg">No complaints found.</div>`;
        return;
    }
    feed.innerHTML = list.slice().reverse().map(c => {
        const date = c.submitted_at ? new Date(c.submitted_at).toLocaleDateString("en-IN") : "Unknown";
        const statusColor = STATUS_COLORS[c.status] || "#6366f1";
        const priorityColor = PRIORITY_COLORS[c.priority] || "#6366f1";
        const cancelBtn = c.status === "Pending"
            ? `<button onclick="cancelComplaint(${c.id}, event)" style="margin-left:auto;padding:4px 10px;font-size:0.72rem;font-weight:600;color:#ef4444;border:1.5px solid #ef4444;border-radius:8px;background:transparent;cursor:pointer">Cancel</button>`
            : "";
        const cancelledNote = c.status === "Cancelled"
            ? `<p style="font-size:0.75rem;color:#94a3b8;margin:4px 0 0">You withdrew this complaint.</p>` : "";
        return `
        <div class="complaint-card">
            <div class="cc-row">
                <span class="cc-ref">KL-2026-${String(c.id).padStart(4, "0")}</span>
                <span class="cc-badge" style="background:${statusColor}20;color:${statusColor}">${c.status}</span>
                ${cancelBtn}
            </div>
            <p class="cc-text">${c.text}</p>
            ${cancelledNote}
            <div class="cc-row cc-meta">
                <span class="cc-cat">${c.category}</span>
                <span class="cc-dept">${c.department}</span>
                <span class="cc-priority" style="color:${priorityColor}">${c.priority}</span>
                <span class="cc-date">${date}</span>
            </div>
        </div>`;
    }).join("");
}

async function cancelComplaint(id, event) {
    event.stopPropagation();
    if (!confirm("Are you sure you want to cancel this complaint? This cannot be undone.")) return;
    try {
        const res = await fetch(`${API}/complaints/${id}/cancel`, { method: "PATCH" });
        if (!res.ok) {
            const err = await res.json();
            alert(err.detail || "Could not cancel complaint.");
            return;
        }
        // Update local cache
        const cache = JSON.parse(localStorage.getItem("complaints_cache") || "[]");
        const updated = cache.map(c => c.id === id ? { ...c, status: "Cancelled" } : c);
        localStorage.setItem("complaints_cache", JSON.stringify(updated));
        loadTrackerComplaints();
    } catch (e) {
        alert("Failed to cancel complaint. Make sure the backend is running.");
    }
}

// ============================================================
//  HOME — Recent Activity
// ============================================================
function loadRecentActivity() {
    const list = document.getElementById("recent-list");
    const cached = JSON.parse(localStorage.getItem("complaints_cache") || "[]").slice(-3).reverse();
    if (!cached.length) {
        list.innerHTML = `<p style="color:var(--text-muted);font-size:0.85rem;padding:12px 0;">No recent complaints.</p>`;
        return;
    }
    list.innerHTML = cached.map(c => `
        <div class="recent-item" onclick="navigateTo('tracker')">
            <div class="recent-dot"></div>
            <div class="recent-body">
                <span class="recent-cat">${c.category}</span>
                <span class="recent-dept">${c.department}</span>
            </div>
            <span class="recent-status">${c.status}</span>
        </div>`).join("");
}

// ============================================================
//  MODALS
// ============================================================
function showGuidelines() {
    document.getElementById("guidelines-modal").classList.remove("hidden");
}
function closeModal(event) {
    if (!event || event.target === event.currentTarget) {
        document.getElementById("guidelines-modal").classList.add("hidden");
    }
}
function closeNotif() {
    document.getElementById("notif-panel").classList.add("hidden");
    document.getElementById("notif-overlay").classList.add("hidden");
}
function closeProfileModal(event) {
    if (!event || event.target === event.currentTarget) {
        document.getElementById("profile-modal").classList.add("hidden");
    }
}

// ============================================================
//  INIT — auto-restore citizen session on page load
// ============================================================
document.addEventListener("DOMContentLoaded", () => {
    const saved = localStorage.getItem("citizen_session");
    if (saved) {
        try {
            const user = JSON.parse(saved);
            if (user && user.phone) {
                // Valid session exists — skip login screen
                enterApp();
                return;
            }
        } catch { localStorage.removeItem("citizen_session"); }
    }
    // No valid session — show auth screen
    navigateTo("auth", false);
});
