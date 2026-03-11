// ============================================================
//  CONFIGURATION
// ============================================================
const API = "http://127.0.0.1:8000";

// ============================================================
//  STATE
// ============================================================
let deptSession = null;
let allComplaints = [];
let selectedComplaintId = null;

// District → Locality data
const LOCALITIES = {
    "Thiruvananthapuram": ["Kazhakoottam", "Pattom", "Kesavadasapuram", "Nemom", "Vanchiyoor"],
    "Kollam": ["Chinnakada", "Polayathode", "Kottiyam", "Kundara"],
    "Ernakulam": ["Kakkanad", "Edapally", "Aluva", "Perumbavoor", "Thrikkakara"],
    "Kozhikode": ["Calicut Beach", "Mavoor Road", "Nadakkavu", "Feroke"],
    "Thrissur": ["Thrissur City", "Irinjalakuda", "Chalakudy"],
    "Palakkad": ["Palakkad Town", "Ottapalam", "Mannarkkad"],
    "Malappuram": ["Manjeri", "Tirur", "Perinthalmanna"],
    "Kannur": ["Thalassery", "Payyannur", "Iritty"],
    "Kasaragod": ["Kasaragod Town", "Kanhangad", "Hosdurg"],
    "Kottayam": ["Kottayam City", "Changanassery", "Pala"],
    "Idukki": ["Munnar", "Thodupuzha", "Adimali"],
    "Alappuzha": ["Alappuzha Town", "Cherthala", "Kayamkulam"],
    "Pathanamthitta": ["Pathanamthitta Town", "Adoor", "Ranni"],
    "Wayanad": ["Kalpetta", "Sultan Bathery", "Mananthavady"],
};

function populateLocality() {
    const district = document.getElementById("login-district").value;
    const group = document.getElementById("locality-group");
    const sel = document.getElementById("login-locality");
    const locs = LOCALITIES[district];
    if (locs) {
        sel.innerHTML = `<option value="">Select locality…</option>` + locs.map(l => `<option>${l}</option>`).join("");
        group.style.display = "block";
    } else {
        group.style.display = "none";
    }
}

// ============================================================
//  LOGIN / REGISTER TOGGLE
// ============================================================
let deptMode = "login";

function setDeptMode(mode) {
    deptMode = mode;
    const isRegister = mode === "register";
    document.getElementById("dept-name-group").style.display = isRegister ? "block" : "none";
    document.getElementById("dept-confirm-group").style.display = isRegister ? "block" : "none";
    document.getElementById("dept-btn-label").textContent = isRegister ? "Create Account" : "Login Securely";
    document.getElementById("pass-label-dept").textContent = isRegister ? "Create Password" : "Secure Access Key";
    document.getElementById("btn-dept-login").classList.toggle("active", !isRegister);
    document.getElementById("btn-dept-register").classList.toggle("active", isRegister);
}

