
// ========================================
// AI ONLINE EXAM - MONITORING.JS
// ========================================

let monitoringStream = null;
let monitoringInterval = null;
let isAnalyzing = false;
let monitoringStarted = false;
let tabSwitchRecorded = false;

// Get the current attempt ID
function getAttemptId() {
    if (typeof ATTEMPT_ID !== "undefined") {
        return ATTEMPT_ID;
    }

    return window.ATTEMPT_ID || null;
}

// Send a violation to Flask and MySQL
async function sendViolation(
    type,
    severity = "MEDIUM",
    confidence = 100
) {
    const attemptId = getAttemptId();

    if (!attemptId) {
        console.error("Attempt ID is missing.");
        return;
    }

    try {
        const response = await fetch("/student/violation", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                attempt_id: attemptId,
                violation_type: type,
                severity: severity,
                confidence: confidence
            })
        });

        const data = await response.json();

        if (!response.ok) {
            console.error("Violation recording failed:", data);
            return;
        }

        console.log("Violation recorded:", type, data);
    } catch (error) {
        console.error("Violation request failed:", error);
    }
}

// Capture one webcam frame
function captureFrame() {
    const video = document.getElementById("webcam");

    if (
        !video ||
        !monitoringStream ||
        video.readyState < 2 ||
        video.videoWidth === 0 ||
        video.videoHeight === 0
    ) {
        return null;
    }

    const canvas = document.createElement("canvas");

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const context = canvas.getContext("2d");

    if (!context) {
        return null;
    }

    context.drawImage(
        video,
        0,
        0,
        canvas.width,
        canvas.height
    );

    return canvas.toDataURL("image/jpeg", 0.75);
}

// Send a frame to the Flask detection route
async function analyzeFrame() {
    if (
        !monitoringStarted ||
        !monitoringStream ||
        document.hidden ||
        isAnalyzing
    ) {
        return;
    }

    const attemptId = getAttemptId();
    const image = captureFrame();

    if (!attemptId || !image) {
        return;
    }

    isAnalyzing = true;

    try {
        const response = await fetch("/student/analyze-frame", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                attempt_id: attemptId,
                image: image
            })
        });

        const result = await response.json();

        if (!response.ok) {
            console.error("Frame analysis failed:", result);
            return;
        }

        console.log("Frame analysis:", result);

        // Update camera status, if this element exists
        const status = document.getElementById("cameraStatus");

        if (status) {
            const head = result.head_direction || "Unknown";
            const eyes = result.eye_direction || result.eyes || "Unknown";

            status.textContent =
                `Camera active | Head: ${head} | Eyes: ${eyes}`;
        }

    } catch (error) {
        console.error("Frame analysis error:", error);
    } finally {
        isAnalyzing = false;
    }
}

// Start webcam and monitoring
async function startMonitoring() {
    if (monitoringStarted) {
        return;
    }

    const video = document.getElementById("webcam");
    const status = document.getElementById("cameraStatus");

    if (!video) {
        console.error(
            'Webcam element not found. Check exam.html for id="webcam".'
        );
        return;
    }

    if (!navigator.mediaDevices ||
        !navigator.mediaDevices.getUserMedia) {
        if (status) {
            status.textContent =
                "Camera access is not supported by this browser.";
        }

        return;
    }

    try {
        if (status) {
            status.textContent = "Requesting camera permission...";
        }

        monitoringStream =
            await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 640 },
                    height: { ideal: 480 }
                },
                audio: false
            });

        video.srcObject = monitoringStream;

        await video.play();

        monitoringStarted = true;

        if (status) {
            status.textContent = "Camera active. Monitoring started.";
        }

        // Analyze immediately, then every 3 seconds
        analyzeFrame();

        monitoringInterval = setInterval(
            analyzeFrame,
            3000
        );

        console.log("Exam monitoring started.");

    } catch (error) {
        console.error("Could not start webcam:", error);

        if (status) {
            status.textContent =
                "Camera access failed. Allow camera permission and retry.";
        }

        stopMonitoring();
    }
}

// Stop webcam and monitoring
function stopMonitoring() {
    monitoringStarted = false;

    if (monitoringInterval !== null) {
        clearInterval(monitoringInterval);
        monitoringInterval = null;
    }

    if (monitoringStream) {
        monitoringStream.getTracks().forEach(track => {
            track.stop();
        });

        monitoringStream = null;
    }

    const video = document.getElementById("webcam");

    if (video) {
        video.srcObject = null;
    }

    isAnalyzing = false;

    console.log("Exam monitoring stopped.");
}

// Record a tab switch only when the exam is being monitored
document.addEventListener("visibilitychange", function () {
    if (!monitoringStarted) {
        return;
    }

    if (document.hidden) {
        if (!tabSwitchRecorded) {
            tabSwitchRecorded = true;

            sendViolation(
                "TAB_SWITCH",
                "HIGH",
                100
            );
        }
    } else {
        tabSwitchRecorded = false;

        // Analyze again when the exam tab becomes visible
        analyzeFrame();
    }
});

// Stop the camera when leaving the page
window.addEventListener("beforeunload", function () {
    stopMonitoring();
});

// Make functions available to other JavaScript files
window.startMonitoring = startMonitoring;
window.stopMonitoring = stopMonitoring;
window.analyzeFrame = analyzeFrame;
window.sendViolation = sendViolation;

// Start monitoring after the page loads
if (document.readyState === "loading") {
    document.addEventListener(
        "DOMContentLoaded",
        startMonitoring
    );
} else {
    startMonitoring();
}
