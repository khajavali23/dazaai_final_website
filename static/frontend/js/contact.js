// Contact page. The scroll flies from space to the city. The letter folds into
// a paper plane and flies to the pin. earth.js draws the 3D.
(() => {
    const { canAnimate } = window.site;
    const travel = document.getElementById("travel");
    const stage = document.getElementById("sky-stage");
    const canvas = document.getElementById("earth");
    const write = document.getElementById("write");
    const space = document.getElementById("letter-space");
    const letter = document.getElementById("letter");
    const send = document.getElementById("send");
    const answer = document.getElementById("letter-answer");
    const thanks = document.getElementById("thanks");
    const street = document.getElementById("street");
    const mapButton = document.getElementById("map-open");
    let world = null; // the 3D world, when this browser can show it

    // ---------- The letter ----------

    const NAMES = ["name", "division", "message", "email", "phone"];
    function showErrors(errors) {
        NAMES.forEach((name) => {
            document.getElementById(`error-${name}`).textContent = errors[name] || "";
            letter.querySelectorAll(`[name="${name}"]`).forEach((field) => {
                field.setAttribute("aria-invalid", name in errors);
                field.setAttribute("aria-describedby", `error-${name}`);
            });
        });
        const first = NAMES.find((name) => name in errors);
        if (first) letter.querySelector(`[name="${first}"]`).focus();
    }
    // The error goes away when the person writes again.
    letter.addEventListener("input", ({ target }) => {
        const error = document.getElementById(`error-${target.name}`);
        if (!error?.textContent) return;
        error.textContent = "";
        letter.querySelectorAll(`[name="${target.name}"]`).forEach((field) => field.removeAttribute("aria-invalid"));
    });

    letter.addEventListener("submit", async (event) => {
        event.preventDefault();
        send.disabled = true;
        answer.textContent = "";
        try {
            const reply = await fetch(letter.action, { method: "POST", body: new FormData(letter), headers: { Accept: "application/json" } });
            const result = await reply.json();
            showErrors(result.errors || {});
            if (result.ok) {
                document.getElementById("thanks-text").textContent = result.text;
                if (world) await world.fly();
                space.classList.add("is-sent");
                space.classList.remove("is-folding");
                thanks.hidden = false;
                thanks.focus({ preventScroll: true });
                if (world) gsap.from(thanks.children, { y: 50, opacity: 0, duration: 1.1, stagger: 0.15, ease: "expo.out" });
                else thanks.scrollIntoView({ block: "center" });
                letter.querySelector("textarea").value = "";
            }
        } catch {
            answer.textContent = "It did not work. Please try again.";
        }
        send.disabled = false;
    });

    document.getElementById("again").addEventListener("click", () => {
        thanks.hidden = true;
        space.classList.remove("is-sent");
        world?.back();
        letter.querySelector("textarea").focus({ preventScroll: Boolean(world) });
    });

    // ---------- The street map ----------

    if (street && mapButton) {
        mapButton.hidden = false;
        mapButton.addEventListener("click", async () => {
            if (!street.querySelector("iframe")) {
                const frame = document.createElement("iframe");
                frame.title = "Map";
                frame.src = street.dataset.map;
                street.prepend(frame);
            }
            window.site.lenis?.stop();
            if (world) await world.dive();
            street.showModal();
            if (world) gsap.fromTo(street, { clipPath: "circle(0% at 50% 50%)" }, { clipPath: "circle(75% at 50% 50%)", duration: 0.9, ease: "power3.inOut", clearProps: "clipPath" });
        });
        document.getElementById("map-close").addEventListener("click", () => street.close());
        street.addEventListener("close", () => { // also with the Escape key
            window.site.lenis?.start();
            world?.rise();
        });
    }

    if (!canAnimate()) return;

    // ---------- Small 3D math ----------

    const { clamp, interpolate } = gsap.utils;
    const soft = (a, b, n) => { const t = clamp(0, 1, (n - a) / (b - a)); return t * t * (3 - 2 * t); };
    const multiply = (a, b) => {
        const out = new Float32Array(16);
        for (let column = 0; column < 4; column += 1) for (let row = 0; row < 4; row += 1) for (let k = 0; k < 4; k += 1) out[column * 4 + row] += a[k * 4 + row] * b[column * 4 + k];
        return out;
    };
    const turnX = (a) => { const [c, s] = [Math.cos(a), Math.sin(a)]; return new Float32Array([1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]); };
    const turnY = (a) => { const [c, s] = [Math.cos(a), Math.sin(a)]; return new Float32Array([c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]); };
    const unit = (v) => { const size = Math.hypot(...v) || 1; return v.map((n) => n / size); };
    const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    const along = (a, b, t) => a.map((n, index) => n + (b[index] - n) * t);
    const apply = (m, [x, y, z]) => [0, 1, 2, 3].map((row) => m[row] * x + m[4 + row] * y + m[8 + row] * z + m[12 + row]);
    function lookAt(eye, target) {
        const z = unit(eye.map((n, index) => n - target[index]));
        const x = unit(cross([0, 1, 0], z));
        const y = cross(z, x);
        return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1]);
    }
    const LENS = Math.tan((30 * Math.PI) / 360);
    function lens(aspect, shiftX, shiftY, near) { // shift: where the middle is on the screen
        const far = 90;
        return new Float32Array([1 / (LENS * aspect), 0, 0, 0, 0, 1 / LENS, 0, 0, -shiftX, -shiftY, (far + near) / (near - far), -1, 0, 0, (2 * far * near) / (near - far), 0]);
    }

    // ---------- The trip ----------

    const HOME = [17.385, 78.4867].map((n) => (n * Math.PI) / 180);
    const onBall = (lat, lon) => [Math.cos(lat) * Math.sin(lon), Math.sin(lat), Math.cos(lat) * Math.cos(lon)];
    // Letters fly from these cities to us.
    const FLIGHTS = [[51.5, -0.1], [40.7, -74], [25.2, 55.3], [1.35, 103.8], [-33.9, 151.2], [35.7, 139.7], [-1.3, 36.8], [52.5, 13.4], [37.8, -122.4], [-23.5, -46.6], [30, 31.2], [-26.2, 28]].map(([lat, lon], index) => {
        const from = onBall((lat * Math.PI) / 180, (lon * Math.PI) / 180);
        const angle = Math.acos(dot(from, onBall(...HOME)));
        return {
            wait: index * 0.37,
            at(t) {
                const [a, b] = [Math.sin((1 - t) * angle) / Math.sin(angle), Math.sin(t * angle) / Math.sin(angle)];
                const high = 1.004 + Math.sin(t * Math.PI) * 0.16 * angle;
                return onBall(...HOME).map((n, k) => (from[k] * a + n * b) * high);
            },
        };
    });
    const STARS = Array.from({ length: 260 }, (_, index) => {
        const spot = unit([Math.sin(index * 12.9), Math.sin(index * 7.7 + 1), -0.35 - Math.abs(Math.sin(index * 3.1))]);
        return [spot.map((n) => n * 60), 0.1 + Math.abs(Math.sin(index * 5.3)) * 0.2];
    });
    const CLOUD = [0.66, 0.33, 0.36];
    const NAMES_ON_MAP = { charminar: ["Charminar", 2.5], lake: ["Hussain Sagar", 1.05], golconda: ["Golconda Fort", 1.25], hitec: ["HITEC City", 3.5] };

    // dive: to the street map. mail: 0 = no letter, 1 = the plane is at the pin. shot: the camera of the letter.
    const view = { arrive: 1, dive: 0, mail: 0, shot: 0, wave: 0, burst: 0 };
    const hand = { spin: 0, speed: 0, x: 0, isDown: false };
    let engine = null;
    let camera = null;
    let labels = [];
    let place = window.scrollY / window.innerHeight;
    let planePath = null;
    let aspect = 1;
    let isNarrow = false;
    let isSeen = true;
    let isLost = false;
    let writeTop = 5;

    function drawSpace(time, sparks, scale) {
        const zoom = soft(0, 1.4, place);
        const size = isNarrow ? aspect * 0.86 : 0.84; // the Earth on the screen
        const start = 1 / Math.sin(Math.atan(size * LENS));
        const far = 1 + (start - 1) * (0.1 / (start - 1)) ** (zoom ** 1.15) + view.arrive * 5;
        const free = 1 - soft(0.05, 0.85, place);
        const globe = multiply(turnX(HOME[0] * interpolate(1, 0.75, free)), turnY(-HOME[1] + (Math.sin(time * 0.16) * 0.45 - 0.25 - view.arrive * 3 + hand.spin) * free));
        const side = isNarrow ? 0 : 0.4 * free;
        const up = isNarrow ? -0.04 * free : 0;
        const eye = [0, 0, far];
        camera = multiply(lens(aspect, side, up, 0.01), lookAt(eye, [0, 0, 0]));
        const add = (spot, width, color, power) => sparks.push(...apply(globe, spot).slice(0, 3), width, ...color, power);

        STARS.forEach(([spot, width], index) => sparks.push(...spot, width, 1, 0.85, 0.65, 0.5 + 0.4 * Math.sin(time + index)));
        FLIGHTS.forEach((flight) => {
            const now = ((time * 0.2 + flight.wait) % 1.5) / 1.15;
            for (let step = 0; step < 42; step += 1) {
                const t = step / 41;
                const behind = now - t;
                const glow = behind < 0 ? 0.05 : 0.05 + Math.exp(-behind * 7) * 0.9;
                add(flight.at(t), 0.012 + glow * 0.02, [1, 0.78, 0.45], glow * (1 - zoom));
            }
        });
        const beat = 0.5 + 0.5 * Math.sin(time * 3);
        const closer = Math.min(1, (far - 1) / 1.5); // the light of home must not cover everything
        add(onBall(...HOME).map((n) => n * 1.01), (0.2 + beat * 0.08) * closer, [1, 0.7, 0.35], 1);
        add(onBall(...HOME).map((n) => n * 1.01), 0.06 * closer, [1, 0.95, 0.8], 1);

        engine.draw({
            globe, sparks: new Float32Array(sparks), camera, eye, time, aspect, scale, haze: CLOUD, wave: 0, home: [0, 0, 0],
            fog: soft(1.05, 1.4, place), fine: soft(1.9, 1.35, far) || 0,
            ball: [side, up, Math.tan(Math.asin(1 / far)) / LENS, 0],
        });
    }

    function drawCity(time, sparks, scale) {
        const [pinX, pinZ] = engine.PLACES.center;
        const come = soft(1.3, 2.75, place);
        const toLetter = soft(writeTop - 0.9, writeTop + 0.3, place);
        const shot = view.shot;
        const { dive } = view;
        let around = interpolate(-2.1, -0.86, come) + (place - 2.7) * 0.11 * come + Math.sin(time * 0.12) * 0.05 + hand.spin * 0.6;
        let high = interpolate(1.42, 0.56, come) + toLetter * 0.06;
        let far = interpolate(40, isNarrow ? 24 : 17, come) + toLetter * 2;
        let target = along(isNarrow ? [0.9, 0.4, 0.2] : [1.9, 0.5, 0.5], [pinX, 0.6, pinZ], clamp(0, 1, shot + dive));
        high = interpolate(high, 0.4, shot);
        far = interpolate(interpolate(far, isNarrow ? 12 : 9, shot), 1.5, dive);
        high = interpolate(high, 1.4, dive);
        around = interpolate(around, 0.45 + Math.sin(time * 0.12) * 0.08, shot); // from here nothing hides the pin
        target = [target[0], interpolate(target[1], 0, dive), target[2]];
        const eye = [target[0] + Math.sin(around) * Math.cos(high) * far, target[1] + Math.sin(high) * far, target[2] + Math.cos(around) * Math.cos(high) * far];
        const side = isNarrow ? 0 : 0.29 * come * (1 - toLetter) * (1 - dive);
        const up = (isNarrow ? 0.3 : 0.1) * come * (1 - toLetter) * (1 - dive) - 0.6 * shot;
        camera = multiply(lens(aspect, side, up, 0.1), lookAt(eye, target));

        // Cars on the roads
        engine.ROADS.forEach((road, index) => {
            for (let car = 0; car < 14; car += 1) {
                const t = ((car / 14 + (time * (0.012 + (index % 3) * 0.004)) * (car % 2 ? 1 : -1)) % 1 + 1) % 1 * (road.length - 1.001);
                const from = Math.floor(t);
                const [x, z] = along(road[from], road[from + 1], t - from);
                const power = 1 - soft(8, 12, Math.hypot(x - 1, z - 0.3));
                sparks.push(x, 0.05, z, 0.2, ...(car % 2 ? [1, 0.9, 0.7] : [1, 0.4, 0.25]), power);
            }
        });
        // The pin jumps when the letter arrives
        const jump = Math.sin(clamp(0, 1, view.burst * 2.2) * Math.PI) * 0.5;
        const size = 1.15 + jump * 0.25;
        const lift = 0.08 + Math.sin(time * 2) * 0.07 + jump;
        const pin = turnY(time * 0.8);
        for (let index = 0; index < 12; index += 1) pin[index] *= size;
        [pin[12], pin[13], pin[14]] = [pinX, lift, pinZ];
        sparks.push(pinX, 1.1 + lift, pinZ, 2.6, 1, 0.6, 0.28, 0.4);

        // The paper plane
        let plane = null;
        if (view.mail > 0 && view.mail < 1) {
            planePath ||= (() => {
                const ahead = unit(target.map((n, k) => n - eye[k]));
                const from = eye.map((n, k) => n + ahead[k] * 2.6);
                return [from, along(from, [pinX, 3.4, pinZ], 0.45), [pinX - 2.6, 2.4, pinZ - 1.4], [pinX - 0.4, 2.7, pinZ - 2.6], [pinX + 2.1, 2, pinZ - 0.6], [pinX, 1.25, pinZ]];
            })();
            const spot = (t) => { // a curve that goes through all the points
                const n = clamp(0, 0.9999, t) * (planePath.length - 1);
                const from = Math.floor(n);
                const f = n - from;
                const [a, b, c, d] = [-1, 0, 1, 2].map((k) => planePath[clamp(0, planePath.length - 1, from + k)]);
                return b.map((v, k) => 0.5 * (2 * v + (c[k] - a[k]) * f + (2 * a[k] - 5 * v + 4 * c[k] - d[k]) * f * f + (3 * v - a[k] - 3 * c[k] + d[k]) * f ** 3));
            };
            const now = spot(view.mail);
            const next = spot(view.mail + 0.012);
            const before = spot(view.mail - 0.012);
            const z = unit(next.map((n, k) => n - before[k]));
            const bend = cross(unit(now.map((n, k) => n - before[k])), unit(next.map((n, k) => n - now[k])))[1];
            const flat = unit(cross([0, 1, 0], z));
            const top = cross(z, flat);
            const roll = clamp(-0.9, 0.9, -bend * 5);
            const x = flat.map((n, k) => n * Math.cos(roll) + top[k] * Math.sin(roll));
            const y = cross(z, x);
            const big = interpolate(0.55, 0.95, soft(0, 0.4, view.mail)) * (1 - soft(0.93, 1, view.mail) * 0.8);
            plane = new Float32Array([...x.map((n) => n * big), 0, ...y.map((n) => n * big), 0, ...z.map((n) => n * big), 0, ...now, 1]);
            for (let step = 1; step < 46; step += 1) {
                const t = view.mail - step * 0.006;
                if (t > 0) sparks.push(...spot(t), 0.16 * (1 - step / 46), 1, 0.8, 0.5, 0.8 * (1 - step / 46));
            }
        }
        if (view.burst > 0 && view.burst < 1) {
            for (let index = 0; index < 170; index += 1) {
                const a = index * 2.4;
                const out = (0.6 + Math.abs(Math.sin(index * 9.1)) * 2.6) * (1 - (1 - view.burst) ** 3);
                const rise = 1.3 + Math.abs(Math.sin(index * 4.7)) * 3.4 * view.burst - 3.6 * view.burst ** 2;
                sparks.push(pinX + Math.cos(a) * out, Math.max(0.05, rise), pinZ + Math.sin(a) * out, 0.2, 1, 0.76, 0.4, (1 - view.burst) * 1.3);
            }
        }

        engine.draw({
            globe: null, pin, plane, sparks: new Float32Array(sparks), camera, eye, time, aspect, scale, haze: CLOUD, fine: 0,
            wave: view.wave, home: [pinX, 0, pinZ], ball: [0, 0, 0, 0], fog: Math.max(1 - soft(1.4, 1.95, place), soft(0.6, 1, dive) * 0.7),
        });

        // Names of the places
        const shown = soft(2.3, 2.75, place) * (1 - toLetter) * (1 - clamp(0, 1, dive * 3));
        labels.forEach(({ element, spot }) => {
            const [x, y, , w] = apply(camera, spot);
            const left = ((x / w + 1) / 2) * stage.offsetWidth;
            element.style.opacity = isNarrow || left > stage.offsetWidth * 0.44 ? shown : 0; // not over the address
            element.style.transform = `translate3d(${left}px, ${((1 - y / w) / 2) * stage.offsetHeight}px, 0) translate(-50%, -100%)`;
        });
    }

    let before = 0;
    function drawWorld(time) {
        const passed = Math.min(0.05, time - before);
        before = time;
        place += (window.scrollY / window.innerHeight - place) * (1 - Math.exp(-passed * 7));
        if (!hand.isDown) {
            hand.spin += hand.speed;
            hand.speed *= 0.95;
            hand.spin *= Math.exp(-passed * 0.35); // slowly back to India
        }
        const scale = canvas.height / (2 * LENS);
        if (place < 1.4) {
            labels.forEach(({ element }) => { element.style.opacity = 0; });
            drawSpace(time, [], scale);
        } else drawCity(time, [], scale);
    }

    function resize() {
        const dots = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = Math.round(stage.offsetWidth * dots);
        canvas.height = Math.round(stage.offsetHeight * dots);
        aspect = canvas.width / canvas.height;
        isNarrow = aspect < 1 || stage.offsetWidth <= 800;
        writeTop = (write.getBoundingClientRect().top + window.scrollY) / window.innerHeight;
    }

    // ---------- The letter flies ----------

    function fly() {
        const { lenis } = window.site;
        const box = space.getBoundingClientRect();
        const top = window.scrollY + box.top + box.height / 2 - window.innerHeight / 2;
        if (lenis) lenis.scrollTo(top, { duration: 0.7, force: true, lock: true });
        else window.scrollTo(0, top);
        const [one, middle, three] = document.getElementById("folds").children;
        const folds = document.getElementById("folds");
        planePath = null;
        space.classList.add("is-folding");
        gsap.set([folds, one, middle, three], { clearProps: "all" });
        // The answer comes when the plane lands. The light continues after it.
        return new Promise((done) => {
            gsap.timeline()
                .to(one, { rotationX: -179, duration: 0.6, ease: "power2.inOut" }, 0.5)
                .to(three, { rotationX: 179, duration: 0.6, ease: "power2.inOut" }, 0.85)
                .to(folds, { scale: 0.16, rotation: -24, duration: 0.65, ease: "power3.in" }, 1.35)
                .to(folds, { opacity: 0, duration: 0.15 }, 1.9)
                .to(view, { shot: 1, duration: 2.6, ease: "power2.inOut" }, 1.9)
                .fromTo(view, { mail: 0.001 }, { mail: 1, duration: 3.6, ease: "sine.inOut", immediateRender: false }, 1.9)
                .fromTo(view, { burst: 0 }, { burst: 1, duration: 2.2, ease: "none", immediateRender: false }, 5.4)
                .fromTo(view, { wave: 0.02 }, { wave: 16, duration: 3.4, ease: "power1.out", immediateRender: false }, 5.4)
                .call(done, null, 5.8);
        });
    }

    async function begin() {
        const isSmall = window.innerWidth < 800;
        const options = { land: travel.dataset.land, home: HOME, isSmall };
        try { engine = await window.site.earth(canvas, options); } catch (error) { console.error(error); }
        if (!engine) return;
        document.documentElement.classList.add("can-fly-home"); // see contact.css
        ScrollTrigger.refresh();
        resize();
        new ResizeObserver(resize).observe(travel);
        place = window.scrollY / window.innerHeight;
        labels = Object.entries(NAMES_ON_MAP).map(([key, [name, high]]) => {
            const element = document.createElement("span");
            element.className = "place";
            element.textContent = name;
            document.getElementById("places").append(element);
            const [x, z] = engine.PLACES[key];
            return { element, spot: [x, high, z] };
        });
        world = {
            fly,
            back: () => {
                window.site.lenis?.scrollTo(letter, { offset: -120, duration: 0.9, force: true });
                gsap.to(view, { shot: 0, duration: 1.4, ease: "power2.inOut" });
                gsap.from(letter, { y: 120, opacity: 0, duration: 0.9, ease: "expo.out", clearProps: "all" });
            },
            dive: () => gsap.to(view, { dive: 1, duration: 1.1, ease: "power3.in" }).then(),
            rise: () => gsap.to(view, { dive: 0, duration: 1.3, ease: "power3.out" }),
        };

        new IntersectionObserver(([entry]) => { isSeen = entry.isIntersecting; }).observe(stage);
        canvas.addEventListener("webglcontextlost", (event) => { event.preventDefault(); isLost = true; });
        canvas.addEventListener("webglcontextrestored", async () => { engine = await window.site.earth(canvas, options); isLost = false; });
        // Turn the Earth with the hand
        canvas.addEventListener("pointerdown", (event) => { hand.isDown = true; hand.x = event.clientX; hand.speed = 0; canvas.setPointerCapture(event.pointerId); });
        canvas.addEventListener("pointermove", (event) => {
            if (!hand.isDown) return;
            hand.speed = (event.clientX - hand.x) * 0.005;
            hand.spin += hand.speed;
            hand.x = event.clientX;
        });
        ["pointerup", "pointercancel"].forEach((name) => canvas.addEventListener(name, () => { hand.isDown = false; }));

        before = gsap.ticker.time;
        gsap.ticker.add((time) => { if (isSeen && !isLost && !document.hidden) drawWorld(time); });
        if (place > 0.1) { view.arrive = 0; return; }
        gsap.to(view, { arrive: 0, duration: 2.4, ease: "expo.out" });
        gsap.from(["#start-title", "#start-links"], { y: 80, opacity: 0, duration: 1.3, stagger: 0.15, ease: "expo.out", delay: 0.3 });
    }
    begin();
})();