// ============================================================
//  LOGIN / REGISTER HANDLER
// ============================================================
async function handleLogin(event) {
    event.preventDefault();
    const dept = document.getElementById("login-dept").value;
    const district = document.getElementById("login-district").value;
    const locality = document.getElementById("login-locality").value || district;
    const officialId = document.getElementById("login-id").value.trim();
    const password = document.getElementById("login-pass").value;

    if (!dept || !district || !officialId || !password) {
        alert("Please fill in all required fields.");
        return;
    }

    const btn = document.getElementById("login-btn");
    btn.disabled = true;
    document.getElementById("dept-btn-label").textContent = deptMode === "register" ? "Creating…" : "Logging in…";

    try {
        if (deptMode === "register") {
            // ── REGISTER ──
            const name = document.getElementById("login-name").value.trim();
            const confirm = document.getElementById("login-confirm").value;
            if (password !== confirm) { alert("Passwords do not match."); return; }

            const res = await fetch(`${API}/auth/dept/register`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ official_id: officialId, password, department: dept, district, locality, name }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Registration failed.");
            alert("Account created! Please login.");
            setDeptMode("login");
            document.getElementById("login-form").reset();
            document.getElementById("locality-group").style.display = "none";
            return;
        }

        // ── LOGIN ──
        const res = await fetch(`${API}/auth/dept/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ official_id: officialId, password, department: dept, district }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Login failed. Check your credentials or create an account first.");

        deptSession = { ...data.user, locality };
        sessionStorage.setItem("dept_session", JSON.stringify(deptSession));
        document.getElementById("dept-header-name").textContent = deptSession.department;
        document.getElementById("dept-locality").textContent = `${locality}, ${district}`;
        document.getElementById("display-id").textContent = "ID: " + officialId;
        document.getElementById("login-screen").classList.remove("active");
        document.getElementById("main-dashboard").classList.add("active");
        loadDeptComplaints();

    } catch (err) {
        alert(err.message);
    } finally {
        btn.disabled = false;
        document.getElementById("dept-btn-label").textContent = deptMode === "register" ? "Create Account" : "Login Securely";
    }
}




function logout() {
    sessionStorage.removeItem("dept_session");
    deptSession = null;
    allComplaints = [];
    selectedComplaintId = null;
    document.getElementById("main-dashboard").classList.remove("active");
    document.getElementById("login-screen").classList.add("active");
    document.getElementById("login-form").reset();
    document.getElementById("locality-group").style.display = "none";
}

// ============================================================
//  DATA LOADING
// ============================================================
async function loadDeptComplaints() {
    if (!deptSession) return;
    try {
        const encodedDept = encodeURIComponent(deptSession.department || deptSession.dept);
        const res = await fetch(`${API}/complaints/${encodedDept}`);
        if (!res.ok) throw new Error("HTTP " + res.status);
        allComplaints = await res.json();
        renderStats();
        renderFeed();
        clearDetail();
    } catch (err) {
        console.error("Failed to load complaints:", err);
        document.getElementById("feed-list").innerHTML =
            `<div class="feed-empty">⚠ Could not connect to backend.<br><small>Make sure the server is running on port 8000.</small></div>`;
    }
}

function syncData() {
    const btn = document.querySelector(".btn-refresh");
    btn.classList.add("spinning");
    loadDeptComplaints().finally(() => {
        setTimeout(() => btn.classList.remove("spinning"), 600);
    });
}

// ============================================================
//  STATS
// ============================================================
function renderStats() {
    const total = allComplaints.length;
    const pending = allComplaints.filter(c => c.status === "Pending").length;
    const inProgress = allComplaints.filter(c => c.status === "In-Progress").length;
    const escalated = allComplaints.filter(c => c.status === "Escalated").length;
    const resolved = allComplaints.filter(c => c.status === "Resolved").length;

    document.getElementById("stat-total").textContent = total;
    document.getElementById("stat-pending").textContent = pending + inProgress;
    document.getElementById("stat-escalated").textContent = escalated;
    document.getElementById("stat-resolved").textContent = resolved;
}

// ============================================================
//  FEED RENDER
// ============================================================
const PRIORITY_COLORS = { High: "#ef4444", Medium: "#f59e0b", Low: "#10b981" };
const STATUS_COLORS = { Pending: "#f59e0b", "In-Progress": "#6366f1", Resolved: "#10b981", Escalated: "#ef4444", Critical: "#7f1d1d", Duplicate: "#64748b", Cancelled: "#94a3b8" };

function renderFeed() {
    const filterVal = document.getElementById("status-filter").value;
    let list = allComplaints.slice().reverse();
    if (filterVal !== "all") list = list.filter(c => c.status === filterVal);

    const feedList = document.getElementById("feed-list");
    if (!list.length) {
        feedList.innerHTML = `<div class="feed-empty">No complaints in this category.</div>`;
        return;
    }

    feedList.innerHTML = list.map(c => {
        const statusColor = STATUS_COLORS[c.status] || "#6366f1";
        const priorityColor = PRIORITY_COLORS[c.priority] || "#6366f1";
        const date = c.submitted_at ? new Date(c.submitted_at).toLocaleDateString("en-IN") : "—";
        const isSelected = c.id === selectedComplaintId;
        return `
        <div class="feed-item ${isSelected ? 'selected' : ''}" onclick="openTicket(${c.id})">
            <div class="feed-item-top">
                <span class="feed-id">KL-${String(c.id).padStart(4, "0")}</span>
                <span class="feed-badge" style="background:${statusColor}20;color:${statusColor}">${c.status}</span>
            </div>
            <p class="feed-text">${c.text.substring(0, 90)}${c.text.length > 90 ? "\u2026" : ""}</p>
            ${c.escalation_reason ? `<p style="font-size:0.72rem;color:#ef4444;margin:0 0 6px;padding:5px 8px;background:#fef2f2;border-radius:6px">⚠ ${c.escalation_reason}</p>` : ""}
            <div class="feed-meta">
                <span class="feed-cat">${c.category}</span>
                <span class="feed-priority" style="color:${priorityColor}">● ${c.priority}</span>
                <span class="feed-date">${date}</span>
            </div>
        </div>`;
    }).join("");
}

// ============================================================
//  TICKET DETAIL
// ============================================================
function openTicket(id) {
    selectedComplaintId = id;
    const c = allComplaints.find(x => x.id === id);
    if (!c) return;

    document.getElementById("empty-state").classList.remove("active");
    document.getElementById("ticket-detail").style.display = "block";

    const statusColor = STATUS_COLORS[c.status] || "#6366f1";
    const date = c.submitted_at ? new Date(c.submitted_at).toLocaleString("en-IN") : "—";

    document.getElementById("det-id").textContent = `KL-${String(c.id).padStart(4, "0")}`;
    document.getElementById("det-badge").textContent = c.status;
    document.getElementById("det-badge").style.cssText = `background:${statusColor}20;color:${statusColor};padding:3px 10px;border-radius:20px;font-size:0.75rem;font-weight:600`;
    document.getElementById("det-date").textContent = date;
    document.getElementById("det-desc").textContent = c.text;

    // Extra info row — badges
    let extraRow = document.getElementById("det-extra");
    if (!extraRow) {
        extraRow = document.createElement("div");
        extraRow.id = "det-extra";
        extraRow.className = "detail-section";
        document.getElementById("det-desc").parentElement.after(extraRow);
    }
    extraRow.innerHTML = `
        <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:8px">
            <span class="feed-badge" style="background:#6366f120;color:#6366f1">${c.category}</span>
            <span class="feed-badge" style="background:${(PRIORITY_COLORS[c.priority] || "#6366f1")}20;color:${PRIORITY_COLORS[c.priority] || "#6366f1"}">Priority: ${c.priority}</span>
        </div>
        <div style="margin-top:10px;font-size:0.78rem;color:#94a3b8">
            📍 <strong style="color:#cbd5e1">Location:</strong>
            ${c.location
            ? `<a href="https://www.google.com/maps/search/${encodeURIComponent(c.location)}" target="_blank"
                      style="color:#6366f1;text-decoration:underline">${c.location}</a>`
            : `<span style="color:#64748b">Not specified</span>`}
        </div>
        ${c.user_phone ? `
        <div style="margin-top:12px">
            <button onclick="callCitizen(${c.id}, this)"
                style="display:inline-flex;align-items:center;gap:8px;background:#16a34a20;border:1.5px solid #16a34a;color:#4ade80;padding:8px 16px;border-radius:10px;font-size:0.82rem;font-weight:600;cursor:pointer">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.69 12 19.79 19.79 0 0 1 1.6 3.4a2 2 0 0 1 1.99-2.18h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L7.91 8.96a16 16 0 0 0 6.13 6.13l.96-.93a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>
                Call Citizen
            </button>
        </div>` : ""}
        ${c.escalation_reason ? `<p style="margin-top:10px;font-size:0.78rem;color:#ef4444;background:#fef2f2;padding:8px 12px;border-radius:8px">⚠ ${c.escalation_reason}</p>` : ""}`;

    // Collaboration panel (multi-dept) — injected after extraRow
    let collabRow = document.getElementById("det-collab");
    if (!collabRow) {
        collabRow = document.createElement("div");
        collabRow.id = "det-collab";
        collabRow.style.cssText = "margin-top:16px";
        extraRow.after(collabRow);
    }
    collabRow.innerHTML = renderCollaborationPanel(c);

    // Media section — image & voice
    let mediaRow = document.getElementById("det-media");
    if (!mediaRow) {
        mediaRow = document.createElement("div");
        mediaRow.id = "det-media";
        mediaRow.style.cssText = "margin-top:16px;display:flex;flex-direction:column;gap:12px";
        extraRow.after(mediaRow);
    }
    let mediaHTML = "";
    if (c.image_url) {
        mediaHTML += `
        <div>
            <p style="font-size:0.72rem;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#94a3b8;margin-bottom:6px">Attached Image</p>
            <img src="${API}${c.image_url}" alt="Complaint image"
                style="width:100%;max-height:220px;object-fit:cover;border-radius:12px;border:1px solid rgba(0,0,0,0.08);cursor:pointer"
                onclick="window.open('${API}${c.image_url}','_blank')">
        </div>`;
    }
    if (c.voice_url) {
        mediaHTML += `
        <div>
            <p style="font-size:0.72rem;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#94a3b8;margin-bottom:6px">Voice Note</p>
            <audio controls src="${API}${c.voice_url}" style="width:100%;border-radius:8px"></audio>
        </div>`;
    }
    mediaRow.innerHTML = mediaHTML || "";

    renderFeed(); // highlights selected item

    // Show translate section if complaint has text OR a voice note
    const translateSection = document.getElementById("translate-section");
    const translatedBox = document.getElementById("translated-box");
    const translatedText = document.getElementById("translated-text");
    const translateStatus = document.getElementById("dept-translate-status");
    const voiceHint = document.getElementById("voice-transcribe-hint");
    if (translateSection) {
        const hasContent = !!(c.text || c.voice_url);
        translateSection.style.display = hasContent ? "block" : "none";
        if (translatedBox) translatedBox.style.display = "none";
        if (translatedText) translatedText.textContent = "";
        if (translateStatus) translateStatus.textContent = "";
        // Show hint when voice exists but text is empty
        if (voiceHint) voiceHint.style.display = (c.voice_url && !c.text) ? "block" : "none";
    }

    // Show translate-voice section only when a voice note exists
    const tvSection = document.getElementById("translate-voice-section");
    if (tvSection) {
        tvSection.style.display = c.voice_url ? "block" : "none";
        const tb = document.getElementById("voice-transcribed-box");
        const vb = document.getElementById("voice-translated-box");
        const vs = document.getElementById("voice-translate-status");
        if (tb) tb.style.display = "none";
        if (vb) vb.style.display = "none";
        if (vs) vs.textContent = "";
    }

}

function clearDetail() {
    selectedComplaintId = null;
    document.getElementById("empty-state").classList.add("active");
    document.getElementById("ticket-detail").style.display = "none";
}

// ============================================================
//  CALL CITIZEN
//  Pattern from mail-callsrc/GrievanceMailerProject/call.html
//  Fetches phone from backend, then opens tel: link.
// ============================================================
async function callCitizen(complaintId, btn) {
    btn.disabled = true;
    btn.textContent = "Fetching…";
    try {
        const res = await fetch(`${API}/call-citizen/${complaintId}`);
        const data = await res.json();
        if (data.status === "success") {
            const phone = data.phone;
            // Show number on button and open dialer — same as call.html pattern
            btn.innerHTML = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.69 12 19.79 19.79 0 0 1 1.6 3.4a2 2 0 0 1 1.99-2.18h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L7.91 8.96a16 16 0 0 0 6.13 6.13l.96-.93a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"></path></svg> +91 ${phone}`;
            btn.disabled = false;
            btn.onclick = () => { window.location.href = "tel:+91" + phone; };
        } else {
            btn.textContent = "No number on file";
        }
    } catch {
        btn.textContent = "Failed — try again";
        btn.disabled = false;
    }
}

