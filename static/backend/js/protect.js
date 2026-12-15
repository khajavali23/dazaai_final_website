// The safe player for class videos. The student's name shows for a moment, and
// the video closes when the student leaves it or presses a screenshot key.
// No website can see another phone that films the screen. The name is for that.
(() => {
    const player = document.getElementById("player");
    const video = document.getElementById("class-video");
    const cover = document.getElementById("player-cover");
    const reason = document.getElementById("player-reason");
    const form = document.getElementById("video-form");
    const resume = document.getElementById("player-resume");
    const play = document.getElementById("player-play");
    const seek = document.getElementById("player-seek");
    const time = document.getElementById("player-time");
    const sound = document.getElementById("player-sound");
    const full = document.getElementById("player-full");

    // ---------- The name over the video ----------

    // A clear video is important, so one small name shows for 3 seconds, near the
    // top or the bottom, then goes away for about 2 minutes. The time is random.
    const SHOW = 3;
    const between = (from, to) => from + Math.random() * (to - from);
    const mark = document.createElement("p");
    mark.className = "player-mark";
    mark.setAttribute("aria-hidden", "true");
    player.insertBefore(mark, cover);
    let wait = between(5, 20); // seconds of playing until the next name
    let left = 0; // seconds that the name still stays

    function placeMark() {
        const now = new Date().toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
        mark.textContent = `${player.dataset.mark} ${now}`;
        // The picture can be smaller than its box, with black edges.
        const [wide, high] = [video.videoWidth || 16, video.videoHeight || 9];
        const scale = Math.min(video.clientWidth / wide, video.clientHeight / high);
        const [width, height] = [wide * scale, high * scale];
        const x = (video.clientWidth - width) / 2 + Math.random() * Math.max(0, width - mark.offsetWidth);
        const fromTop = Math.random() < 0.5 ? height * 0.03 : height * 0.97 - mark.offsetHeight;
        mark.style.left = `${x}px`;
        mark.style.top = `${(video.clientHeight - height) / 2 + fromTop}px`;
    }
    const isMarkGone = () => {
        const style = getComputedStyle(mark);
        return mark.parentNode !== player || style.display === "none" || style.visibility !== "visible" || Number(style.opacity) < 0.2;
    };
    setInterval(() => {
        if (video.paused) return;
        if (left > 0) {
            left -= 1;
            if (isMarkGone()) { // somebody removed or hid it
                mark.removeAttribute("style");
                player.insertBefore(mark, cover);
                left = 0;
                wait = 1; // it comes back at once
                close("Your name must stay on the video.");
            } else if (left === 0) mark.classList.remove("is-shown");
            return;
        }
        wait -= 1;
        if (wait > 0) return;
        wait = between(90, 150);
        left = SHOW;
        placeMark();
        mark.classList.add("is-shown");
    }, 1000);

    // ---------- Close and open ----------

    let hasStarted = false;
    function close(text) {
        if (!hasStarted) return;
        video.pause();
        reason.textContent = text;
        cover.hidden = false;
    }
    resume.addEventListener("click", () => {
        cover.hidden = true;
        video.play();
        play.focus();
    });
    // The keyboard or another program must not start it behind the cover.
    video.addEventListener("play", () => {
        hasStarted = true;
        if (!cover.hidden) video.pause();
    });

    const LEFT = "The video closed because you left this page.";
    const PICTURE = "Screenshots and recording are not allowed. Your name shows on this video.";
    window.addEventListener("blur", () => close(LEFT));
    window.addEventListener("pagehide", () => close(LEFT));
    window.addEventListener("beforeprint", () => close(PICTURE));
    document.addEventListener("visibilitychange", () => { if (document.hidden) close(LEFT); });

    // ---------- Recording tries ----------

    // Our server counts them. After 3, it locks the videos.
    async function strike() {
        try {
            const reply = await fetch(player.dataset.strike, { method: "POST", body: new FormData(form), keepalive: true });
            if (!reply.ok) return;
            const { locked, left } = await reply.json();
            if (locked) {
                reason.textContent = "Your class videos are locked now. Please contact our team.";
                resume.remove();
                cover.hidden = false;
                video.pause();
                video.removeAttribute("src");
                video.load();
            } else {
                reason.textContent = `${PICTURE} If you try ${left === 1 ? "1 more time" : `${left} more times`}, all your videos lock.`;
            }
        } catch { /* No internet: the video is closed anyway. */ }
    }

    // A Mac does not tell us about 3, 4 or 5, only about Command + Shift. So we wait
    // a moment. Another letter or a new tab means it was not a recording key.
    let waiting = 0;
    function maybeStrike() {
        clearTimeout(waiting);
        waiting = setTimeout(() => { waiting = 0; if (!document.hidden) strike(); }, 700);
    }

    document.addEventListener("keydown", (event) => {
        const wasOpen = hasStarted && cover.hidden;
        const isPictureKey = /^Digit[345]$/.test(event.code) || event.code === "KeyS";
        if (waiting && !isPictureKey && !["Meta", "Shift"].includes(event.key)) {
            clearTimeout(waiting);
            waiting = 0;
        }
        if (wasOpen && event.metaKey && event.shiftKey && (isPictureKey || ["Meta", "Shift"].includes(event.key))) maybeStrike();
        if (wasOpen && event.key === "PrintScreen") strike();
        const key = event.key.toLowerCase();
        const isCommand = event.metaKey || event.ctrlKey;
        // Mac: Command + Shift + 3, 4 or 5. Windows: Windows + Shift + S.
        if (key === "printscreen" || (event.metaKey && event.shiftKey)) close(PICTURE);
        if (isCommand && (key === "s" || key === "p")) {
            event.preventDefault();
            close(PICTURE);
        }
    });
    // Windows sends this key only when it goes up.
    document.addEventListener("keyup", (event) => {
        if (event.key !== "PrintScreen") return;
        const wasOpen = hasStarted && cover.hidden;
        close(PICTURE);
        if (wasOpen) strike();
    });
    player.addEventListener("contextmenu", (event) => event.preventDefault());
    // A small window over other programs has no name on it.
    video.addEventListener("enterpictureinpicture", () => {
        document.exitPictureInPicture?.();
        close(PICTURE);
    });

    // ---------- Buttons ----------

    const clock = (seconds) => {
        const all = Math.floor(seconds || 0);
        const [hours, minutes] = [Math.floor(all / 3600), Math.floor(all / 60) % 60];
        const rest = String(all % 60).padStart(2, "0");
        return hours ? `${hours}:${String(minutes).padStart(2, "0")}:${rest}` : `${minutes}:${rest}`;
    };
    const length = () => (Number.isFinite(video.duration) ? video.duration : 0);
    function showTime() {
        seek.max = length();
        seek.value = video.currentTime;
        time.textContent = `${clock(video.currentTime)} / ${clock(length())}`;
        seek.setAttribute("aria-valuetext", time.textContent);
    }
    const toggle = () => { if (video.paused) video.play(); else video.pause(); };
    play.addEventListener("click", toggle);
    video.addEventListener("click", toggle);
    ["play", "pause", "ended"].forEach((name) => video.addEventListener(name, () => { play.textContent = video.paused ? "Play" : "Pause"; }));
    ["timeupdate", "loadedmetadata", "durationchange", "seeked"].forEach((name) => video.addEventListener(name, showTime));
    seek.addEventListener("input", () => { video.currentTime = Number(seek.value); });
    sound.addEventListener("click", () => {
        video.muted = !video.muted;
        sound.textContent = video.muted ? "Sound on" : "Sound off";
    });
    document.getElementById("player-speed").addEventListener("change", ({ target }) => { video.playbackRate = Number(target.value); });

    // The whole player becomes big, not only the video. So the name stays on it.
    function showFull() {
        const isBig = Boolean(document.fullscreenElement) || player.classList.contains("is-big");
        full.textContent = isBig ? "Small screen" : "Full screen";
    }
    full.addEventListener("click", async () => {
        if (document.fullscreenElement) await document.exitFullscreen();
        else if (player.requestFullscreen) await player.requestFullscreen().catch(() => player.classList.toggle("is-big"));
        else player.classList.toggle("is-big"); // iPhone
        showFull();
    });
    document.addEventListener("fullscreenchange", showFull);
    showTime();
})();
