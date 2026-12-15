// The footer: it waits under the page, and the name is stamped in gold.
(() => {
    const { canAnimate } = window.site;
    const footer = document.getElementById("site-footer");
    const inner = document.getElementById("footer-inner");
    const stamp = document.getElementById("stamp");
    const words = document.getElementById("stamp-words");
    const pressed = document.getElementById("stamp-pressed");
    const spread = document.getElementById("stamp-spread");

    // ---------- The name fills the width ----------

    function fitName() {
        const style = getComputedStyle(stamp);
        const space = stamp.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
        const size = parseFloat(getComputedStyle(pressed).fontSize);
        // A short name must not become taller than 60% of the screen.
        const best = Math.min(size * (space / pressed.offsetWidth), window.innerHeight * 0.6);
        stamp.style.setProperty("--size", `${best.toFixed(2)}px`);
    }
    fitName();
    document.fonts?.ready.then(fitName);
    let lastWidth = window.innerWidth;
    window.addEventListener("resize", () => {
        if (window.innerWidth === lastWidth) return; // phones resize when the address bar hides
        lastWidth = window.innerWidth;
        fitName();
    });

    // ---------- Newsletter: send without leaving the page ----------

    const form = document.getElementById("newsletter");
    if (form) {
        const answer = document.getElementById("newsletter-answer");
        const button = form.querySelector("button");
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            button.disabled = true;
            try {
                const reply = await fetch(form.action, {
                    method: "POST",
                    body: new FormData(form),
                    headers: { Accept: "application/json" },
                });
                const { ok, text } = await reply.json();
                answer.textContent = text;
                if (ok) form.reset();
            } catch {
                answer.textContent = "It did not work. Please try again.";
            }
            button.disabled = false;
            if (canAnimate()) gsap.fromTo(answer, { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.5 });
        });
    }

    // ---------- Back to top ----------

    document.getElementById("to-top").addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();
        if (window.site.lenis) window.site.lenis.scrollTo(0, { duration: 2.2, force: true });
        else window.scrollTo(0, 0);
        // The keyboard also starts again from the top.
        document.getElementById("content").focus({ preventScroll: true });
    });

    if (!canAnimate()) return;

    // ---------- The page lifts up like a sheet ----------

    // The footer moves down while the page moves up, so it seems to stay still.
    // On touch screens it moves less, because the finger scrolls very directly.
    const part = matchMedia("(pointer: coarse)").matches ? 0.4 : 1;
    const reveal = () => Math.min(window.innerHeight, footer.offsetHeight);
    gsap.fromTo(inner, { y: () => -reveal() * part }, {
        y: 0,
        ease: "none",
        scrollTrigger: { trigger: footer, start: "top bottom", end: () => `+=${reveal()}`, scrub: true, invalidateOnRefresh: true },
    });

    // ---------- Parts come in when they are on the screen ----------

    function whenSeen(element, amount, run) {
        const watcher = new IntersectionObserver((entries) => {
            if (!entries.some((entry) => entry.isIntersecting)) return;
            watcher.disconnect();
            run();
        }, { threshold: amount });
        watcher.observe(element);
    }

    const title = document.getElementById("footer-title");
    const titleWords = title.querySelectorAll(".word > span");
    gsap.set(titleWords, { yPercent: 130 });
    whenSeen(title, 0.35, () => {
        gsap.to(titleWords, { yPercent: 0, duration: 1.2, ease: "expo.out", stagger: 0.11 });
    });

    // The box outside stays, and only the inside moves. So the watcher is exact.
    footer.querySelectorAll("[data-rise]").forEach((box) => {
        const rows = box.matches(".footer-column") ? box.querySelectorAll(".footer-heading, li") : box.children;
        gsap.set(rows, { opacity: 0, y: 46 });
        whenSeen(box, 0.15, () => {
            const order = [...box.parentElement.children].indexOf(box);
            gsap.to(rows, { opacity: 1, y: 0, duration: 0.9, ease: "expo.out", stagger: 0.05, delay: order * 0.08, clearProps: "transform,opacity" });
        });
    });

    // ---------- The gold stamp ----------

    const still = document.getElementById("stamp-still");
    const heart = document.getElementById("stamp-heart");
    const size = { now: 0.001 };
    // The circle grows, and the name inside shrinks by the same amount.
    const setSpread = () => {
        gsap.set(spread, { scale: size.now });
        gsap.set(still, { scale: 1 / size.now });
    };
    setSpread();
    gsap.set(spread, { opacity: 0 });
    gsap.set(heart, { xPercent: -48.9, yPercent: -55 }); // the middle of the heart shape

    whenSeen(stamp, 0.75, () => {
        const small = Math.min(1, (words.offsetHeight * 1.5) / (heart.getBoundingClientRect().height * 0.62));
        gsap.timeline({ onComplete: followMouse })
            // the heart comes down
            .fromTo(heart, { y: () => -window.innerHeight * 0.7, scale: small * 1.9, rotation: -16, opacity: 1 }, { y: 0, scale: small, rotation: 0, duration: 0.75, ease: "power3.in" })
            // it hits the leather
            .to(words, { y: 10, scale: 0.985, duration: 0.08, ease: "power2.out" })
            .to(heart, { scale: small * 0.9, duration: 0.08, ease: "power2.out" }, "<")
            .to(words, { y: 0, scale: 1, duration: 0.9, ease: "elastic.out(1, 0.45)" })
            // the gold goes through all the letters
            .set(spread, { opacity: 1 }, "<")
            .to(size, { now: 1, duration: 1.3, ease: "power2.inOut", onUpdate: setSpread }, "<")
            .to(heart, { scale: small * 1.25, opacity: 0, duration: 0.6, ease: "power2.out" }, "<0.1");
    });

    // ---------- Light follows the mouse on the gold ----------

    function followMouse() {
        const light = document.getElementById("stamp-light");
        const name = document.getElementById("stamp-light-still");
        gsap.set(name, { xPercent: -50, yPercent: -50 });
        // The round window and the name inside move in opposite directions.
        const move = ["x", "y"].map((axis) => [
            gsap.quickTo(light, axis, { duration: 0.5 }),
            gsap.quickTo(name, axis, { duration: 0.5 }),
        ]);
        stamp.addEventListener("pointermove", (event) => {
            if (event.pointerType !== "mouse") return;
            const box = words.getBoundingClientRect();
            const place = [event.clientX - box.left - box.width / 2, event.clientY - box.top - box.height / 2];
            move.forEach(([moveLight, moveName], index) => {
                moveLight(place[index]);
                moveName(-place[index]);
            });
            gsap.to(light, { opacity: 1, duration: 0.3, overwrite: "auto" });
        });
        stamp.addEventListener("pointerleave", () => gsap.to(light, { opacity: 0, duration: 0.5, overwrite: "auto" }));
    }
})();
