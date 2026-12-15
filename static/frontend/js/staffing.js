// Staffing page. The scroll moves a camera forward through a deep 3D space.
(() => {
    const { canAnimate } = window.site;
    if (!canAnimate()) return;

    const flight = document.getElementById("flight");
    const stage = document.getElementById("flight-stage");
    const world = document.getElementById("world");
    const rail = document.getElementById("rail");
    document.documentElement.classList.add("can-fly"); // see staffing.css

    const DEPTH = 1700; // how far one stop is from the next one, in px

    // For each kind of stop: how much scroll to fly there, and to look at it.
    const SCROLL = {
        title: [0, 0.2],
        service: [0.5, 0.32],
        all: [0.7, 0.55],
        step: [0.4, 0.2],
        words: [0.35, 1.5],
        end: [0.5, 0.3],
    };
    // Services come from different sides: [x, y, turn X, turn Y, turn Z] for one stop of distance.
    const WAYS = [
        [0.5, -0.1, 0, -55, 0],
        [-0.45, 0.5, 45, 25, -30],
        [0.1, -0.65, -50, 0, 20],
        [-0.6, 0.1, 0, 65, 12],
    ];

    const stops = gsap.utils.toArray("[data-stop]").map((element, index) => ({
        element,
        index,
        kind: element.dataset.stop,
        theme: element.dataset.theme,
        text: element.querySelector("[data-text]"),
        picture: element.querySelector("[data-picture]"),
        cards: [...element.querySelectorAll("[data-card]")],
        words: [...element.querySelectorAll("[data-word]")],
        links: element.querySelectorAll("a"),
        isShown: null,
    }));
    const services = stops.filter((stop) => stop.kind === "service");
    services.forEach((stop, index) => { stop.way = WAYS[index % WAYS.length]; });

    // ---------- Dots and lines that pass by ----------

    const RANGE = 4200;
    const small = window.innerWidth < 800;
    const specks = Array.from({ length: small ? 36 : 70 }, (_, index) => {
        const element = document.createElement("i");
        const isLine = index % 2 === 0;
        element.className = isLine ? "streak" : "dot";
        element.ariaHidden = "true";
        world.prepend(element);
        const angle = index * 2.4; // spreads them evenly around the middle
        const far = 320 + ((index * 137) % 900);
        return { element, isLine, x: Math.cos(angle) * far * 1.3, y: Math.sin(angle) * far * 0.8, z: (index * 611) % RANGE };
    });

    // ---------- Draw one moment of the flight ----------

    const { clamp } = gsap.utils;
    const view = { camera: 0, words: 0 };
    let width = window.innerWidth;
    let height = window.innerHeight;
    let theme = "plum";

    function draw() {
        const { camera } = view;
        width = window.innerWidth;
        height = window.innerHeight;
        stops.forEach((stop) => {
            const ahead = stop.index - camera; // 1 = one stop in front, 0 = here, below 0 = behind
            const reach = 1.4;
            const isShown = ahead > -0.62 && ahead < reach;
            if (isShown !== stop.isShown) {
                stop.isShown = isShown;
                stop.element.style.willChange = isShown ? "transform" : "";
                stop.element.style.opacity = isShown ? "" : 0;
                if (!isShown) stop.element.style.transform = "translateZ(-9000px)";
            }
            stop.element.classList.toggle("is-here", Math.abs(ahead) < 0.25);
            if (!isShown) return;

            const [x, y, turnX, turnY, turnZ] = stop.way ?? [0, 0, 0, 0, 0];
            stop.element.style.transform = `translate3d(${x * ahead * width}px, ${y * ahead * height}px, ${-ahead * DEPTH}px) rotateX(${turnX * ahead}deg) rotateY(${turnY * ahead}deg) rotateZ(${turnZ * ahead}deg)`;

            // Words show only near the camera. A picture comes a little earlier, but only
            // after the stop before it has started to leave, so it never covers its words.
            const text = clamp(0, 1, 1.35 - Math.abs(ahead) * (ahead < 0 ? 6 : 3.2));
            if (stop.text) stop.text.style.opacity = text;
            if (stop.picture) {
                stop.picture.style.opacity = ahead < 0 ? clamp(0, 1, 1 + (ahead + 0.3) * 4) : clamp(0, 1, (0.93 - ahead) * 3);
            }
            if (stop.cards.length) drawCards(stop, ahead);
            if (stop.words.length) drawWords(stop, ahead);
            if (stop.kind === "step") stop.element.style.setProperty("opacity", clamp(0, 1, ahead < 0 ? 1 + (ahead + 0.35) * 4 : (1.4 - ahead) * 1.5));
        });

        specks.forEach(({ element, isLine, x, y, z }) => {
            const place = ((z + camera * DEPTH * 0.8 + view.words * 900) % RANGE) - RANGE + 900;
            element.style.transform = `translate3d(${x}px, ${y}px, ${place}px)${isLine ? " rotateY(90deg)" : ""}`;
        });

        const now = stops[clamp(0, stops.length - 1, Math.round(camera + 0.1))];
        if (now.theme !== theme) changeSky(now.theme);
        rail?.classList.toggle("is-on", now.kind === "service");
        rail?.querySelectorAll("a").forEach((link, index) => link.classList.toggle("is-now", services[index] === now));
    }

    // All services: each card comes from its own far place to the table.
    function drawCards(stop, ahead) {
        stop.cards.forEach((card, index) => {
            const away = Math.max(ahead, 0);
            const side = index % 2 ? 1 : -1;
            const turn = side * (30 + index * 9) * away;
            card.style.transform = `translate3d(${side * (0.15 + (index % 5) * 0.12) * away * width}px, ${((index % 3) - 1) * 0.5 * away * height}px, ${-((index * 337) % 1500) * away}px) rotate(${turn}deg)`;
            card.style.opacity = ahead < 0 ? clamp(0, 1, 1 + ahead * 4) : clamp(0, 1, 1.5 - ahead * 1.6);
        });
    }

    // Industries: the words fly past the camera, left and right.
    function drawWords(stop, ahead) {
        const GAP = 620;
        const flown = view.words * (stop.words.length * GAP + 300);
        stop.words.forEach((word, index) => {
            const z = flown - (index + 1) * GAP;
            const side = index % 2 ? 1 : -1;
            const x = side * (small ? 0.14 : 0.2) * width;
            const y = [-0.2, 0.14, 0.02, 0.24, -0.1][index % 5] * height;
            word.style.transform = `translate3d(calc(-50% + ${x}px), calc(-50% + ${y}px), ${z}px)`;
            const near = z > 250 ? 1 - (z - 250) / 350 : 1;
            const far = 1 - (-z - 250) / 1050;
            word.style.opacity = clamp(0, 1, Math.min(near, far, 1.4 - Math.abs(ahead) * 2));
        });
    }

    function changeSky(next) {
        theme = next;
        stage.dataset.theme = next;
        stage.querySelectorAll("[data-sky]").forEach((sky) => {
            gsap.to(sky, { opacity: sky.dataset.sky === next ? 1 : 0, duration: 0.7, ease: "none", overwrite: true });
        });
    }

    // ---------- The scroll is the camera ----------

    stops.forEach((stop) => { if (stop.kind === "words") stop.lookAt = 0.05; });
    window.site.journey({
        track: flight,
        stops,
        scroll: SCROLL,
        view,
        draw,
        extend(story, stop, look) {
            if (stop.kind === "words") story.fromTo(view, { words: 0 }, { words: 1, duration: look + 0.35, ease: "none" }, "<-0.2");
        },
    });

    // ---------- First load: the title comes from far away ----------

    if (window.scrollY < 10) {
        gsap.from(world, { z: -1800, opacity: 0, duration: 1.8, ease: "expo.out", clearProps: "opacity" });
    }

    // ---------- The space turns a little with the mouse ----------

    const turnY = gsap.quickTo(world, "rotationY", { duration: 1 });
    const turnX = gsap.quickTo(world, "rotationX", { duration: 1 });
    stage.addEventListener("pointermove", (event) => {
        if (event.pointerType !== "mouse") return;
        turnY((event.clientX / width - 0.5) * 7);
        turnX((0.5 - event.clientY / height) * 5);
    });
})();
