// Jobs page. A giant door opens on scroll. Behind it, every job is a door that you
// can spin, search and open.
(() => {
    const { canAnimate } = window.site;
    const list = document.getElementById("doors");
    const jobs = [...list.querySelectorAll("[data-job]")];
    const note = document.getElementById("hall-note");
    const words = document.getElementById("finder-words");
    const chips = [...document.querySelectorAll("[data-chip]")];
    let onFilter = (found) => jobs.forEach((job) => { job.hidden = !found.includes(job); });

    // ---------- Search. It also works without animation ----------

    function filter() {
        const asked = words.value.toLowerCase().split(/\s+/).filter(Boolean);
        const tags = chips.filter((chip) => chip.ariaPressed === "true").map((chip) => chip.dataset.chip);
        const found = jobs.filter((job) => {
            const text = job.dataset.search.toLowerCase();
            const has = job.dataset.tags.split("|");
            return asked.every((word) => text.includes(word)) && tags.every((tag) => has.includes(tag));
        });
        note.textContent = found.length ? `${found.length} open job${found.length === 1 ? "" : "s"}` : "No job matches. Try another word.";
        onFilter(found);
    }
    document.getElementById("finder")?.addEventListener("submit", (event) => event.preventDefault());
    words?.addEventListener("input", filter);
    chips.forEach((chip) => chip.addEventListener("click", () => {
        const isOn = chip.ariaPressed === "true";
        // Only one answer in each group.
        chip.closest("[data-group]").querySelectorAll("[data-chip]").forEach((other) => { other.ariaPressed = "false"; });
        chip.ariaPressed = String(!isOn);
        filter();
    }));

    if (!canAnimate()) return;
    document.documentElement.classList.add("can-enter"); // see jobs.css

    const { clamp, interpolate } = gsap.utils;
    const stage = document.getElementById("gate-stage");
    const sun = stage.querySelector("[data-sun]");
    const hall = document.getElementById("hall");
    const lucky = document.getElementById("lucky");
    const hasMouse = matchMedia("(hover: hover) and (pointer: fine)");
    // The walk starts at the third job, so there are doors with jobs on both sides.
    const view = { open: 0, peek: 0, at: clamp(0, 2, jobs.length - 1), zoom: 0 };
    const mouse = { x: 0, y: 0, toX: 0, toY: 0 };

    // ---------- The doors ----------

    const PLAIN = 4; // closed doors without a job, on both sides, so the row never ends
    function makePlainDoor() {
        const element = document.createElement("li");
        element.className = "door door-plain";
        element.ariaHidden = "true";
        element.innerHTML = '<div class="door-body"><div class="door-frame"><div class="door-world"></div><div class="door-leaf"></div></div><div class="door-mirror"><div class="door-frame"><div class="door-leaf"></div></div></div></div>';
        list.append(element);
        return element;
    }
    const makeDoor = (element, slot, isPlain) => ({ element, isPlain, slot, up: 1, turn: 0, wide: 0, shake: 0, isFound: true, leaf: element.querySelector(".door-leaf"), isShown: null });
    const real = jobs.map((element, index) => {
        element.classList.add(`door-${(index % 6) + 1}`);
        const longest = Math.max(...element.querySelector(".door-title").textContent.split(/\s+/).map((word) => word.length));
        element.style.setProperty("--long", clamp(6, 16, longest));
        return makeDoor(element, index, false);
    });
    const plain = Array.from({ length: PLAIN * 2 }, (_, index) => {
        const door = makeDoor(makePlainDoor(), 0, true);
        door.place = index < PLAIN ? index - PLAIN : index - PLAIN + 1; // before or after the jobs
        door.slot = door.place < 0 ? door.place : jobs.length - 1 + door.place;
        return door;
    });
    const doors = [...real, ...plain];
    let found = real;
    let count = real.length;
    const end = () => Math.max(0, count - 1);

    function turnTo(slot, options = {}) {
        const to = clamp(0, end(), slot);
        const far = Math.abs(to - view.at);
        return gsap.to(view, { at: to, duration: clamp(0.55, 2.8, 0.5 + far * 0.22), ease: "back.out(1.15)", overwrite: "auto", ...options });
    }

    onFilter = (elements) => {
        found = real.filter((door) => elements.includes(door.element));
        count = found.length;
        real.forEach((door) => {
            const slot = found.indexOf(door);
            door.isFound = slot >= 0;
            door.leaf.disabled = !door.isFound;
            if (door.isFound) gsap.to(door, { slot, up: 1, duration: 0.9, ease: "back.out(1.3)", overwrite: "auto" });
            else gsap.to(door, { up: 0, duration: 0.5, ease: "power2.in", overwrite: "auto" });
        });
        plain.forEach((door) => gsap.to(door, { slot: door.place < 0 ? door.place : Math.max(count, 1) - 1 + door.place, duration: 0.9, ease: "power3.out", overwrite: "auto" }));
        turnTo(Math.min(Math.round(view.at), end()));
        if (lucky) lucky.disabled = count < 2;
    };

    const STEP = 0.4; // the angle between two doors on the circle
    let doorWidth = 300;
    let width = 1;
    let height = 1;

    function drawDoors(time) {
        const rise = clamp(0, 1, (view.open - 0.5) / 0.42);
        const radius = doorWidth * 3.5;
        const zoom = view.zoom * 1330; // the camera goes into the door
        doors.forEach((door) => {
            const ahead = door.slot - view.at;
            const isShown = Math.abs(ahead) < 4.4 && door.up > 0.01 && rise > 0;
            if (isShown !== door.isShown) {
                door.isShown = isShown;
                door.element.style.visibility = isShown ? "visible" : "hidden";
            }
            if (!isShown) return;
            const angle = ahead * STEP;
            const near = clamp(0, 1, 1 - Math.abs(ahead));
            // They come up from the water one after the other, the middle one first.
            const late = clamp(0, 1, rise * 2 - Math.abs(ahead) * 0.25);
            const up = (1 - (1 - late) ** 3) * door.up;
            const x = Math.sin(angle) * radius + door.shake;
            const z = (Math.cos(angle) - 1) * radius + near * 90 + zoom;
            door.element.style.transform = `translate3d(${x}px, ${(1 - up) * height * 0.9}px, ${z}px) rotateY(${angle * 46 + mouse.x * 5}deg)`;
            door.element.style.zIndex = 20 - Math.round(Math.abs(ahead) * 2);
            door.element.style.opacity = clamp(0, 1, (4.4 - Math.abs(ahead)) * 1.5);
            if (door.isPlain) return;
            // The door in the middle is a little open and moves in the wind.
            const hover = door === over ? 16 : 0;
            const want = near * (24 + Math.sin(time * 1.3) * 5) + hover;
            door.turn += (want - door.turn) * 0.09;
            const turn = interpolate(door.turn, 112, door.wide);
            door.element.style.setProperty("--turn", `${-turn}deg`);
            door.element.style.setProperty("--glow", clamp(0, 1, turn / 26));
        });
    }

    // ---------- Drag, flick and click ----------

    let over = null;
    let held = null;
    let wasDragged = false;
    const doorOf = (target) => doors.find((door) => door.element.contains(target));

    list.addEventListener("pointerdown", (event) => {
        if (event.button || isBusy) return;
        held = { id: event.pointerId, x: event.clientX, at: view.at, lastX: event.clientX, lastTime: event.timeStamp, speed: 0 };
        wasDragged = false;
    });
    list.addEventListener("pointermove", (event) => {
        if (!held) {
            over = hasMouse.matches ? doorOf(event.target) : null;
            return;
        }
        if (event.pointerId !== held.id) return;
        const moved = event.clientX - held.x;
        if (!wasDragged) {
            if (Math.abs(moved) < 7) return;
            wasDragged = true;
            gsap.killTweensOf(view, "at");
            held.at = view.at;
            held.x = event.clientX;
            list.setPointerCapture(held.id);
            list.classList.add("is-held");
            return;
        }
        let at = held.at - moved / (doorWidth * 1.15);
        // Like a rubber band at both ends.
        if (at < 0) at *= 0.35;
        if (at > end()) at = end() + (at - end()) * 0.35;
        view.at = at;
        const passed = Math.max(1, event.timeStamp - held.lastTime);
        held.speed = held.speed * 0.6 + ((held.lastX - event.clientX) / passed) * 0.4;
        held.lastX = event.clientX;
        held.lastTime = event.timeStamp;
    });
    function letGo(event) {
        if (!held || event.pointerId !== held.id) return;
        const speed = event.timeStamp - held.lastTime > 90 ? 0 : held.speed;
        held = null;
        list.classList.remove("is-held");
        if (wasDragged) turnTo(Math.round(view.at + (speed * 420) / doorWidth));
    }
    list.addEventListener("pointerup", letGo);
    list.addEventListener("pointercancel", letGo);
    list.addEventListener("pointerleave", () => { over = null; });
    list.addEventListener("click", (event) => {
        if (wasDragged) { wasDragged = false; return; }
        const door = doorOf(event.target);
        if (!door) return;
        if (door.isPlain) gsap.fromTo(door, { shake: -7 }, { shake: 0, duration: 0.7, ease: "elastic.out(1.6, 0.18)" }); // it is locked
        else openDoor(door);
    });
    list.addEventListener("focusin", (event) => {
        const door = doorOf(event.target);
        if (door && !door.isPlain && event.target.matches(":focus-visible")) turnTo(found.indexOf(door));
    });
    let wheelWait = 0;
    list.addEventListener("wheel", (event) => {
        if (Math.abs(event.deltaX) <= Math.abs(event.deltaY)) return;
        event.preventDefault();
        if (event.timeStamp < wheelWait || Math.abs(event.deltaX) < 8) return;
        wheelWait = event.timeStamp + 260;
        turnTo(Math.round(view.at) + Math.sign(event.deltaX));
    }, { passive: false });
    document.querySelectorAll("[data-move]").forEach((key) => key.addEventListener("click", () => turnTo(Math.round(view.at) + Number(key.dataset.move))));
    hall.addEventListener("keydown", (event) => {
        const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
        if (!move || event.target === words) return;
        event.preventDefault();
        turnTo(Math.round(view.at) + move);
    });
    lucky?.addEventListener("click", () => {
        const now = Math.round(view.at);
        const others = found.filter((_, index) => index !== now);
        if (!others.length || isBusy) return;
        const door = others[Math.floor(Math.random() * others.length)];
        isBusy = true;
        // All the way to one end, then to the lucky door.
        gsap.timeline({ onComplete: () => { isBusy = false; openDoor(door); } })
            .to(view, { at: now > end() / 2 ? 0 : end(), duration: 0.9, ease: "power2.in", overwrite: "auto" })
            .to(view, { at: found.indexOf(door), duration: 1.5, ease: "back.out(1.1)" });
    });

    // ---------- Open a door and go inside ----------

    const room = document.getElementById("room");
    const roomJob = document.getElementById("room-job");
    let isBusy = false;
    let current = null;

    function fillRoom(door) {
        current = door;
        roomJob.replaceChildren(door.element.querySelector(".job").cloneNode(true));
        room.setAttribute("aria-label", door.element.querySelector(".job h2").textContent);
        room.scrollTop = 0;
        history.replaceState(null, "", `#${door.element.id}`);
        gsap.fromTo(roomJob.firstElementChild.children, { y: 60, opacity: 0 }, { y: 0, opacity: 1, duration: 0.9, ease: "expo.out", stagger: 0.07 });
        gsap.fromTo(room.querySelector(".room-sun"), { scale: 0.5 }, { scale: 1, duration: 1.4, ease: "expo.out" });
    }
    function openDoor(door) {
        if (isBusy || room.open) return;
        isBusy = true;
        const slot = found.indexOf(door);
        const far = Math.abs(slot - view.at);
        const travel = far < 0.05 ? 0 : clamp(0.4, 1.2, far * 0.3);
        gsap.timeline({ onComplete: () => { isBusy = false; } })
            .to(view, { at: slot, duration: travel, ease: "power3.inOut", overwrite: "auto" })
            .to(door, { wide: 1, duration: 1.15, ease: "power2.inOut" })
            .to(view, { zoom: 1, duration: 1.05, ease: "power3.in" }, "<0.35")
            .add(() => {
                window.site.lenis?.stop();
                room.showModal();
                fillRoom(door);
            }, "-=0.16")
            .fromTo(room, { opacity: 0 }, { opacity: 1, duration: 0.2, ease: "none" }, "<");
    }
    function closeRoom() {
        if (isBusy || !room.open) return;
        isBusy = true;
        const door = current;
        view.at = Math.max(0, found.indexOf(door));
        history.replaceState(null, "", location.pathname);
        real.forEach((other) => { other.wide = other === door ? 1 : 0; });
        gsap.timeline({ onComplete: () => { isBusy = false; } })
            .to(room, { opacity: 0, duration: 0.3, ease: "none" })
            .add(() => {
                room.close();
                window.site.lenis?.start();
                door.leaf.focus({ preventScroll: true });
            })
            .to(view, { zoom: 0, duration: 1.1, ease: "power3.out" }, "<-0.1")
            .to(door, { wide: 0, duration: 1, ease: "power2.inOut" }, "<0.3");
    }
    document.getElementById("room-close").addEventListener("click", closeRoom);
    room.addEventListener("cancel", (event) => { event.preventDefault(); closeRoom(); });
    document.getElementById("room-next")?.addEventListener("click", () => {
        if (isBusy || count < 2) return;
        const next = found[(found.indexOf(current) + 1) % count];
        isBusy = true;
        gsap.to(roomJob.firstElementChild.children, { y: -50, opacity: 0, duration: 0.3, ease: "power2.in", stagger: 0.03, onComplete: () => { isBusy = false; fillRoom(next); } });
    });

    // ---------- The big door ----------

    const leaves = [...stage.querySelectorAll("[data-leaf]")];
    const gate = document.getElementById("gate-doors");
    const light = document.getElementById("gate-light");
    const rays = light.firstElementChild;
    const shines = stage.querySelectorAll(".gate-shine");

    function drawGate(time) {
        const { open } = view;
        const swing = clamp(0, 1, open / 0.62);
        const isGone = swing >= 1;
        gate.style.visibility = isGone ? "hidden" : "visible";
        if (!isGone) {
            // It breathes a little. When the mouse comes near the middle, it opens more.
            const breath = 3.2 + Math.sin(time * 1.5) * 0.7;
            const angle = (breath + view.peek * 8) * (1 - swing) + swing ** 1.4 * 100;
            leaves.forEach((leaf, index) => { leaf.style.transform = `translate3d(0, 0, ${swing ** 2 * 1250}px) rotateY(${index ? -angle : angle}deg)`; });
            shines.forEach((shine) => { shine.style.opacity = clamp(0, 1, 0.3 + angle * 0.05); });
        }
        const glow = 1 - clamp(0, 1, (open - 0.42) / 0.3);
        light.style.visibility = glow > 0 ? "visible" : "hidden";
        light.style.opacity = glow;
        rays.style.transform = `rotate(${time * 5}deg) scale(${1 + open})`;
        sun.style.transform = `translate3d(${mouse.x * -14}px, ${(1 - clamp(0, 1, (open - 0.4) / 0.6)) * 40 + mouse.y * -8}%, 0) scale(${1 + view.zoom * 0.5})`;
    }

    // ---------- Gold dust in the air. It flies past you when the door opens ----------

    const canvas = document.getElementById("motes");
    const paint = canvas.getContext("2d");
    const motes = Array.from({ length: window.innerWidth < 800 ? 45 : 110 }, () => ({ x: Math.random() * 2 - 1, y: Math.random() * 2 - 1, z: Math.random(), drift: Math.random() * 6 }));
    let lastOpen = 0;
    function drawMotes(time) {
        const rush = Math.min(0.05, Math.abs(view.open - lastOpen) * 1.6);
        lastOpen = view.open;
        paint.clearRect(0, 0, width, height);
        paint.fillStyle = view.open > 0.5 ? "#fffbe6" : "#ffd89a";
        motes.forEach((mote) => {
            mote.z -= 0.0007 + rush;
            if (mote.z < 0.06) { mote.z = 1; mote.x = Math.random() * 2 - 1; mote.y = Math.random() * 2 - 1; }
            const x = width / 2 + ((mote.x + Math.sin(time * 0.4 + mote.drift) * 0.03) / mote.z) * width * 0.4;
            const y = height / 2 + ((mote.y + Math.cos(time * 0.3 + mote.drift) * 0.03) / mote.z) * height * 0.4;
            paint.globalAlpha = clamp(0, 0.85, (1 - mote.z) * 1.5);
            paint.beginPath();
            paint.arc(x, y, Math.min(5, 0.9 / mote.z), 0, 7);
            paint.fill();
        });
    }

    // ---------- Size, mouse and every frame ----------

    function resize() {
        ({ offsetWidth: width, offsetHeight: height } = stage);
        doorWidth = doors[0].element.offsetWidth || 300;
        const dots = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = width * dots;
        canvas.height = height * dots;
        paint.setTransform(dots, 0, 0, dots, 0, 0);
    }
    resize();
    new ResizeObserver(resize).observe(stage);

    stage.addEventListener("pointermove", (event) => {
        if (event.pointerType === "touch") return;
        mouse.toX = (event.clientX / width) * 2 - 1;
        mouse.toY = (event.clientY / height) * 2 - 1;
        if (view.open < 0.05) gsap.to(view, { peek: clamp(0, 1, 1.15 - Math.abs(mouse.toX) * 1.7), duration: 0.8, overwrite: "auto" });
    });
    stage.addEventListener("pointerleave", () => gsap.to(view, { peek: 0, duration: 0.8, overwrite: "auto" }));

    const tools = hall.querySelectorAll("#finder, #hall-note, #hall-keys");
    let isSeen = true;
    new IntersectionObserver(([entry]) => { isSeen = entry.isIntersecting; }).observe(stage);
    gsap.ticker.add((time) => {
        // Inside a job, the doors are covered. They can rest.
        if (!isSeen || (room.open && !isBusy)) return;
        mouse.x += (mouse.toX - mouse.x) * 0.06;
        mouse.y += (mouse.toY - mouse.y) * 0.06;
        drawGate(time);
        drawDoors(time);
        drawMotes(time);
        // A closed gate covers the hall, so nothing in it can be clicked.
        hall.style.pointerEvents = view.open > 0.8 ? "auto" : "none";
        tools.forEach((tool) => { tool.style.opacity = clamp(0, 1, (view.open - 0.78) / 0.16); });
    });

    const entry = gsap.timeline({ scrollTrigger: { trigger: "#gate", start: "top top", end: "bottom bottom", scrub: 0.6 } });
    entry.to(view, { open: 1, duration: 1.7, ease: "none" }).to({}, { duration: 0.9 }); // the rest: time to look at the doors

    // Tab key, search or a link can need the hall while the big door is still closed.
    function enterHall() {
        const trigger = entry.scrollTrigger;
        const top = trigger.start + (trigger.end - trigger.start) * 0.8;
        if (window.site.lenis) window.site.lenis.scrollTo(top, { immediate: true, force: true });
        else window.scrollTo(0, top);
    }
    hall.addEventListener("focusin", () => { if (view.open < 0.8 && !room.open) enterHall(); });
    window.addEventListener("load", () => {
        const door = real.find((item) => item.element.id === decodeURIComponent(location.hash.slice(1)));
        if (!door) return;
        setTimeout(() => { enterHall(); entry.scrollTrigger.getTween?.()?.progress(1); openDoor(door); }, 80);
    });

    // ---------- The last door ----------

    const arch = document.getElementById("arrive-arch");
    gsap.timeline({ scrollTrigger: { trigger: "#arrive", start: "top 70%", end: "bottom bottom", scrub: 0.6 } })
        .fromTo(arch, { scale: 0.1 }, { scale: 1.15, duration: 1, ease: "power2.in" })
        .fromTo("#arrive-text", { opacity: 0, y: 90 }, { opacity: 1, y: 0, duration: 0.22, ease: "power2.out" }, 0.82)
        .to({}, { duration: 0.12 });

    if (window.scrollY < 10 && !location.hash) gsap.from(view, { peek: 4.5, duration: 1.9, ease: "power3.out" });
})();
