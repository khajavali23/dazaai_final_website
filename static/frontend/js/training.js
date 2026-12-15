// Training page. The scroll climbs a tower, from the night up to the sunrise.
(() => {
    const { canAnimate } = window.site;
    if (!canAnimate()) return;

    const stage = document.getElementById("climb-stage");
    const tower = document.getElementById("tower");
    const turning = document.getElementById("tower-turn");
    const sun = document.getElementById("sun");
    const heavens = [...document.querySelectorAll("[data-heaven]")];
    document.documentElement.classList.add("can-climb"); // see training.css

    const ANGLE = 130; // how far the tower turns from one floor to the next
    const TILE = 0.827; // height of tower.webp for a width of 1
    const SCROLL = {
        title: [0, 0.2],
        service: [0.55, 0.4],
        course: [0.42, 0.26],
        steps: [0.55, 0.9],
        top: [0.8, 0.35],
    };

    const stops = [...document.querySelectorAll("[data-stop]")].map((element, index) => ({
        element,
        index,
        kind: element.dataset.stop,
        text: element.querySelector("[data-text]"),
        room: element.querySelector("[data-room]"),
        light: element.querySelector("[data-light]"),
        rows: [...element.querySelectorAll("[data-row]")],
        isShown: null,
    }));
    const last = stops.length - 1;
    const dawn = Math.round(last / 2) + 0.5; // the morning starts between two floors
    const lifts = [...document.querySelectorAll("[data-lift]")].map((element) => ({
        element,
        kind: element.dataset.lift,
        links: [...element.querySelectorAll("a")],
        stops: stops.filter((stop) => stop.kind === element.dataset.lift),
    }));
    const { clamp } = gsap.utils;
    const view = { camera: 0, steps: 0, intro: 0 };

    // ---------- Stars and clouds ----------

    const stars = document.getElementById("stars");
    for (let index = 0; index < 70; index += 1) {
        const star = document.createElement("i");
        const size = 1.5 + (index % 4) * 0.8;
        star.style.cssText = `left:${(index * 61.8) % 100}%;top:${(index * 38.2) % 118}%;width:${size}px;height:${size}px;opacity:${0.35 + (index % 5) * 0.15}`;
        stars.append(star);
    }

    const picture = getComputedStyle(turning).backgroundImage.replace("tower.webp", "sky-cloud.webp").slice(5, -2);
    // [left in % of the screen, width in % of the screen, floor (0 to 1 of the climb), speed]
    const clouds = [[82, 30, 0.3, 1.5], [74, 34, 0.45, 1.8], [60, 20, 0.58, 1.3], [-12, 40, 0.64, 1.9], [80, 36, 0.72, 1.5], [22, 24, 0.8, 1.7], [70, 26, 0.88, 1.4], [-6, 32, 0.97, 1.2]].map(([left, size, floor, speed]) => {
        const element = new Image();
        element.src = picture;
        element.alt = "";
        element.style.width = `${size}vw`;
        document.getElementById("clouds").append(element);
        return { element, left, floor, speed };
    });

    // ---------- Draw one moment of the climb ----------

    let isDay = false;

    function draw() {
        const camera = view.camera + view.intro;
        const width = window.innerWidth;
        const { height } = stage.getBoundingClientRect();
        const floor = height * 1.02; // from one floor to the next
        const part = camera / last; // 0 = ground, 1 = top

        // The room of a floor goes around the tower while it comes down to you.
        stops.forEach((stop) => {
            const ahead = stop.index - camera; // 1 = one floor above, 0 = here
            const isShown = Math.abs(ahead) < 1.15;
            if (isShown !== stop.isShown) {
                stop.isShown = isShown;
                stop.element.style.opacity = isShown ? 1 : 0;
            }
            stop.element.classList.toggle("is-here", Math.abs(ahead) < 0.25);
            if (!isShown) return;

            const near = clamp(0, 1, 1.5 - Math.abs(ahead) * 4);
            if (stop.room) {
                const isTop = stop.kind === "top";
                const angle = isTop ? 0 : (ahead * ANGLE * Math.PI) / 180;
                const depth = Math.cos(angle); // 1 = in front, -1 = behind the tower
                const x = Math.sin(angle) * Math.min(width * 0.24, height * 0.5);
                stop.element.classList.toggle("is-behind", depth < 0);
                stop.room.style.transform = `translate3d(${x}px, ${-ahead * floor}px, 0) scale(${0.76 + depth * 0.24})`;
                if (stop.light) stop.light.style.opacity = clamp(0, 1, 1.35 - Math.abs(ahead) * 3);
            }
            stop.text.style.opacity = near;
            stop.text.style.transform = `translate3d(0, ${-ahead * height * (width > height ? 0.55 : 0.3)}px, 0)`;
            stop.rows.forEach((row, index) => {
                // The stairs light up one by one.
                const shown = clamp(0, 1, (view.steps * (stop.rows.length + 0.6) - index) * 1.6);
                row.style.opacity = shown;
                row.style.transform = `translate3d(0, ${(1 - shown) * 46}px, 0)`;
            });
        });

        // The tower. Its picture is a spiral, so moving it down looks like climbing
        // and turning together. Its upper end is the floor with the prize.
        const size = tower.offsetWidth;
        const tile = size * TILE;
        const roof = tower.offsetParent && stops[last].room ? stops[last].room.offsetTop + stops[last].room.offsetHeight * 0.72 : -floor;
        const end = Math.max(0, roof - (last - camera) * floor);
        const moved = camera * (floor + (ANGLE / 360) * tile);
        tower.style.transform = `translate3d(0, ${end}px, 0)`;
        turning.style.transform = `translate3d(0, ${-end - tile + (((moved % tile) + tile) % tile)}px, 0)`;

        // The sky: night, evening, dawn, sunrise. Dawn comes fast, between two floors,
        // because the words change from light to dark at the same moment.
        const sky = part * (heavens.length - 1) * 1.08;
        heavens.forEach((heaven, index) => { heaven.style.opacity = [1, sky, (camera - dawn) * 3 + 0.5, sky - 2][index]; });
        stars.style.opacity = clamp(0, 1, 1.5 - sky * 1.1);
        stars.style.transform = `translate3d(0, ${(part - 0.5) * height * 0.16}px, 0)`;
        const rise = clamp(0, 1, (part - 0.8) / 0.2);
        sun.style.opacity = rise;
        sun.style.transform = `translate3d(0, ${(1 - rise) * height * 0.7}px, 0) scale(${0.75 + rise * 0.25})`;
        const day = camera > dawn;
        if (day !== isDay) {
            isDay = day;
            stage.classList.toggle("is-day", day);
        }
        clouds.forEach(({ element, left, floor: place, speed }) => {
            const y = height * 0.4 + (part - place) * last * floor * speed * 0.5;
            const isSeen = y > -height * 0.6 && y < height * 1.1;
            element.style.opacity = isSeen ? 0.94 : 0;
            if (isSeen) element.style.transform = `translate3d(${(left / 100) * width}px, ${y}px, 0)`;
        });

        const now = stops[clamp(0, last, Math.round(camera + 0.1))];
        lifts.forEach((lift) => {
            lift.element.classList.toggle("is-on", lift.kind === now.kind);
            lift.links.forEach((link, index) => link.classList.toggle("is-now", lift.stops[index] === now));
        });
    }

    stops.forEach((stop) => { if (stop.kind === "steps") stop.lookAt = 0.9; });
    window.site.journey({
        track: document.getElementById("climb"),
        stops,
        scroll: SCROLL,
        view,
        draw,
        extend(story, stop, look) {
            if (stop.kind === "steps") story.fromTo(view, { steps: 0 }, { steps: 1, duration: look + 0.1, ease: "none" }, "<-0.15");
        },
    });

    // ---------- First load: the tower comes up from the ground ----------

    if (window.scrollY < 10 && !location.hash) {
        gsap.from(tower.parentElement.querySelector(".level-title h1"), { y: 90, opacity: 0, duration: 1.4, ease: "expo.out", delay: 0.2 });
        gsap.from(view, { intro: -0.9, duration: 1.9, ease: "expo.out", onUpdate: draw });
    }
})();
