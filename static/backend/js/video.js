// Tells our server which parts of the class video the student really played.
// The video has 20 equal parts. Jumping to the end does not count.
const video = document.getElementById("class-video");
const progressText = document.getElementById("video-progress");
const token = document.querySelector("#video-form [name=csrfmiddlewaretoken]").value;
const partCount = Number(video.dataset.parts);
const savedParts = new Set(JSON.parse(document.getElementById("seen-parts").textContent));
let isSending = false;

function playedSeconds(from, to) {
    let total = 0;
    for (let i = 0; i < video.played.length; i += 1) {
        total += Math.max(0, Math.min(to, video.played.end(i)) - Math.max(from, video.played.start(i)));
    }
    return total;
}

function newParts() {
    const length = video.duration / partCount;
    if (!Number.isFinite(length) || length <= 0) return [];
    const parts = [];
    for (let part = 0; part < partCount; part += 1) {
        const isPlayed = playedSeconds(part * length, (part + 1) * length) >= length * 0.8;
        if (isPlayed && !savedParts.has(part)) parts.push(part);
    }
    return parts;
}

async function send(parts) {
    if (isSending) return;
    isSending = true;
    let isSaved = false;
    const data = new FormData();
    data.append("csrfmiddlewaretoken", token);
    parts.forEach((part) => data.append("part", part));
    try {
        const response = await fetch(video.dataset.url, { method: "POST", body: data, keepalive: true });
        if (!response.ok) throw new Error(response.status);
        const result = await response.json();
        parts.forEach((part) => savedParts.add(part));
        isSaved = true;
        progressText.textContent = result.watched
            ? "You watched this video."
            : `You watched ${result.percent}% of this video.`;
    } catch {
        // Not saved. The next call sends the same parts again.
        progressText.textContent = "We could not save your progress. Check your internet.";
    } finally {
        isSending = false;
    }
    // The student may have played more while we were sending.
    if (isSaved) sendNewParts();
}

function sendNewParts() {
    const parts = newParts();
    if (parts.length) send(parts);
}

video.addEventListener("play", () => send([]), { once: true });
video.addEventListener("timeupdate", sendNewParts);
video.addEventListener("pause", sendNewParts);
video.addEventListener("ended", sendNewParts);
