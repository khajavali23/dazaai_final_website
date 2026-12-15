// Services page. One screen of thousands of tiles becomes a website, a shop, an app
// and a film. screens.js draws the pictures, tiles.js draws the 3D.
(() => {
    const { canAnimate, screens } = window.site;
    const root = document.documentElement;
    const living = document.getElementById("living");
    const stage = document.getElementById("living-stage");
    const canvas = document.getElementById("tiles");
    const sections = [...stage.querySelectorAll("[data-screen]")];

    const isSmall = Math.min(window.innerWidth, window.innerHeight) < 700;
    const FINE = isSmall ? 1 : 2; // 1 = 1536 tiles, 2 = 6144 tiles
    const COUNT = 1536 * FINE * FINE;
    const SIZE = isSmall ? 1024 : 1536; // pixels of each picture
    const GRID = { website: [48, 32], shop: [48, 32], phone: [24, 64], film: [64, 24] };
    const EYE = 14; // distance of the camera
    const TALL = 10; // how much the camera sees, from top to bottom
    const FLIP = 0;
    const STORM = 1;
    const TURN = 2;

    const services = sections.map((element) => ({
        kind: element.dataset.screen,
        photo: element.dataset.photo,
        info: { line: element.dataset.line, name: element.querySelector("h2").textContent, site: living.dataset.site, photo: null },
        painted: null,
    }));

    const ready = Promise.all([
        document.fonts.load("500 40px Jost").catch(() => {}),
        ...services.filter((service) => service.photo).map((service) => {
            const image = new Image();
            image.src = service.photo;
            return image.decode().then(() => { service.info.photo = image; }, () => {});
        }),
    ]);

    function showStills() {
        ready.then(() => sections.forEach((section, index) => {
            section.querySelector(".still")?.remove();
            section.append(screens.still(services[index].kind, services[index].info));
        }));
    }
    if (!canAnimate()) {
        showStills();
        return;
    }

    // ---------- Shapes: where every tile is ----------

    function makeShape(give) {
        const data = new Float32Array(COUNT * 12);
        for (let index = 0; index < COUNT; index += 1) data.set(give(index), index * 12);
        return data;
    }
    const foil = [0, -1, 0.5, 0.5, 1, 1];

    const sheet = makeShape((index) => {
        const [columns, rows] = [48 * FINE, 32 * FINE];
        const [x, y] = [index % columns, Math.floor(index / columns)];
        return [((x + 0.5) / columns - 0.5) * 2.6, 0.5 - (y + 0.5) / rows, 0, 0, (2.6 / columns) * 0.9, 0.9 / rows, 0, -1, (x + 0.5) / columns, (y + 0.5) / rows, 1, 1];
    });

    function screenShape(kind, picture) {
        const [columns, rows] = GRID[kind].map((value) => value * FINE);
        const ratio = screens.ratio(kind);
        return makeShape((index) => {
            let x = index % columns;
            let y = Math.floor(index / columns);
            // The film keeps the order of the phone, so the phone can turn and become it.
            if (kind === "film") [x, y] = [Math.floor(index / rows), rows - 1 - (index % rows)];
            const [u, v] = [(x + 0.5) / columns, (y + 0.5) / rows];
            const bend = kind === "film" ? u * 2 - 1 : 0; // like the big screen of a cinema
            return [(u - 0.5) * ratio, 0.5 - v, bend * bend * 0.14, -bend * 0.24, (ratio / columns) * (1.004 + bend * bend * 0.034), 1.003 / rows, 0, picture, u, v, 1 / columns, 1 / rows];
        });
    }

    // All the screens together. [x, y, z, turn, width, height] of the place for each one.
    const FOUR = [[-0.62, -0.1, 0, 0.38, 1.05, 0.66], [0.62, -0.1, 0, -0.38, 1.05, 0.66], [0, -0.3, 0.5, 0, 0.5, 0.82], [0, 0.5, -0.5, 0, 1.9, 0.74]];
    function familyShape() {
        const total = services.length;
        const each = Math.floor(COUNT / total);
        const across = Math.ceil(Math.sqrt(total));
        const down = Math.ceil(total / across);
        const homes = services.map((service, index) => {
            const turn = across > 1 ? 1 - (2 * (index % across)) / (across - 1) : 0;
            const home = total === 4 ? FOUR[index] : [-turn * across * 0.52, ((down - 1) / 2 - Math.floor(index / across)) * 0.85, Math.abs(turn) * 0.2, turn * 0.4, 1, 0.75];
            const ratio = screens.ratio(service.kind);
            const height = Math.min(home[5], home[4] / ratio);
            const columns = Math.max(1, Math.floor(Math.sqrt(each * ratio)));
            return { home, ratio, height, columns, rows: Math.floor(each / columns) };
        });
        return makeShape((index) => {
            const owner = index % total;
            const place = Math.floor(index / total);
            const { home: [mx, my, mz, turn], ratio, height, columns, rows } = homes[owner];
            if (place >= columns * rows) return [mx, my, mz, 0, 0, 0, 0, owner, 0.5, 0.5, 0, 0];
            const [u, v] = [((place % columns) + 0.5) / columns, (Math.floor(place / columns) + 0.5) / rows];
            const x = (u - 0.5) * ratio * height;
            return [mx + x * Math.cos(turn), my + (0.5 - v) * height, mz - x * Math.sin(turn), turn, ((ratio * height) / columns) * 1.004, (height / rows) * 1.004, 0, owner, u, v, 1 / columns, 1 / rows];
        });
    }

    // A long tunnel of gold that flies past you.
    const tunnel = makeShape((index) => {
        const angle = index * 2.39996;
        const size = 0.1 + ((index * 0.618) % 1) * 0.2;
        const far = ((index * 0.7548) % 1) * 46 - 32;
        const radius = 1 + ((index * 0.5698) % 1) ** 2 * 0.7;
        return [Math.cos(angle) * radius, Math.sin(angle) * radius, far, 0, size / (isSmall ? 3.2 : 5), size / (isSmall ? 2.2 : 3.4), ...foil];
    });

    const shapes = [sheet, ...services.map((service, index) => screenShape(service.kind, index)), services.length ? familyShape() : sheet, tunnel];
    const FAMILY = services.length + 1;
    const END = services.length + 2;

    const brush = document.createElement("canvas");
    brush.width = SIZE;
    brush.height = SIZE;
    let engine = null;
    function start() {
        engine = window.site.tiles(canvas, { count: COUNT, pictures: services.length, size: SIZE, shapes });
        services.forEach((service) => { service.painted = null; });
        return engine;
    }
    try {
        start();
    } catch (error) {
        console.error(error);
    }
    if (!engine) { // this browser has no WebGL 2
        showStills();
        return;
    }
    let isLost = false;
    canvas.addEventListener("webglcontextlost", (event) => { event.preventDefault(); isLost = true; });
    canvas.addEventListener("webglcontextrestored", () => { start(); isLost = false; });
    root.classList.add("can-live"); // see services.css

    // ---------- The story ----------

    const { clamp } = gsap.utils;
    const view = { camera: 0, rows: 0, scatter: 0 };
    let serviceIndex = 0;
    const stops = [...stage.querySelectorAll("[data-stop]")].map((element, index) => {
        const kind = element.dataset.stop;
        const stop = { element, index, kind, text: element.querySelector("[data-text]"), rows: [...element.querySelectorAll("[data-row]")], service: -1, mood: kind };
        if (kind === "service") {
            stop.service = serviceIndex;
            stop.mood = services[serviceIndex].kind;
            serviceIndex += 1;
            view[`build${stop.service}`] = 0;
        }
        if (kind === "steps") stop.mood = "website";
        return stop;
    });
    const last = stops.length - 1;
    const moods = [...stage.querySelectorAll("[data-mood]")];

    function modeBetween(from, to) {
        if (from.service < 0 || to.service < 0) return STORM;
        const [a, b] = [services[from.service].kind, services[to.service].kind];
        if (a === "phone" && b === "film") return TURN;
        return String(GRID[a]) === String(GRID[b]) ? FLIP : STORM;
    }

    // ---------- Small 3D math ----------

    function makeMatrix(x, y, z, turnX, turnY, turnZ, size) {
        const [a, b] = [Math.cos(turnX), Math.sin(turnX)];
        const [c, d] = [Math.cos(turnY), Math.sin(turnY)];
        const [e, f] = [Math.cos(turnZ), Math.sin(turnZ)];
        return new Float32Array([
            c * e * size, (a * f + b * d * e) * size, (b * f - a * d * e) * size, 0,
            -c * f * size, (a * e - b * d * f) * size, (b * e + a * d * f) * size, 0,
            d * size, -b * c * size, a * c * size, 0,
            x, y, z, 1,
        ]);
    }
    function makeView(aspect) {
        const [near, far] = [0.4, 60];
        const zoom = EYE / (TALL / 2);
        const flat = (far + near) / (near - far);
        return new Float32Array([zoom / aspect, 0, 0, 0, 0, zoom, 0, 0, 0, 0, flat, -1, 0, 0, -EYE * flat + (2 * far * near) / (near - far), EYE]);
    }

    let wide = 1;
    let lens = makeView(1);
    function resize() {
        const { width, height } = stage.getBoundingClientRect();
        const dots = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = Math.round(width * dots);
        canvas.height = Math.round(height * dots);
        wide = width / height;
        lens = makeView(wide);
    }
    resize();
    new ResizeObserver(resize).observe(stage);

    const mouse = { x: 0, y: 0, power: 0, toX: 0, toY: 0, toPower: 0 };
    stage.addEventListener("pointermove", (event) => {
        if (event.pointerType === "touch") return;
        const box = stage.getBoundingClientRect();
        mouse.toX = ((event.clientX - box.left) / box.width) * 2 - 1;
        mouse.toY = 1 - ((event.clientY - box.top) / box.height) * 2;
        mouse.toPower = 1;
    });
    stage.addEventListener("pointerleave", () => { mouse.toPower = 0; });

    // Where a shape stands, how big it is, and how it turns.
    function pose(stop, time) {
        const across = TALL * wide;
        const isNarrow = wide < 1 || stage.offsetWidth <= 800;
        const swayX = Math.sin(time * 0.5) * 0.03 - mouse.y * mouse.power * 0.08;
        const swayY = Math.sin(time * 0.37) * 0.05 + mouse.x * mouse.power * 0.14;
        const place = (x, y, turnX, turnY, turnZ, size) => makeMatrix(x, y, 0, turnX + swayX, turnY + swayY, turnZ, size);
        if (stop.service >= 0) {
            const { kind } = services[stop.service];
            const ratio = screens.ratio(kind);
            const part = view[`build${stop.service}`];
            const result = { shape: stop.service + 1, ratio, lifts: screens.lifts(kind, part) };
            if (kind === "film") {
                const size = isNarrow ? (across * 0.98) / ratio : Math.min((across * 0.97) / ratio, 9);
                result.matrix = place(0, isNarrow ? 2 : 0.1, 0, 0, 0, size * (0.94 + part * 0.06));
            } else if (kind === "phone") {
                const size = isNarrow ? 5.4 : 8;
                result.matrix = place(isNarrow ? 0.45 - part * 0.3 : across * 0.19, isNarrow ? 1.7 : 0, 0.16, isNarrow ? -0.6 + part * 0.35 : -0.95 + part * 0.6, 0.06 - part * 0.06, size);
            } else {
                const size = Math.min((across * (isNarrow ? 0.86 : 0.5)) / ratio, 7.4);
                result.matrix = place(isNarrow ? 0 : across * 0.185, isNarrow ? 2 : 0, 0.1, -0.55 + part * 0.32, 0, size);
            }
            return result;
        }
        if (stop.kind === "steps" && services.length) {
            const size = isNarrow ? (across * 0.92) / 2.3 : Math.min((across * 0.5) / 2.3, 6);
            return { shape: FAMILY, matrix: place(isNarrow ? 0 : across * 0.19, isNarrow ? 2.1 : -0.2, 0.06, 0.35 - view.rows * 0.42, 0, size) };
        }
        if (stop.kind === "end") {
            const size = Math.max(3.4, Math.min(across * 0.42, 6.6));
            const matrix = makeMatrix(0, 0, 0, swayX * 0.6, swayY * 0.6, time * 0.06, size);
            for (let index = 8; index < 11; index += 1) matrix[index] /= size; // long, not bigger
            return { shape: END, matrix, tunnel: 1 };
        }
        // The silk of the opening. It lies under the title and goes to the horizon.
        const size = Math.max(across * 0.5, 6.4);
        return { shape: 0, matrix: makeMatrix(0, -3.1, -0.5, -0.95 + swayX, swayY * 0.5, 0.03, size), silk: 1 };
    }

    // ---------- Draw one moment ----------

    function paint(service, index, part, time) {
        const isFilm = service.kind === "film";
        // A film has 24 pictures in a second. The others change only when you scroll.
        const moment = `${Math.round(part * 400)}:${isFilm ? Math.round(time * 24) : 0}`;
        if (service.painted === moment) return;
        service.painted = moment;
        screens.paint(brush, service.kind, part, service.info, time);
        engine.setPicture(index, brush);
    }

    let isReady = false;
    let isSeen = true;
    new IntersectionObserver(([entry]) => { isSeen = entry.isIntersecting; }).observe(stage);

    function where() {
        const from = stops[clamp(0, Math.max(0, last - 1), Math.floor(view.camera))];
        const to = stops[Math.min(last, from.index + 1)];
        // The camera rests for 0.045 around each stop. See journey.js.
        return { from, to, part: clamp(0, 1, (view.camera - from.index - 0.045) / 0.91) };
    }

    // The words and the colors of the room.
    function draw() {
        const height = stage.offsetHeight;
        stops.forEach((stop) => {
            const ahead = stop.index - view.camera;
            const near = clamp(0, 1, 1.3 - Math.abs(ahead) * 4.6);
            stop.element.classList.toggle("is-here", near > 0.6);
            stop.text.style.opacity = near;
            stop.text.style.transform = `translate3d(0, ${ahead * height * 0.4}px, 0)`;
            stop.rows.forEach((row, index) => {
                const shown = clamp(0, 1, (view.rows * (stop.rows.length + 0.4) - index) * 1.6);
                row.style.opacity = shown;
                row.style.transform = `translate3d(${(1 - shown) * -70}px, 0, 0)`;
            });
        });
        const { from, to, part } = where();
        // The new room comes over the old one.
        moods.forEach((mood) => {
            const { mood: name } = mood.dataset;
            mood.style.opacity = name === from.mood && name === to.mood ? 1 : name === from.mood ? 1 - part : name === to.mood ? part : 0;
        });
    }

    function frame(time) {
        if (!isSeen || !isReady || isLost || document.hidden) return;
        mouse.x += (mouse.toX - mouse.x) * 0.08;
        mouse.y += (mouse.toY - mouse.y) * 0.08;
        mouse.power += (mouse.toPower - mouse.power) * 0.06;

        const { from, to, part } = where();
        const isFamily = from.kind === "steps" || to.kind === "steps";
        services.forEach((service, index) => {
            const isNear = from.service === index || to.service === index;
            if (isNear) paint(service, index, view[`build${index}`], time);
            // All together: every screen is finished.
            else if (isFamily) paint(service, index, 1, service.kind === "film" ? 8 : 0);
        });
        engine.draw({
            a: pose(from, time),
            b: pose(to, time),
            part,
            mode: modeBetween(from, to),
            time,
            scatter: view.scatter,
            pointer: [(mouse.x * TALL * wide) / 2, (mouse.y * TALL) / 2, mouse.power * (from.mood === "film" ? 0.5 : 1)],
            view: lens,
            eye: EYE,
        });
    }

    window.site.journey({
        track: living,
        stops,
        scroll: { title: [0, 0.2], service: [1.15, 1.25], steps: [1.3, 1.1], end: [1.1, 0.5] },
        view,
        draw,
        extend(story, stop, look) {
            if (stop.service >= 0) story.fromTo(view, { [`build${stop.service}`]: 0 }, { [`build${stop.service}`]: 1, duration: look + 0.15, ease: "none" }, "<-0.3");
            if (stop.kind === "steps") story.fromTo(view, { rows: 0 }, { rows: 1, duration: look, ease: "none" }, "<-0.2");
        },
    });

    ready.then(() => {
        isReady = true;
        gsap.ticker.add(frame);
        if (window.scrollY > 10 || location.hash) return;
        gsap.from(stops[0].text.firstElementChild, { y: 90, opacity: 0, duration: 1.4, ease: "expo.out", delay: 0.5 });
        gsap.fromTo(view, { scatter: 1 }, { scatter: 0, duration: 2.6, ease: "power2.out" });
    });
})();
