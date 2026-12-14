// Home page. The hands join into a heart, then the heart opens on scroll.
(() => {
    const { canAnimate } = window.site;
    if (!canAnimate()) return;

    const track = document.getElementById("opening-track");
    const opening = document.getElementById("opening");
    const mark = document.getElementById("mark");
    const glint = document.getElementById("glint");
    const lines = opening.querySelectorAll("[data-line]");
    const note = opening.querySelector("[data-note]");
    const root = document.documentElement;

    root.classList.add("can-move"); // makes the opening long, see home.css

    // ---------- 1. First load ----------

    const far = () => window.innerWidth * 0.85;
    const intro = gsap.timeline({ defaults: { ease: "expo.out" } });
    intro
        .fromTo("#hand-l", { x: () => -far(), rotation: -9, opacity: 1 }, { x: 0, rotation: 0, opacity: 1, duration: 1.7 }, 0.1)
        .fromTo("#hand-r", { x: far, rotation: 9, opacity: 1 }, { x: 0, rotation: 0, opacity: 1, duration: 1.7 }, 0.1)
        .fromTo("#hand-a", { x: () => -far() * 1.2, opacity: 1 }, { x: 0, opacity: 1, duration: 1.4 }, 0.7)
        .fromTo(mark, { scale: 1.12 }, { scale: 1, duration: 2 }, 0.1)
        .fromTo(lines, { yPercent: 115, opacity: 1 }, { yPercent: 0, opacity: 1, duration: 1.3, stagger: 0.14 }, 0.95)
        .fromTo("#glint", { opacity: 0 }, { opacity: 0.9, duration: 0.3 }, 1.3)
        .fromTo("#glint span", { xPercent: -170 }, { xPercent: 170, duration: 1.5, ease: "power2.inOut" }, 1.3);
    if (note) intro.fromTo(note, { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 1 }, 1.5);

    // ---------- 2. Light follows the mouse ----------

    const light = glint.firstElementChild;
    intro.eventCallback("onComplete", () => {
        gsap.set(light, { xPercent: 0, x: mark.offsetWidth });
        const moveX = gsap.quickTo(light, "x", { duration: 0.7 });
        const moveY = gsap.quickTo(light, "y", { duration: 0.7 });
        opening.addEventListener("pointermove", (event) => {
            if (event.pointerType !== "mouse") return;
            const box = mark.getBoundingClientRect();
            moveX(event.clientX - box.left - box.width / 2);
            moveY(event.clientY - box.top - box.height / 2);
        });
    });

    // ---------- 3. Scroll: the hands let go and the heart opens ----------

    // How big the heart must be to cover every corner of the screen.
    const fullHeart = () => Math.hypot(window.innerWidth, window.innerHeight) / (mark.offsetWidth * 0.13);

    // immediateRender is off, so this does not touch the first animation.
    const scroll = gsap.timeline({
        defaults: { ease: "none", immediateRender: false },
        scrollTrigger: {
            trigger: track,
            start: "top top",
            end: "bottom bottom",
            scrub: 0.6,
            invalidateOnRefresh: true,
            onUpdate: (self) => { if (self.progress > 0.01 && intro.isActive()) intro.progress(1); },
        },
    });
    scroll
        .to(glint, { opacity: 0, duration: 0.08 }, 0)
        .fromTo(lines[0].parentElement, { x: 0 }, { x: () => -window.innerWidth, duration: 0.6, ease: "power1.in" }, 0.02)
        .fromTo("#hand-a", { x: 0 }, { x: () => -window.innerWidth, duration: 0.5, ease: "power1.in" }, 0.02)
        .fromTo("#heart", { scale: 0, opacity: 1 }, { scale: 1, opacity: 1, duration: 0.3, ease: "power1.out" }, 0.18)
        .fromTo("#hand-l", { x: 0, rotation: 0 }, { x: () => -window.innerWidth * 0.8, rotation: -14, duration: 0.5, ease: "power2.in" }, 0.4)
        .fromTo("#hand-r", { x: 0, rotation: 0 }, { x: () => window.innerWidth * 0.8, rotation: 14, duration: 0.5, ease: "power2.in" }, 0.4)
        .to("#heart", { scale: fullHeart, duration: 0.5, ease: "power3.in" }, 0.48)
        .to({}, { duration: 0.5 }); // the screen stays gold while the next part comes in
    if (lines[1]) scroll.fromTo(lines[1].parentElement, { x: 0 }, { x: () => window.innerWidth, duration: 0.6, ease: "power1.in" }, 0.02);
    if (note) scroll.fromTo(note, { opacity: 1 }, { opacity: 0, duration: 0.15 }, 0.02);

    // ---------- 4. Divisions: the big words slide in with the scroll ----------

    gsap.utils.toArray("[data-division]").forEach((row, index) => {
        gsap.fromTo(
            row.querySelector("[data-slide]"),
            { x: () => window.innerWidth * (index % 2 ? 0.34 : -0.34) },
            { x: 0, ease: "power2.out", scrollTrigger: { trigger: row, start: "top bottom", end: "top 40%", scrub: 0.6, invalidateOnRefresh: true } },
        );
        gsap.from(row.querySelector(".division-about"), {
            opacity: 0,
            y: 40,
            duration: 0.9,
            scrollTrigger: { trigger: row, start: "top 62%" },
        });
    });
})();
