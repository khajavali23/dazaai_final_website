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

    // ---------- 4. Three hands, three departments ----------

    const section = document.getElementById("departments");
    if (!section) return;
    const screens = gsap.utils.toArray("[data-department]");
    const together = document.getElementById("together");

    screens.forEach((screen) => splitLetters(screen.querySelector("[data-name]")));

    // The first department comes in while the gold screen moves up.
    addDepartment(
        gsap.timeline({
            defaults: { ease: "none" },
            scrollTrigger: { trigger: section, start: "top 62%", end: "top top", scrub: 0.6, invalidateOnRefresh: true },
        }),
        screens[0],
        0,
    );

    // Then the stage stays, and each new screen slides over the old one.
    // One department: 1 to slide in, 0.8 to look at it. "arrive" is when each screen is ready.
    const STEP = 1.8;
    const arrive = [0];
    const story = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: { trigger: section, start: "top top", end: "bottom bottom", scrub: 0.6, invalidateOnRefresh: true },
    });
    [...screens.slice(1), together].forEach((screen, index) => {
        const start = 0.4 + index * STEP;
        const old = screens[index];
        story
            .fromTo(screen, { yPercent: 100 }, { yPercent: 0, duration: 0.8 }, start)
            .fromTo(old, { scale: 1, opacity: 1 }, { scale: 0.9, opacity: 0.45, duration: 0.8, immediateRender: false }, start)
            .set(old, { opacity: 0 }, start + 0.8); // covered now, so it must not shine through later
        if (screen === together) addTogether(story, start + 0.25);
        else addDepartment(story, screen, start + 0.25);
        arrive.push(start + 1.1);
    });
    story.to({}, { duration: 0.4 }); // time to look at the last screen

    // Keyboard: Tab can go to a link on a screen that is not showing yet. Go to it.
    [...screens, together].forEach((screen, index) => {
        screen.addEventListener("focusin", (event) => {
            if (!event.target.matches(":focus-visible")) return;
            const { start, end } = story.scrollTrigger;
            const top = start + (end - start) * (arrive[index] / story.duration()) + 2;
            if (window.site.lenis) window.site.lenis.scrollTo(top, { immediate: true, force: true });
            else window.scrollTo(0, top);
        });
    });

    // The hand comes from its side and brings the big word with it.
    function addDepartment(timeline, screen, at) {
        const side = screen.classList.contains("department-training") ? 1 : -1;
        const name = screen.querySelector("[data-name]");
        const letters = [...name.querySelectorAll(".letter")];
        const parts = screen.querySelectorAll("[data-part]");
        if (side === 1) letters.reverse();
        // Hidden until their turn, also after the window changes its size.
        gsap.set(letters, { yPercent: 125 });
        gsap.set(parts, { opacity: 0, y: 36 });
        timeline
            .fromTo(screen.querySelector("[data-hand]"), { x: () => side * window.innerWidth * 0.75, rotation: side * 12 }, { x: 0, rotation: 0, duration: 0.8, ease: "power2.out" }, at)
            .fromTo(name, { x: () => side * window.innerWidth * 0.3 }, { x: 0, duration: 0.8, ease: "power2.out" }, at)
            .fromTo(letters, { yPercent: 125 }, { yPercent: 0, duration: 0.4, ease: "power2.out", stagger: { amount: 0.3 } }, at + 0.05)
            .fromTo(parts, { opacity: 0, y: 36 }, { opacity: 1, y: 0, duration: 0.25, ease: "power2.out", stagger: { amount: 0.3 } }, at + 0.3);
    }

    function addTogether(timeline, at) {
        gsap.set("[data-together]", { yPercent: 125 });
        const move = { x: 0, rotation: 0, duration: 0.7, ease: "power2.out" };
        timeline
            .fromTo("[data-join=left]", { x: () => -window.innerWidth * 0.85, rotation: -12 }, move, at)
            .fromTo("[data-join=right]", { x: () => window.innerWidth * 0.85, rotation: 12 }, move, at)
            .fromTo("[data-join=in]", { x: () => -window.innerWidth }, { x: 0, duration: 0.6, ease: "power2.out" }, at + 0.3)
            .fromTo("[data-together]", { yPercent: 125 }, { yPercent: 0, duration: 0.4, ease: "power2.out", stagger: 0.12 }, at + 0.4);
    }

    // Puts each letter in its own box. Screen readers still read the whole word.
    function splitLetters(name) {
        const text = name.textContent;
        name.setAttribute("aria-label", text);
        name.replaceChildren(...Array.from(text, (character) => {
            const box = document.createElement("span");
            const letter = document.createElement("span");
            box.className = "letter-box";
            box.ariaHidden = "true";
            letter.className = "letter";
            letter.textContent = character;
            box.append(letter);
            return box;
        }));
    }
})();