// ============================================================
//  TRANSLATE COMPLAINT (dept side only)
//  Works for text complaints and voice-only complaints.
//  For voice-only: transcribes via Whisper first, then translates.
// ============================================================
async function translateComplaint() {
    const c = allComplaints.find(x => x.id === selectedComplaintId);
    if (!c) return;

    const toLangSel = document.getElementById("dept-translate-lang");
    const toLang = toLangSel ? toLangSel.value : "en";
    const btn = document.getElementById("dept-translate-btn");
    const statusEl = document.getElementById("dept-translate-status");
    const box = document.getElementById("translated-box");
    const out = document.getElementById("translated-text");

    if (btn) { btn.textContent = "Working…"; btn.disabled = true; }
    if (statusEl) statusEl.textContent = "";
    if (box) box.style.display = "none";

    let sourceText = c.text || "";

    // Step 1: If no text but has voice, transcribe via Whisper backend first
    if (!sourceText && c.voice_url) {
        try {
            if (statusEl) statusEl.textContent = "🎤 Transcribing voice via Whisper...";
            const audioRes = await fetch(`${API}${c.voice_url}`);
            const audioBlob = await audioRes.blob();
            const formData = new FormData();
            const ext = c.voice_url.split('.').pop() || "webm";
            formData.append("file", audioBlob, `voice.${ext}`);
            const txRes = await fetch(`${API}/transcribe`, { method: "POST", body: formData });
            const txData = await txRes.json();
            sourceText = txData.text || "";
            if (!sourceText) {
                if (statusEl) statusEl.textContent = "⚠ Could not transcribe voice — audio may be unclear";
                if (btn) { btn.textContent = "Translate"; btn.disabled = false; }
                return;
            }
            // Show transcribed text in translated box before translation
            if (out) out.textContent = "🎤 Transcribed: " + sourceText;
            if (box) box.style.display = "block";
        } catch (err) {
            console.error("Transcription error:", err);
            if (statusEl) statusEl.textContent = "⚠ Transcription failed — backend may be down";
            if (btn) { btn.textContent = "Translate"; btn.disabled = false; }
            return;
        }
    }

    if (!sourceText) {
        if (statusEl) statusEl.textContent = "⚠ No text or voice to translate";
        if (btn) { btn.textContent = "Translate"; btn.disabled = false; }
        return;
    }

    // Step 2: Translate the text
    const fromLangSel = document.getElementById("dept-from-lang");
    const fromLang = fromLangSel ? fromLangSel.value : "ml";
    try {
        if (statusEl) statusEl.textContent = "Translating...";
        const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(sourceText)}&langpair=${fromLang}|${toLang}`;
        const res = await fetch(url);
        const data = await res.json();
        const translated = data?.responseData?.translatedText;
        if (translated) {
            if (out) out.textContent = translated;
            if (box) box.style.display = "block";
            const langLabel = toLangSel ? toLangSel.options[toLangSel.selectedIndex].text : toLang;
            if (statusEl) statusEl.textContent = `✅ Translated to ${langLabel}`;
        } else {
            if (statusEl) statusEl.textContent = "⚠ Translation failed";
        }
    } catch (err) {
        console.error("Translation error:", err);
        if (statusEl) statusEl.textContent = "⚠ Check internet connection";
    } finally {
        if (btn) { btn.textContent = "Translate"; btn.disabled = false; }
    }
}

// ============================================================
//  STATUS UPDATE
// ============================================================
async function updateStatus(newStatus, reason = null) {
    if (!selectedComplaintId) return;
    try {
        const body = { status: newStatus };
        if (reason) body.reason = reason;

        const res = await fetch(`${API}/complaints/${selectedComplaintId}/status`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });
        if (!res.ok) throw new Error("HTTP " + res.status);
        const updated = await res.json();

        // Update local array
        const idx = allComplaints.findIndex(c => c.id === selectedComplaintId);
        if (idx !== -1) allComplaints[idx] = updated;

        renderStats();
        openTicket(selectedComplaintId);
        renderFeed();

    } catch (err) {
        alert("Failed to update status: " + err.message);
    }
}

// ── Escalation Modal ─────────────────────────────────────────
function openEscalateModal() {
    if (!selectedComplaintId) return;
    const modal = document.getElementById("escalate-modal");
    if (modal) {
        document.getElementById("escalate-reason-input").value = "";
        modal.style.display = "flex";
    }
}

function closeEscalateModal() {
    const modal = document.getElementById("escalate-modal");
    if (modal) modal.style.display = "none";
}

async function confirmEscalate() {
    const reason = document.getElementById("escalate-reason-input").value.trim();
    closeEscalateModal();
    await updateStatus("Escalated", reason || "Manually escalated by department official.");
}

// ============================================================
//  MERGE DUPLICATE
// ============================================================
function openMergeModal() {
    if (!selectedComplaintId) return;
    const modal = document.getElementById("merge-modal");
    document.getElementById("merge-id-input").value = "";
    document.getElementById("merge-modal-status").textContent = "";
    if (modal) modal.style.display = "flex";
}

function closeMergeModal() {
    const modal = document.getElementById("merge-modal");
    if (modal) modal.style.display = "none";
}

async function confirmMerge() {
    const primaryId = parseInt(document.getElementById("merge-id-input").value, 10);
    const statusEl = document.getElementById("merge-modal-status");
    if (!primaryId || primaryId < 1) {
        statusEl.textContent = "Please enter a valid complaint ID.";
        return;
    }
    if (primaryId === selectedComplaintId) {
        statusEl.textContent = "A complaint cannot be merged with itself.";
        return;
    }
    statusEl.style.color = "#94a3b8";
    statusEl.textContent = "Merging…";
    try {
        const res = await fetch(`${API}/complaints/${selectedComplaintId}/merge`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ duplicate_of: primaryId }),
        });
        const data = await res.json();
        if (!res.ok) {
            statusEl.style.color = "#f87171";
            statusEl.textContent = data.detail || "Merge failed.";
            return;
        }
        closeMergeModal();
        allComplaints = allComplaints.map(c => c.id === selectedComplaintId ? data : c);
        renderFeed();
        openTicket(selectedComplaintId);
    } catch (e) {
        statusEl.style.color = "#f87171";
        statusEl.textContent = "Network error — please try again.";
    }
}

// ============================================================
//  REFER TO DEPARTMENT
// ============================================================
const ALL_DEPARTMENTS = [
    "Kerala Water Authority",
    "Kerala State Electricity Board",
    "Public Works Department",
    "Suchitwa Mission Kerala",
];

function openReferModal() {
    if (!selectedComplaintId) return;
    const c = allComplaints.find(x => x.id === selectedComplaintId);
    if (!c) return;
    const primaryDept = c.department;

    // Parse existing cc_departments
    let existing = [];
    try { existing = JSON.parse(c.cc_departments || "[]"); } catch { }

    const box = document.getElementById("refer-dept-checkboxes");
    const statusEl = document.getElementById("refer-modal-status");
    statusEl.textContent = "";

    box.innerHTML = ALL_DEPARTMENTS
        .filter(d => d !== primaryDept)
        .map(d => {
            const checked = existing.includes(d) ? "checked" : "";
            const disabled = existing.includes(d) ? "disabled" : "";
            return `<label style="display:flex;align-items:center;gap:10px;color:${existing.includes(d) ? '#64748b' : '#e2e8f0'};font-size:0.88rem;cursor:pointer">
                <input type="checkbox" value="${d}" ${checked} ${disabled}
                    style="width:16px;height:16px;accent-color:#3b82f6;cursor:pointer">
                ${d}${existing.includes(d) ? ' <span style="font-size:0.72rem;color:#64748b">(already referred)</span>' : ''}
            </label>`;
        }).join("");

    document.getElementById("refer-modal").style.display = "flex";
}

function closeReferModal() {
    document.getElementById("refer-modal").style.display = "none";
}

async function confirmRefer() {
    const statusEl = document.getElementById("refer-modal-status");
    const checkboxes = document.querySelectorAll("#refer-dept-checkboxes input[type=checkbox]:checked:not(:disabled)");
    const selected = Array.from(checkboxes).map(cb => cb.value);
    if (!selected.length) {
        statusEl.textContent = "Please select at least one department.";
        return;
    }
    statusEl.style.color = "#94a3b8";
    statusEl.textContent = "Referring…";
    try {
        const res = await fetch(`${API}/complaints/${selectedComplaintId}/refer`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ departments: selected }),
        });
        const data = await res.json();
        if (!res.ok) {
            statusEl.style.color = "#f87171";
            statusEl.textContent = data.detail || "Referral failed.";
            return;
        }
        closeReferModal();
        allComplaints = allComplaints.map(c => c.id === selectedComplaintId ? data : c);
        renderFeed();
        openTicket(selectedComplaintId);
    } catch (e) {
        statusEl.style.color = "#f87171";
        statusEl.textContent = "Network error — please try again.";
    }
}

async function markMyPartDone(done) {
    const myDept = deptSession.department || deptSession.dept || "";
    if (!myDept || !selectedComplaintId) return;
    try {
        const res = await fetch(`${API}/complaints/${selectedComplaintId}/dept-resolve`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ department: myDept, resolved: done }),
        });
        const data = await res.json();
        if (!res.ok) { alert(data.detail || "Could not update."); return; }
        allComplaints = allComplaints.map(c => c.id === selectedComplaintId ? data : c);
        renderFeed();
        openTicket(selectedComplaintId);
    } catch (e) {
        alert("Network error — please try again.");
    }
}

function renderCollaborationPanel(c) {
    let ccDepts = [];
    let resolutions = {};
    try { ccDepts = JSON.parse(c.cc_departments || "[]"); } catch { }
    try { resolutions = JSON.parse(c.dept_resolutions || "{}"); } catch { }

    if (!ccDepts.length) return ""; // Not a collaborative complaint

    const myDept = deptSession.department || deptSession.dept || "";
    const isCollaborator = ccDepts.includes(myDept) || c.department === myDept;

    const statusDot = (s) => s === "Resolved"
        ? `<span style="color:#10b981;font-weight:700">✓ Done</span>`
        : `<span style="color:#f59e0b">⏳ Pending</span>`;

    const rows = [c.department, ...ccDepts].map(d =>
        `<tr>
          <td style="padding:5px 12px 5px 0;font-size:13px;color:#1e293b;font-weight:${d === c.department ? '700' : '400'}">${d}${d === c.department ? ' <span style="font-size:11px;color:#6366f1">(Primary)</span>' : ''}</td>
          <td style="padding:5px 0;font-size:13px">${statusDot(resolutions[d])}</td>
        </tr>`
    ).join("");

    const myStatus = resolutions[myDept];
    const myBtn = isCollaborator
        ? myStatus === "Resolved"
            ? `<button onclick="markMyPartDone(false)" style="margin-top:10px;padding:6px 14px;font-size:12px;border-radius:8px;border:1.5px solid #64748b;background:transparent;color:#64748b;cursor:pointer">↩ Undo My Resolution</button>`
            : `<button onclick="markMyPartDone(true)" style="margin-top:10px;padding:6px 14px;font-size:12px;border-radius:8px;border:none;background:#10b981;color:#fff;font-weight:700;cursor:pointer">✓ Mark My Part Done</button>`
        : "";

    return `
    <div style="margin-bottom:24px;padding:16px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px">
      <p style="margin:0 0 10px;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:#6366f1">🤝 Collaborating Departments</p>
      <table style="width:100%;border-collapse:collapse">${rows}</table>
      ${myBtn}
    </div>`;
}

// ============================================================
//  INIT
// ============================================================
document.addEventListener("DOMContentLoaded", () => {
    const saved = sessionStorage.getItem("dept_session");
    if (saved) {
        try {
            deptSession = JSON.parse(saved);
            // Support both old (dept/officialId) and new (department/official_id) field names
            const deptName = deptSession.department || deptSession.dept || "";
            const locality = deptSession.locality || "";
            const district = deptSession.district || "";
            const id = deptSession.official_id || deptSession.officialId || "";
            document.getElementById("dept-header-name").textContent = deptName;
            document.getElementById("dept-locality").textContent = `${locality}, ${district}`;
            document.getElementById("display-id").textContent = "ID: " + id;
            document.getElementById("login-screen").classList.remove("active");
            document.getElementById("main-dashboard").classList.add("active");
            loadDeptComplaints();
        } catch { sessionStorage.removeItem("dept_session"); }
    }
});

// ============================================================
//  TRANSCRIBE & TRANSLATE VOICE (dept side only)
// ============================================================
async function transcribeAndTranslateVoice() {
    const c = allComplaints.find(x => x.id === selectedComplaintId);
    if (!c || !c.voice_url) return;

    const btn = document.getElementById("voice-translate-btn");
    const statusEl = document.getElementById("voice-translate-status");
    const toLangSel = document.getElementById("voice-translate-lang");
    const toLang = toLangSel ? toLangSel.value : "en";
    const transcribedBox = document.getElementById("voice-transcribed-box");
    const transcribedOut = document.getElementById("voice-transcribed-text");
    const translatedBox = document.getElementById("voice-translated-box");
    const translatedOut = document.getElementById("voice-translated-text");

    // Reset UI
    if (btn) { btn.textContent = "Transcribing…"; btn.disabled = true; }
    if (statusEl) statusEl.textContent = "";
    if (transcribedBox) transcribedBox.style.display = "none";
    if (translatedBox) translatedBox.style.display = "none";

    try {
        // ── Step 1: Fetch audio → Whisper ────────────────────────
        if (statusEl) statusEl.textContent = "🎤 Sending to Whisper…";
        const audioRes = await fetch(`${API}${c.voice_url}`);
        const audioBlob = await audioRes.blob();
        const ext = c.voice_url.split(".").pop() || "webm";
        const formData = new FormData();
        formData.append("file", audioBlob, `voice.${ext}`);

        const txRes = await fetch(`${API}/transcribe`, { method: "POST", body: formData });
        const txData = await txRes.json();
        const sourceText = txData.text || "";

        if (!sourceText) {
            if (statusEl) statusEl.textContent = "⚠ Could not transcribe — audio may be unclear";
            return;
        }

        // Show transcription
        if (transcribedOut) transcribedOut.textContent = sourceText;
        if (transcribedBox) transcribedBox.style.display = "block";

        // ── Step 2: Translate ─────────────────────────────────────
        if (statusEl) statusEl.textContent = "Translating…";
        if (btn) btn.textContent = "Translating…";
        const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(sourceText)}&langpair=ml|${toLang}`;
        const res = await fetch(url);
        const data = await res.json();
        const translated = data?.responseData?.translatedText;

        if (translated) {
            if (translatedOut) translatedOut.textContent = translated;
            if (translatedBox) translatedBox.style.display = "block";
            const langLabel = toLangSel ? toLangSel.options[toLangSel.selectedIndex].text : toLang;
            if (statusEl) statusEl.textContent = `✅ Done — translated to ${langLabel}`;
        } else {
            if (statusEl) statusEl.textContent = "✅ Transcribed — translation returned no result";
        }

    } catch (err) {
        console.error("Voice transcribe/translate error:", err);
        if (statusEl) statusEl.textContent = "⚠ Failed — check backend and internet";
    } finally {
        if (btn) { btn.textContent = "🎤 Transcribe & Translate"; btn.disabled = false; }
    }
}