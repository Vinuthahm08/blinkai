// script.js — FIXED VERSION (November 2025)
// Changes: Use relative paths for SSE and navigation to avoid cross-origin issues.
// Added debug logs for selection.

console.log("[BlinkAI] script loaded");

const SERVER_URL = "http://localhost:5000"; // For file:// redirect only; change to 127.0.0.1 if needed.

// Auto-redirect if opened via file://
if (window.location.protocol === "file:") {
    alert("Do NOT open HTML files directly!\n\nOpening correct URL...");
    window.location.href = SERVER_URL;
}

let options = [];
let currentIndex = 0;
let highlightTimer = null;
let isCalibrated = false;
const DWELL_TIME = 3000; // ms each option stays highlighted

// Refresh list of clickable blocks
function updateOptions() {
    options = Array.from(document.querySelectorAll(".option-block"))
        .map(el => ({ id: el.id, el }))
        .filter(o => o.id);
    console.log("[BlinkAI] Options:", options.map(o => o.id));
}
updateOptions();

// Highlight current option
function highlightCurrent() {
    document.querySelectorAll(".option-block").forEach(b => b.classList.remove("highlighted"));
    if (options.length === 0) return;
    const current = options[currentIndex];
    if (current && current.el) {
        current.el.classList.add("highlighted");
        current.el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
}

// Start scanning
function startScanning() {
    if (highlightTimer) clearInterval(highlightTimer);
    highlightCurrent();
    highlightTimer = setInterval(() => {
        currentIndex = (currentIndex + 1) % options.length;
        highlightCurrent();
    }, DWELL_TIME);
}

// Stop scanning temporarily (visual feedback)
function pauseScanning(ms = 1200) {
    if (highlightTimer) clearInterval(highlightTimer);
    setTimeout(() => {
        if (isCalibrated) startScanning();
    }, ms);
}

// THIS IS THE FIXED PART: Selects the CURRENTLY highlighted item
function selectCurrentOption() {
    if (!isCalibrated) {
        console.log("[BlinkAI] Ignored blink - not calibrated");
        return;
    }

    updateOptions();
    if (options.length === 0) return;

    const selected = options[currentIndex];
    if (!selected) return;

    console.log("[BlinkAI] SELECTED:", selected.id);
    console.log("[BlinkAI] DEBUG: Attempting navigation or alert for", selected.id);

    // Visual feedback
    selected.el.style.transform = "scale(1.1)";
    setTimeout(() => { selected.el.style.transform = ""; }, 300);

    // NAVIGATE TO CORRECT PAGE (using relative path)
    const map = {
        water: "/water.html",
        food: "/food.html",
        personal: "/personal.html",
        entertainment: "/entertainment.html",
        warm: null, cold: null, juice: null,
        meals: null, snacks: null,
        washroom: null, brushing: null,
        movies: null, songs: null
    };

    const target = map[selected.id];
    if (target) {
        console.log("[BlinkAI] DEBUG: Navigating to", target);
        window.location.href = target;
    } else {
        // Sub-options (stay on page, just show alert)
        alert(`You selected: ${selected.id.toUpperCase()}`);
        pauseScanning(1500);
    }
}

// Reset to first option (long blink)
function resetToStart() {
    currentIndex = 0;
    highlightCurrent();
    pauseScanning(800);
}

// SSE Connection — receives blink events (using relative path)
let eventSource = null;
function connectBlinkEvents() {
    try {
        eventSource = new EventSource("/blink_stream");

        eventSource.onopen = () => {
            console.log("[BlinkAI] Connected to blink events");
        };

        eventSource.onmessage = (e) => {
            const event = e.data.trim();
            if (!event) return;

            console.log("[BlinkAI] Event:", event);

            if (event === "CALIB_DONE") {
                isCalibrated = true;
                document.body.style.opacity = "1";
                startScanning();
            }
            else if (event === "SELECT") {
                selectCurrentOption();
            }
            else if (event === "RESET") {
                resetToStart();
            }
        };

        eventSource.onerror = () => {
            console.warn("[BlinkAI] SSE failed — will retry...");
            eventSource.close();
            setTimeout(connectBlinkEvents, 2000);
        };

    } catch (err) {
        console.error("[BlinkAI] Cannot connect to server:", err);
    }
}

// Mouse click support (for testing)
document.addEventListener("click", (e) => {
    const block = e.target.closest(".option-block");
    if (!block) return;
    const id = block.id;
    currentIndex = options.findIndex(o => o.id === id);
    if (currentIndex !== -1) selectCurrentOption();
});

// Start everything
window.addEventListener("load", () => {
    // Prevent any file:// nonsense
    if (window.location.protocol === "file:") return;

    connectBlinkEvents();

    // Fallback: if no calibration in 5 seconds, start scanning anyway
    setTimeout(() => {
        if (!isCalibrated) {
            console.warn("[BlinkAI] No calibration detected — starting in demo mode");
            isCalibrated = true;
            startScanning();
        }
    }, 5000);
});

// Debug helper (optional)
window.__debug = {
    select: () => selectCurrentOption(),
    reset: () => resetToStart(),
    status: () => ({ isCalibrated, currentIndex, options: options.map(o => o.id) })
};