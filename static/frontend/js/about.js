// About page. A pop-up book tells the story: the scroll turns the pages.
// paper-art.js draws the pictures, paper.js draws the 3D.
(() => {
    const { canAnimate, paperArt } = window.site;
    const story = document.getElementById("story");
    const stage = document.getElementById("story-stage");
    const canvas = document.getElementById("book");
    const chapters = [...stage.querySelectorAll("[data-art]")].map((element) => ({
        element,
        art: element.dataset.art,
        // The names of the departments, or the numbers
        values: [...element.querySelectorAll("[data-house], [data-value]")].map((item) => item.dataset.house || item.dataset.value),
    }));
    const fonts = document.fonts.load("500 40px Jost").catch(() => {});
    const showStills = () => fonts.then(() => chapters.forEach(({ element, art, values }) => element.append(paperArt.still(art, values))));

    if (!canAnimate()) {
        showStills();
        return;
    }
    let engine = null;
    try { engine = window.site.paper(canvas); } catch (error) { console.error(error); }
    if (!engine) { // this browser has no WebGL 2
        showStills();
        return;
    }
    document.documentElement.classList.add("can-read"); // see about.css

    const { clamp, interpolate, splitColor } = gsap.utils;
    const ease = gsap.parseEase("sine.inOut");
    const [PAGE, DEEP] = [3.1, 4.2]; // size of one page
    const [LEAF, COVER, BASE] = [0.02, 0.08, 0.1]; // thickness of a page, of the cover, height of the last page
    const ART = window.innerWidth < 800 ? 150 : 230; // pixels for one unit

    // ---------- Stops ----------

    const view = { camera: 0, arrive: 1 };
    const stops = [...stage.querySelectorAll("[data-stop]")].map((element, index) => ({ element, index, kind: element.dataset.stop, text: element.querySelector("[data-text]"), rows: [...element.querySelectorAll("[data-row]")] }));
    const last = stops.length - 1;
    const total = chapters.length; // chapter n is at stop n + 1

    // ---------- Small 3D math ----------

    const multiply = (a, b) => {
        const out = new Float32Array(16);
        for (let column = 0; column < 4; column += 1) for (let row = 0; row < 4; row += 1) for (let k = 0; k < 4; k += 1) out[column * 4 + row] += a[k * 4 + row] * b[column * 4 + k];
        return out;
    };
    const chain = (...all) => all.reduce(multiply);
    const move = (x, y, z) => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]);
    const grow = (x, y, z) => new Float32Array([x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0, 0, 0, 0, 1]);
    const turnX = (a) => { const [c, s] = [Math.cos(a), Math.sin(a)]; return new Float32Array([1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]); };
    const turnY = (a) => { const [c, s] = [Math.cos(a), Math.sin(a)]; return new Float32Array([c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]); };
    const turnZ = (a) => { const [c, s] = [Math.cos(a), Math.sin(a)]; return new Float32Array([c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); };
    const unit = (v) => { const size = Math.hypot(...v); return v.map((n) => n / size); };
    const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    function lookAt(eye, target) {
        const z = unit(eye.map((n, index) => n - target[index]));
        const x = unit(cross([0, 1, 0], z));
        const y = cross(z, x);
        return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1]);
    }
    const LENS = Math.tan((30 * Math.PI) / 360);
    // shiftX, shiftY: where the book is on the screen, so there is room for the words
    function lens(aspect, shiftX, shiftY) {
        const [near, far] = [1, 80];
        return new Float32Array([1 / (LENS * aspect), 0, 0, 0, 0, 1 / LENS, 0, 0, -shiftX, -shiftY, (far + near) / (near - far), -1, 0, 0, (2 * far * near) / (near - far), 0]);
    }
    const sunAt = unit([-0.6, 1, 0.78]);
    const lamp = (() => {
        const size = 7.5;
        const box = new Float32Array([1 / size, 0, 0, 0, 0, 1 / size, 0, 0, 0, 0, -2 / 34, 0, 0, 0, -1, 1]);
        return multiply(box, lookAt(sunAt.map((n, index) => n * 16 + [0, 1, 0][index]), [0, 1, 0]));
    })();

    // ---------- Make the book ----------

    let pages = [];
    let cover = null;
    let lining = null;
    function makeBook() {
        cover = engine.makePicture(paperArt.cover(story.dataset.site, PAGE, DEEP, ART * 1.3));
        pages = chapters.map(({ art, values }, index) => {
            const scene = paperArt.scene(art, values);
            return {
                sky: splitColor(scene.sky).map((n) => n / 255),
                ground: engine.makePicture(paperArt.print(scene, PAGE * 2, DEEP, ART)),
                pieces: scene.pieces.map((piece, number) => {
                    const { canvas: art2, w, h } = paperArt.cut(piece, ART);
                    return { ...piece, w, h, picture: engine.makePicture(art2), wait: number / scene.pieces.length, stand: 0, speed: 0, id: index * 20 + number };
                }),
            };
        });
        const plain = document.createElement("canvas");
        plain.width = plain.height = 4;
        const paint = plain.getContext("2d");
        paint.fillStyle = "#f6dfbe";
        paint.fillRect(0, 0, 4, 4);
        lining = engine.makePicture(plain);
    }

    const NIGHT = [0.29, 0.085, 0.185]; // the first and the last moment
    function skyNow() {
        const at = clamp(0, last, view.camera);
        const from = Math.floor(at);
        const color = (stop) => (stop >= 1 && stop <= total ? pages[stop - 1].sky : NIGHT);
        return color(from).map((n, index) => interpolate(n, color(Math.min(last, from + 1))[index], ease(at - from)));
    }

    // How far page n is turned: 0 = right, 1 = left. Page 0 is the cover.
    function turned(index) {
        const part = clamp(0, 1, (view.camera - index - 0.045) / 0.91);
        return index === 0 ? clamp(0, 1, (part - 0.38) / 0.6) : clamp(0, 1, (part - 0.1) / 0.68);
    }

    // ---------- Draw one moment ----------

    const mouse = { x: 0, y: 0, toX: 0, toY: 0 };
    let aspect = 1;
    let isNarrow = false;
    let before = 0;

    function drawBook(time) {
        const passed = Math.min(0.033, time - before);
        before = time;
        mouse.x += (mouse.toX - mouse.x) * 0.05;
        mouse.y += (mouse.toY - mouse.y) * 0.05;
        const things = [];
        const turns = Array.from({ length: total }, (_, index) => ease(turned(index)));
        // Only pages that lie still belong to the two piles. A page in the air does not.
        const done = turns.filter((turn) => turn === 1).length;
        const waiting = turns.filter((turn) => turn === 0).length;
        const ending = total ? clamp(0, 1, view.camera - total - 0.1) : view.camera;

        // At first the book stands in the air and shows its cover. Then it lies down.
        const lie = ease(clamp(0, 1, (view.camera - 0.045) / 0.42));
        const open = turns[0] || 0;
        const book = chain(
            move(0, (1 - lie) * 2.15 + Math.sin(time * 1.1) * 0.06 * (1 - lie) + view.arrive * 5, (1 - lie) * 0.6),
            turnY((1 - lie) * (-0.34 + Math.sin(time * 0.7) * 0.07 + mouse.x * 0.2) - view.arrive * 2.6),
            turnX((1 - lie) * (1.12 + mouse.y * 0.08)),
            move((-PAGE / 2) * (1 - open), 0, 0),
        );
        const put = (local, thing) => things.push({ ...thing, world: multiply(book, local) });

        things.push({ shape: "floor", world: move(0, -0.02, 0) });
        // Back cover, and all the pages that wait on the right
        put(chain(move((PAGE + 0.08) / 2, COVER / 2, 0), grow(PAGE + 0.08, COVER, DEEP + 0.16)), { shape: "box", look: "plain", color: [0.42, 0.14, 0.28] });
        const right = BASE + LEAF * Math.min(Math.max(0, total - 1), waiting);
        put(chain(move(PAGE / 2, (COVER + right) / 2 - 0.004, 0), grow(PAGE - 0.02, right - COVER, DEEP - 0.02)), { shape: "box", look: "edges" });
        if (total) put(move(0, BASE, 0), { shape: "page", size: [PAGE, DEEP, 0], front: pages[total - 1].ground, back: lining });
        // The pages that are done, on the left
        if (done > 1) put(chain(move(-PAGE / 2, COVER + (LEAF * (done - 1)) / 2 - 0.003, 0), grow(PAGE - 0.02, LEAF * (done - 1), DEEP - 0.02)), { shape: "box", look: "edges" });

        turns.forEach((turn, index) => {
            const high = interpolate(BASE + LEAF * (total - index), COVER + LEAF * index + 0.002, turn);
            if (index === 0) {
                // The cover is a hard board.
                put(chain(move(0, interpolate(high + COVER / 2, COVER / 2, turn), 0), turnZ(turn * Math.PI), move((PAGE + 0.08) / 2, 0, 0), grow(PAGE + 0.08, COVER, DEEP + 0.16)), { shape: "box", look: "cover", color: [0.42, 0.14, 0.28], front: cover, back: pages[0].ground });
                return;
            }
            // Only the pages that a person can see
            const isTop = turn > 0 && turn < 1;
            const isNext = turn === 0 && (index === 1 || turns[index - 1] > 0);
            const isPast = turn === 1 && (index === total - 1 || turns[index + 1] < 1);
            if (!isTop && !isNext && !isPast) return;
            put(move(0, high, 0), { shape: "page", size: [PAGE, DEEP, turn * Math.PI], bend: 1.5, front: pages[index - 1].ground, back: pages[index].ground });
        });

        // The paper world of each chapter stands up like a spring.
        pages.forEach((page, index) => {
            const ahead = view.camera - (index + 1);
            const base = Math.max(COVER + LEAF * index, BASE + LEAF * (total - index - 1));
            page.pieces.forEach((piece) => {
                const isUp = ahead > -0.3 + piece.wait * 0.2 && ahead < 0.2 - piece.wait * 0.08;
                // up = soft and springy, down = fast
                piece.speed += ((isUp ? 1 : 0) - piece.stand) * (isUp ? 95 : 190) * passed;
                piece.speed *= Math.exp(-(isUp ? 7.5 : 24) * passed);
                piece.stand += piece.speed * passed;
                if (!isUp && piece.stand < 0.02) { piece.stand = 0; piece.speed = 0; return; }
                const wind = Math.sin(time * 1.4 + piece.id) * 0.018;
                const lean = (1 - piece.stand) * (Math.PI / 2) + wind - mouse.y * 0.02;
                const local = chain(move(piece.x, base - 0.005, piece.z), turnY((piece.turn || 0) + mouse.x * 0.03), turnX(-lean));
                for (let layer = 2; layer >= 0; layer -= 1) { // three sheets, so the paper is thick
                    put(chain(local, move(0, 0, layer * -0.014), grow(piece.w, piece.h, 1)), { shape: "paper", front: piece.picture, look: layer ? "plain" : "picture", color: [0.9, 0.79, 0.66], base: base + (book[13] || 0) });
                }
            });
        });
        if (ending > 0) things.push({ shape: "bird", world: move(0, 0.15, 0), count: isNarrow ? 60 : 130 });

        // The camera goes slowly around the book. At the end it looks up at the birds.
        const around = Math.sin(view.camera * 1.7) * 0.2 * lie + mouse.x * 0.13;
        const high = interpolate(0.2, 0.5, lie) - mouse.y * 0.05 - ending * 0.2;
        const need = isNarrow ? Math.max(6.9 / (2 * LENS * aspect), 16) : Math.max(6.7 / 0.62 / (2 * LENS * aspect), 5.4 / 0.74 / (2 * LENS));
        const far = need * interpolate(isNarrow ? 0.78 : 0.86, 1, lie) * (1 + ending * 0.12);
        const target = [0, interpolate(2.15, 0.72, lie) + ending * 2.3, 0];
        const eye = [target[0] + Math.sin(around) * Math.cos(high) * far, target[1] + Math.sin(high) * far, Math.cos(around) * Math.cos(high) * far];
        const side = isNarrow ? 0 : interpolate(0.36, 0, ease(ending));
        const up = isNarrow ? interpolate(0.4, 0, ease(ending)) : 0;

        engine.draw({ things, camera: multiply(lens(aspect, side, up), lookAt(eye, target)), lamp, eye, sunAt, sky: skyNow(), time, flock: ending });
    }

    // ---------- Words ----------

    function draw() {
        const height = stage.offsetHeight;
        stops.forEach((stop) => {
            const ahead = stop.index - view.camera;
            const near = clamp(0, 1, 1.3 - Math.abs(ahead) * 4.6);
            stop.element.classList.toggle("is-here", near > 0.6);
            stop.text.style.opacity = near;
            stop.text.style.transform = `translate3d(0, ${ahead * height * 0.35}px, 0)`;
            stop.rows.forEach((row, index) => {
                const shown = clamp(0, 1, (view.camera - stop.index + 0.26 - index * 0.045) * 9);
                row.style.opacity = shown;
                row.style.transform = `translate3d(${(1 - shown) * -50}px, 0, 0)`;
            });
        });
        // Dark words on light paper, light words on dark paper.
        if (pages.length) {
            const [r, g, b] = skyNow();
            stage.classList.toggle("is-light", r * 0.3 + g * 0.59 + b * 0.11 > 0.5);
        }
    }

    function resize() {
        const dots = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = Math.round(stage.offsetWidth * dots);
        canvas.height = Math.round(stage.offsetHeight * dots);
        aspect = canvas.width / canvas.height;
        isNarrow = aspect < 1 || stage.offsetWidth <= 800;
    }
    resize();
    new ResizeObserver(resize).observe(stage);
    stage.addEventListener("pointermove", (event) => {
        if (event.pointerType === "touch") return;
        mouse.toX = (event.clientX / stage.offsetWidth) * 2 - 1;
        mouse.toY = (event.clientY / stage.offsetHeight) * 2 - 1;
    });
    stage.addEventListener("pointerleave", () => { mouse.toX = 0; mouse.toY = 0; });

    let isSeen = true;
    let isLost = false;
    new IntersectionObserver(([entry]) => { isSeen = entry.isIntersecting; }).observe(stage);
    canvas.addEventListener("webglcontextlost", (event) => { event.preventDefault(); isLost = true; });
    canvas.addEventListener("webglcontextrestored", () => { engine = window.site.paper(canvas); makeBook(); isLost = false; });

    window.site.journey({ track: story, stops, scroll: { title: [0, 0.2], chapter: [1.15, 0.75], end: [1.3, 0.5] }, view, draw });

    fonts.then(() => {
        makeBook();
        draw();
        before = gsap.ticker.time;
        gsap.ticker.add((time) => { if (isSeen && !isLost && !document.hidden) drawBook(time); });
        if (window.scrollY > 10) { view.arrive = 0; return; }
        gsap.to(view, { arrive: 0, duration: 2.1, ease: "expo.out" });
        gsap.from(stops[0].text.firstElementChild, { y: 80, opacity: 0, duration: 1.3, ease: "expo.out", delay: 0.4 });
    });
})();
