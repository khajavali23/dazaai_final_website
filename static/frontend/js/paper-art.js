// The paper pictures of the story book, all drawn by code.
// A scene has a ground (the two open pages) and pieces that stand up.
// piece: { w, h: size, x, z: place on the book, turn, art(c, w, h) } - 1 = one unit of the 3D world.
(() => {
    const [PLUM, WINE, INK, ROSE, CORAL, PEACH, GOLD, SAND, CREAM, BROWN] = ["#7a2d4c", "#4b1431", "#32091f", "#c9657a", "#d9735a", "#f3a67e", "#e2ad62", "#f6dfbe", "#fff3e0", "#8f5a35"];
    const TAU = Math.PI * 2;
    const dice = (n) => { const value = Math.sin(n * 127.1 + 3.7) * 43758.5453; return value - Math.floor(value); };

    function box(c, x, y, w, h, r, fill) { c.beginPath(); c.roundRect(x, y, w, h, r); c.fillStyle = fill; c.fill(); }
    function circle(c, x, y, r, fill) { c.beginPath(); c.arc(x, y, r, 0, TAU); c.fillStyle = fill; c.fill(); }
    function shape(c, points, fill) { c.beginPath(); points.forEach(([x, y]) => c.lineTo(x, y)); c.closePath(); c.fillStyle = fill; c.fill(); }
    function line(c, points, width, color) { c.beginPath(); points.forEach(([x, y]) => c.lineTo(x, y)); c.lineWidth = width; c.lineCap = "round"; c.lineJoin = "round"; c.strokeStyle = color; c.stroke(); }
    function down(c, y0, y1, ...colors) { const fade = c.createLinearGradient(0, y0, 0, y1); colors.forEach((color, index) => fade.addColorStop(index / Math.max(1, colors.length - 1), color)); return fade; }
    function star(c, x, y, r, fill, points = 5, inner = 0.45) {
        shape(c, Array.from({ length: points * 2 }, (_, index) => { const a = (index / points) * Math.PI - Math.PI / 2; const far = index % 2 ? r * inner : r; return [x + Math.cos(a) * far, y + Math.sin(a) * far]; }), fill);
    }
    function words(c, text, x, y, width, size, color, weight = 500) {
        let letter = size;
        do { c.font = `${weight} ${letter}px Jost, Futura, sans-serif`; letter *= 0.94; } while (c.measureText(text).width > width && letter > 0.04);
        c.textAlign = "center"; c.textBaseline = "middle"; c.fillStyle = color; c.fillText(text, x, y);
    }

    // ---------- Things that many scenes use ----------

    const cloud = (color = CREAM, stick = 0) => (c, w, h) => {
        const body = h - stick;
        if (stick) c.fillStyle = SAND, c.fillRect(w / 2 - 0.018, body * 0.8, 0.036, h);
        [[0.2, 0.68, 0.19], [0.42, 0.42, 0.28], [0.67, 0.52, 0.24], [0.85, 0.72, 0.15]].forEach(([x, y, r]) => circle(c, w * x, body * y, Math.min(w * r * 0.8, body * 0.42), color));
        box(c, w * 0.06, body * 0.66, w * 0.9, body * 0.28, body * 0.14, color);
    };
    const hills = (color, dark, seed) => (c, w, h) => {
        c.beginPath(); c.moveTo(0, h);
        for (let x = 0; x <= w + 0.02; x += 0.04) c.lineTo(x, h * (0.42 - Math.sin((x / w) * TAU * 1.1 + seed) * 0.26 - Math.sin((x / w) * TAU * 2.6 + seed * 2) * 0.1));
        c.lineTo(w, h); c.fillStyle = down(c, 0, h, color, dark); c.fill();
        c.save(); c.clip();
        for (let index = 0; index < 26; index += 1) line(c, [[dice(index + seed) * w, h * (0.5 + dice(index + 40) * 0.45)], [dice(index + seed) * w + 0.03, h * (0.44 + dice(index + 40) * 0.45)]], 0.014, "rgb(255 240 215 / 30%)");
        c.restore();
    };
    const tree = (leaf, light) => (c, w, h) => {
        box(c, w / 2 - 0.045, h * 0.55, 0.09, h * 0.45, 0, BROWN);
        [[0.5, 0.3, 0.3], [0.3, 0.42, 0.22], [0.7, 0.42, 0.22], [0.5, 0.52, 0.24]].forEach(([x, y, r]) => circle(c, w * x, h * y, w * r, leaf));
        [[0.4, 0.22], [0.62, 0.3], [0.3, 0.42], [0.55, 0.48], [0.72, 0.46]].forEach(([x, y]) => circle(c, w * x, h * y, w * 0.045, light));
    };
    const person = (skin, hair, top, legs, extra) => (c, w, h) => {
        const m = w / 2;
        box(c, m - h * 0.11, h * 0.58, h * 0.1, h * 0.42, 0.02, legs);
        box(c, m + h * 0.01, h * 0.58, h * 0.1, h * 0.42, 0.02, legs);
        box(c, m - h * 0.15, h * 0.28, h * 0.3, h * 0.36, h * 0.09, top);
        line(c, [[m - h * 0.14, h * 0.35], [m - h * 0.23, h * 0.47], [m - h * 0.21, h * 0.58]], h * 0.07, top);
        line(c, extra === "wave" ? [[m + h * 0.14, h * 0.35], [m + h * 0.25, h * 0.24], [m + h * 0.27, h * 0.1]] : [[m + h * 0.14, h * 0.35], [m + h * 0.23, h * 0.47], [m + h * 0.22, h * 0.58]], h * 0.07, top);
        circle(c, m - h * 0.21, h * 0.61, h * 0.035, skin);
        circle(c, extra === "wave" ? m + h * 0.27 : m + h * 0.22, extra === "wave" ? h * 0.07 : h * 0.61, h * 0.035, skin);
        box(c, m - h * 0.035, h * 0.2, h * 0.07, h * 0.12, 0, skin);
        circle(c, m, h * 0.145, h * 0.1, skin);
        c.beginPath(); c.arc(m, h * 0.13, h * 0.112, Math.PI * 0.96, TAU * 1.02); c.fillStyle = hair; c.fill();
        if (hair === INK) { circle(c, m - h * 0.1, h * 0.17, h * 0.04, hair); circle(c, m + h * 0.1, h * 0.17, h * 0.04, hair); }
        if (extra === "bag") { box(c, m + h * 0.13, h * 0.62, h * 0.2, h * 0.15, 0.02, BROWN); line(c, [[m + h * 0.19, h * 0.62], [m + h * 0.19, h * 0.59], [m + h * 0.27, h * 0.59], [m + h * 0.27, h * 0.62]], 0.014, GOLD); }
        if (extra === "hat") { shape(c, [[m - h * 0.17, h * 0.05], [m, h * -0.005], [m + h * 0.17, h * 0.05], [m, h * 0.105]], WINE); line(c, [[m + h * 0.13, h * 0.05], [m + h * 0.14, h * 0.14]], 0.016, GOLD); }
    };
    const tower = (wall, roof, columns, rows, seed, top) => (c, w, h) => {
        const head = top === "flat" ? 0.07 : h * 0.15;
        if (top === "point") shape(c, [[0, head + 0.01], [w / 2, 0], [w, head + 0.01]], roof);
        else if (top === "round") { c.beginPath(); c.ellipse(w / 2, head + 0.01, w / 2, head, 0, Math.PI, 0); c.fillStyle = roof; c.fill(); } else box(c, 0, 0, w, head + 0.02, 0, roof);
        box(c, w * 0.03, head, w * 0.94, h, 0, wall);
        const [wide, tall] = [(w * 0.8) / columns, ((h - head) * 0.76) / rows];
        for (let x = 0; x < columns; x += 1) for (let y = 0; y < rows; y += 1) {
            box(c, w * 0.1 + wide * (x + 0.18), head + (h - head) * 0.06 + tall * (y + 0.16), wide * 0.64, tall * 0.62, 0.015, dice(x * 7 + y * 3 + seed) > 0.4 ? "#ffe6a8" : "rgb(50 9 31 / 45%)");
        }
        c.beginPath(); c.roundRect(w / 2 - 0.1, h - 0.3, 0.2, 0.32, [0.1, 0.1, 0, 0]); c.fillStyle = roof; c.fill();
        circle(c, w / 2 + 0.055, h - 0.13, 0.014, GOLD);
    };
    const rays = (c, w, h) => { // a sun that comes up behind everything
        for (let index = 0; index < 17; index += 1) {
            const a = Math.PI + (index / 16) * Math.PI;
            const far = index % 2 ? 0.82 : 1;
            shape(c, [[w / 2 + Math.cos(a - 0.07) * w * 0.3, h + Math.sin(a - 0.07) * w * 0.3], [w / 2 + Math.cos(a) * (w / 2) * far, h + Math.sin(a) * Math.min(h, w / 2) * far], [w / 2 + Math.cos(a + 0.07) * w * 0.3, h + Math.sin(a + 0.07) * w * 0.3]], index % 2 ? PEACH : GOLD);
        }
        circle(c, w / 2, h, w * 0.32, GOLD); circle(c, w / 2, h, w * 0.27, "#ffdf9c"); circle(c, w / 2, h, w * 0.2, CREAM);
    };
    const balloon = (a, b) => (c, w, h) => {
        line(c, [[w / 2, h * 0.5], [w / 2, h]], 0.024, SAND);
        line(c, [[w * 0.3, h * 0.3], [w * 0.43, h * 0.5]], 0.014, BROWN); line(c, [[w * 0.7, h * 0.3], [w * 0.57, h * 0.5]], 0.014, BROWN);
        c.save(); c.beginPath(); c.ellipse(w / 2, h * 0.2, w * 0.46, h * 0.195, 0, 0, TAU); c.clip();
        for (let index = 0; index < 7; index += 1) { c.fillStyle = index % 2 ? a : b; c.fillRect(w * (index / 7), 0, w / 7 + 0.01, h); }
        c.restore();
        box(c, w * 0.39, h * 0.47, w * 0.22, h * 0.08, 0.03, BROWN);
    };

    // ---------- The grounds: what is printed on the two pages ----------

    const ground = (base, light, draw) => (c, w, h) => {
        c.fillStyle = base; c.fillRect(0, 0, w, h);
        c.save(); draw?.(c, w, h); c.restore();
        c.strokeStyle = light; c.lineWidth = 0.02;
        [0, 1].forEach((side) => c.strokeRect(side * w / 2 + 0.14, 0.14, w / 2 - 0.28, h - 0.28));
    };
    const path = (color) => (c, w, h) => {
        c.beginPath(); c.moveTo(w * 0.36, h); c.bezierCurveTo(w * 0.4, h * 0.6, w * 0.62, h * 0.62, w * 0.53, h * 0.28);
        c.lineTo(w * 0.57, h * 0.28); c.bezierCurveTo(w * 0.74, h * 0.62, w * 0.56, h * 0.7, w * 0.58, h); c.closePath(); c.fillStyle = color; c.fill();
        for (let index = 0; index < 70; index += 1) circle(c, dice(index) * w, dice(index + 90) * h, 0.014 + dice(index + 9) * 0.02, "rgb(255 243 224 / 55%)");
    };
    const road = (c, w, h) => {
        c.fillStyle = "#8d4a5a"; c.fillRect(0, h * 0.63, w, h * 0.2);
        for (let x = 0.1; x < w; x += 0.5) box(c, x, h * 0.72, 0.26, 0.035, 0, SAND);
        for (let index = 0; index < 6; index += 1) box(c, w * 0.46 + index * 0.1, h * 0.645, 0.055, h * 0.17, 0, CREAM);
    };
    const wood = (c, w, h) => { for (let y = 0; y < 9; y += 1) line(c, Array.from({ length: 30 }, (_, x) => [(x / 29) * w, (y / 8.5) * h + Math.sin(x * 0.6 + y * 2) * 0.03]), 0.014, "rgb(90 30 20 / 22%)"); };
    const shineRays = (c, w, h) => { for (let index = 0; index < 24; index += 1) { const a = (index / 24) * TAU; shape(c, [[w / 2, h * 0.4], [w / 2 + Math.cos(a) * 6, h * 0.4 + Math.sin(a) * 6], [w / 2 + Math.cos(a + 0.13) * 6, h * 0.4 + Math.sin(a + 0.13) * 6]], "rgb(255 243 224 / 30%)"); } };
    const rings = (c, w, h) => { for (let r = 0.3; r < 4; r += 0.24) { c.beginPath(); c.ellipse(w / 2, h * 0.45, r, r * 0.8, 0, 0, TAU); c.lineWidth = 0.03; c.strokeStyle = "rgb(255 243 224 / 38%)"; c.stroke(); } };

    // ---------- The scenes ----------

    const FOLK = [person("#8d5524", INK, CORAL, WINE), person("#c68642", "#3a1a12", GOLD, PLUM, "wave"), person("#e0ac69", "#5b2a1a", PLUM, BROWN, "bag"), person("#6f4020", INK, CREAM, ROSE, "wave")];

    const scenes = {
        // Why us: a happy little world
        welcome: () => ({
            sky: "#efc08d", ground: ground("#dfa262", "rgb(255 243 224 / 60%)", path("#f8dfb4")),
            pieces: [
                { w: 4.6, h: 2.3, x: 0, z: -1.6, art: rays },
                { w: 5.8, h: 1.25, x: 0, z: -1.2, art: hills("#d9735a", "#a8463f", 0.4) },
                { w: 1.1, h: 2.75, x: -2.0, z: -0.95, art: balloon(PLUM, CREAM) },
                { w: 0.75, h: 2.1, x: 2.15, z: -1.0, art: balloon(CORAL, SAND) },
                { w: 1.3, h: 2.15, x: 0.95, z: -0.85, art: cloud(CREAM, 1.5) },
                { w: 4.4, h: 0.85, x: 0.5, z: -0.55, art: hills(PLUM, WINE, 2.3) },
                { w: 0.9, h: 1.25, x: -1.35, z: 0, art: tree("#b4573f", PEACH) }, { w: 0.75, h: 1.0, x: 2.15, z: 0.15, art: tree("#c98a3c", "#ffe6a8") },
                { w: 0.6, h: 0.95, x: 0.1, z: 0.45, art: FOLK[0] }, { w: 0.7, h: 1.0, x: 0.72, z: 0.75, art: FOLK[1] }, { w: 0.7, h: 0.92, x: -0.6, z: 0.95, art: FOLK[3] },
            ],
        }),
        // Train: a desk with giant books
        learn: () => ({
            sky: "#d98a68", ground: ground("#b8603f", "rgb(255 226 170 / 55%)", wood),
            pieces: [
                { w: 4.7, h: 2.5, x: 0, z: -1.5, art(c, w, h) { // shelf
                    box(c, 0, 0, w, h + 0.1, 0.08, "#7c3a2a"); box(c, 0.1, 0.1, w - 0.2, h, 0.04, "#571f24");
                    [0.98, 1.86].forEach((y, row) => {
                        let x = 0.2;
                        for (let index = 0; x < w - 0.42; index += 1) {
                            const [wide, tall] = [0.12 + dice(index + row * 30) * 0.15, 0.5 + dice(index + 8 + row * 30) * 0.24];
                            if (dice(index + row * 11) > 0.12) { box(c, x, y - tall, wide, tall, 0.015, [ROSE, GOLD, CREAM, CORAL, PLUM, PEACH][index % 6]); box(c, x + 0.02, y - tall + 0.08, wide - 0.04, 0.025, 0, "rgb(50 9 31 / 50%)"); }
                            x += wide + 0.018;
                        }
                        box(c, 0.1, y, w - 0.2, 0.09, 0, "#8f4a33");
                    });
                } },
                { w: 1.25, h: 1.95, x: -1.85, z: -0.55, art(c, w, h) { // lamp
                    box(c, 0.1, h - 0.1, 0.75, 0.12, 0.05, GOLD); line(c, [[0.46, h - 0.1], [0.24, h * 0.5], [0.72, h * 0.2]], 0.06, "#c9924a");
                    circle(c, 0.24, h * 0.5, 0.06, WINE); shape(c, [[0.56, 0.1], [0.9, 0.06], [1.2, 0.58], [0.5, 0.64]], CORAL); circle(c, 0.86, 0.64, 0.12, "#fff0c4");
                } },
                { w: 2.2, h: 1.75, x: 0.45, z: -0.35, art(c, w, h) { // stack of books and an idea
                    circle(c, 1.1, 0.42, 0.39, "#ffe08f"); circle(c, 1.1, 0.42, 0.29, CREAM); line(c, [[1.0, 0.5], [1.04, 0.36], [1.1, 0.46], [1.16, 0.36], [1.2, 0.5]], 0.028, CORAL);
                    box(c, 0.97, 0.72, 0.26, 0.2, 0.04, BROWN); box(c, 0.99, 0.78, 0.22, 0.025, 0, GOLD); box(c, 0.99, 0.84, 0.22, 0.025, 0, GOLD);
                    [[0.45, 0.92, 1.35, PLUM], [0.2, 1.2, 1.75, GOLD], [0.34, 1.48, 1.5, ROSE]].forEach(([x, y, wide, color]) => { box(c, x, y, wide, 0.28, 0.06, color); box(c, x + wide - 0.22, y + 0.045, 0.22, 0.19, 0, CREAM); line(c, [[x + wide - 0.2, y + 0.11], [x + wide, y + 0.11]], 0.01, BROWN); line(c, [[x + wide - 0.2, y + 0.17], [x + wide, y + 0.17]], 0.01, BROWN); box(c, x + 0.16, y, 0.05, 0.28, 0, "rgb(255 243 224 / 60%)"); });
                } },
                { w: 1.35, h: 0.95, x: 1.9, z: 0.2, art(c, w, h) { // laptop
                    box(c, 0.12, 0, w - 0.24, 0.82, 0.06, WINE); box(c, 0.19, 0.07, w - 0.38, 0.66, 0.02, "#fff0d0"); box(c, 0, 0.82, w, 0.15, 0.04, GOLD);
                    [[0.28, 0.18, 0.4, CORAL], [0.36, 0.3, 0.5, PLUM], [0.36, 0.42, 0.34, GOLD], [0.28, 0.54, 0.56, ROSE]].forEach(([x, y, wide, color]) => box(c, x, y, wide, 0.055, 0.02, color));
                } },
                { w: 0.75, h: 0.85, x: -1.2, z: 0.55, art(c, w, h) { // pencils
                    [[0.22, GOLD, -0.06], [0.37, CORAL, 0], [0.52, CREAM, 0.06]].forEach(([x, color, lean]) => { shape(c, [[x - 0.05 + lean, 0.14], [x + lean, 0], [x + 0.05 + lean, 0.14], [x + 0.05, 0.6], [x - 0.05, 0.6]], color); circle(c, x + lean, 0.04, 0.025, INK); });
                    box(c, 0.1, 0.42, 0.55, 0.46, 0.05, PLUM); box(c, 0.1, 0.52, 0.55, 0.06, 0, GOLD);
                } },
                { w: 0.75, h: 1.12, x: 0.2, z: 0.85, art: person("#c68642", INK, CREAM, PLUM, "wave") },
                { w: 0.7, h: 1.05, x: 1.05, z: 1.05, art: person("#8d5524", "#2a120c", GOLD, WINE) },
            ],
        }),
        // Certify: the big day
        prize: () => ({
            sky: "#b65468", ground: ground("#c9657a", "rgb(255 226 170 / 70%)", shineRays),
            pieces: [
                { w: 5.2, h: 2.75, x: 0, z: -1.55, art(c, w, h) { // curtains of a stage
                    box(c, 0, 0, w, 0.5, 0.06, WINE);
                    [[0, 1.15, 0.3], [w, -1.15, -0.3]].forEach(([x, wide, hold]) => {
                        c.beginPath(); c.moveTo(x, 0.2); c.lineTo(x + wide, 0.2); c.quadraticCurveTo(x + wide * 0.9, h * 0.55, x + hold, h * 0.7); c.quadraticCurveTo(x + wide * 0.6, h * 0.85, x + wide * 0.62, h); c.lineTo(x, h); c.closePath(); c.fillStyle = PLUM; c.fill();
                        [0.25, 0.5, 0.75].forEach((t) => line(c, [[x + wide * t, 0.5], [x + wide * t * 0.75, h * 0.5], [x + hold * t, h * 0.7]], 0.025, "rgb(50 9 31 / 40%)")); circle(c, x + hold * 0.95, h * 0.7, 0.09, GOLD);
                    });
                    for (let index = 0; index < 9; index += 1) { c.beginPath(); c.arc((index + 0.5) * (w / 9), 0.42, w / 18, 0, Math.PI); c.fillStyle = index % 2 ? CORAL : GOLD; c.fill(); }
                } },
                { w: 2.7, h: 2.15, x: -0.1, z: -0.85, art(c, w, h) { // certificate
                    box(c, 0, 0.1, w, h - 0.42, 0.05, GOLD); box(c, 0.07, 0.17, w - 0.14, h - 0.56, 0.03, CREAM); c.strokeStyle = GOLD; c.lineWidth = 0.02; c.strokeRect(0.17, 0.27, w - 0.34, h - 0.76);
                    star(c, w / 2, 0.52, 0.14, GOLD); box(c, w / 2 - 0.72, 0.78, 1.44, 0.09, 0.04, PLUM); [0.98, 1.1].forEach((y, index) => box(c, w / 2 - 0.55 + index * 0.1, y, 1.1 - index * 0.2, 0.04, 0.02, "#cfa19a"));
                    line(c, [[0.5, 1.42], [0.62, 1.32], [0.68, 1.44], [0.8, 1.34], [0.9, 1.42]], 0.02, INK);
                    box(c, 0.3, h - 0.35, 0.07, 0.4, 0, BROWN); box(c, w - 0.37, h - 0.35, 0.07, 0.4, 0, BROWN);
                } },
                { w: 1.0, h: 1.65, x: 1.5, z: -0.2, art(c, w, h) { // medal
                    shape(c, [[0.28, 0.8], [0.12, 1.66], [0.38, 1.48], [0.5, 1.66], [0.52, 0.8]], PLUM); shape(c, [[0.48, 0.8], [0.5, 1.66], [0.64, 1.48], [0.88, 1.66], [0.72, 0.8]], WINE);
                    star(c, 0.5, 0.5, 0.5, GOLD, 16, 0.86); circle(c, 0.5, 0.5, 0.35, "#ffe08f"); star(c, 0.5, 0.49, 0.22, CORAL);
                } },
                { w: 1.1, h: 1.3, x: -1.95, z: -0.1, art(c, w, h) { // cup
                    c.lineWidth = 0.075; c.strokeStyle = "#c9924a"; [0.2, 0.9].forEach((x) => { c.beginPath(); c.ellipse(x, 0.36, 0.16, 0.22, 0, 0, TAU); c.stroke(); });
                    c.beginPath(); c.moveTo(0.2, 0.06); c.lineTo(0.9, 0.06); c.bezierCurveTo(0.9, 0.6, 0.72, 0.76, 0.55, 0.78); c.bezierCurveTo(0.38, 0.76, 0.2, 0.6, 0.2, 0.06); c.fillStyle = GOLD; c.fill();
                    box(c, 0.17, 0, 0.76, 0.1, 0.04, "#ffe08f"); box(c, 0.49, 0.74, 0.12, 0.26, 0, "#c9924a"); box(c, 0.24, 0.98, 0.62, 0.34, 0.04, WINE); star(c, 0.55, 0.36, 0.15, CREAM);
                } },
                { w: 0.75, h: 1.15, x: -0.95, z: 0.6, art: person("#8d5524", INK, WINE, BROWN, "hat") }, { w: 0.8, h: 1.2, x: -0.1, z: 0.8, art: person("#c68642", "#3a1a12", CORAL, PLUM, "hat") }, { w: 0.75, h: 1.1, x: 0.72, z: 0.65, art: person("#e0ac69", INK, GOLD, WINE, "hat") },
            ],
        }),
        // Place: the first day at work in the city
        city: () => ({
            sky: "#f0c98f", ground: ground("#d9a05f", "rgb(255 243 224 / 60%)", road),
            pieces: [
                { w: 1.35, h: 2.1, x: -1.7, z: -1.6, art: cloud(CREAM, 1.35) }, { w: 1.2, h: 2.55, x: 2.1, z: -1.65, art: cloud(CREAM, 1.8) },
                { w: 1.15, h: 2.35, x: -0.85, z: -1.45, art: tower(ROSE, WINE, 4, 8, 3, "flat") }, { w: 1.05, h: 2.75, x: 0.6, z: -1.5, art: tower(PEACH, CORAL, 3, 9, 9, "point") },
                { w: 1.35, h: 1.75, x: -2.15, z: -0.95, art: tower(GOLD, BROWN, 4, 5, 5, "flat") }, { w: 1.5, h: 2.15, x: 1.75, z: -0.95, art: tower(PLUM, INK, 4, 6, 12, "round") },
                { w: 1.75, h: 1.5, x: -0.1, z: -0.65, art(c, w, h) { // the open door
                    shape(c, [[0, 0.45], [w / 2, 0], [w, 0.45]], CORAL); box(c, 0.08, 0.42, w - 0.16, h, 0, CREAM); c.beginPath(); c.roundRect(w / 2 - 0.26, 0.72, 0.52, 0.82, [0.26, 0.26, 0, 0]); c.fillStyle = "#ffd98a"; c.fill();
                    shape(c, [[w / 2 - 0.26, 0.86], [w / 2 - 0.5, 0.76], [w / 2 - 0.5, 1.5], [w / 2 - 0.26, 1.5]], PLUM); [0.24, w - 0.5].forEach((x) => box(c, x, 0.78, 0.22, 0.3, 0.03, PEACH)); star(c, w / 2, 0.27, 0.1, CREAM);
                } },
                { w: 0.6, h: 0.95, x: -2.1, z: 0.1, art: tree("#b4573f", PEACH) }, { w: 0.6, h: 0.85, x: 2.35, z: 0.15, art: tree("#c98a3c", "#ffe6a8") },
                { w: 1.6, h: 0.75, x: 1.35, z: 0.62, art(c, w, h) { // bus
                    box(c, 0, 0, w, 0.6, 0.12, CORAL); box(c, 0.08, 0.1, w - 0.16, 0.23, 0.04, "#fff0c4"); [0.42, 0.78, 1.14].forEach((x) => box(c, x, 0.1, 0.04, 0.23, 0, CORAL)); box(c, 0, 0.41, w, 0.045, 0, CREAM);
                    [0.35, 1.25].forEach((x) => { circle(c, x, 0.6, 0.15, INK); circle(c, x, 0.6, 0.065, SAND); });
                } },
                { w: 0.8, h: 1.1, x: -0.75, z: 1.15, art: FOLK[2] }, { w: 0.7, h: 1.05, x: 0.05, z: 1.3, art: person("#8d5524", INK, ROSE, WINE, "wave") },
            ],
        }),
        // Grow: the golden tree
        tree: () => ({
            sky: "#8d3a55", ground: ground("#6f2745", "rgb(233 189 124 / 70%)", rings),
            pieces: [
                { w: 5.6, h: 1.1, x: 0, z: -1.6, art: hills(ROSE, PLUM, 4.1) },
                ...[[4.6, 3.0, -1.15, 1], [3.9, 2.75, -0.75, 2], [3.0, 2.35, -0.35, 3]].map(([w, h, z, seed]) => ({ w, h, x: 0.1, z, art(c, wide, tall) { // one layer of the crown
                    const trunk = seed === 2;
                    if (trunk) { shape(c, [[wide * 0.4, tall], [wide * 0.465, tall * 0.5], [wide * 0.54, tall * 0.5], [wide * 0.6, tall]], BROWN); } else box(c, wide / 2 - 0.1, tall * 0.5, 0.2, tall, 0, "#74482a");
                    [[-0.36, 0.55, -0.02], [0.34, 0.52, 0.02]].forEach(([dx, y]) => line(c, [[wide / 2, tall * 0.72], [wide * (0.5 + dx * 0.7), tall * y]], 0.07, BROWN));
                    for (let index = 0; index < 150; index += 1) {
                        const a = dice(index + seed * 200) * TAU; const far = Math.sqrt(dice(index + seed * 77));
                        const [x, y] = [wide / 2 + Math.cos(a) * far * wide * 0.43, tall * 0.35 + Math.sin(a) * far * tall * 0.29];
                        c.save(); c.translate(x, y); c.rotate(dice(index * 3) * TAU); c.beginPath(); c.ellipse(0, 0, 0.17, 0.085, 0, 0, TAU);
                        c.fillStyle = [["#b4573f", "#c96a4a", "#a8463f"], ["#d98f45", "#e2ad62", "#c97a3c"], ["#ffdf9c", "#f3c679", "#fff0c4"]][seed - 1][index % 3]; c.fill(); c.restore();
                    }
                } })),
                { w: 0.65, h: 1.85, x: -0.95, z: 0.0, art(c, w, h) { [0.1, 0.55].forEach((x) => line(c, [[x, 0.03], [x, h]], 0.06, CREAM)); for (let y = 0.2; y < h; y += 0.24) line(c, [[0.1, y], [0.55, y]], 0.045, SAND); } },
                { w: 0.65, h: 2.25, x: -0.95, z: 0.1, art(c, w, h) { person("#c68642", INK, CORAL, WINE, "wave")(c, w, 0.95); c.globalAlpha = 1; line(c, [[w / 2, 0.93], [w / 2, h]], 0.03, SAND); } },
                { w: 0.75, h: 1.05, x: 1.25, z: 0.55, art: person("#8d5524", "#2a120c", CREAM, ROSE, "wave") }, { w: 0.7, h: 1.0, x: 1.95, z: 0.3, art: FOLK[2] },
                { w: 0.6, h: 0.7, x: 0.45, z: 1.0, art(c, w, h) { line(c, [[0.3, h], [0.3, 0.25]], 0.045, "#c9924a"); [[0.14, 0.2, -0.6], [0.46, 0.16, 0.6]].forEach(([x, y, turn]) => { c.save(); c.translate(x, y); c.rotate(turn); c.beginPath(); c.ellipse(0, 0, 0.1, 0.17, 0, 0, TAU); c.fillStyle = "#ffdf9c"; c.fill(); c.restore(); }); } },
            ],
        }),
        // The real numbers from the dashboard, as big paper letters
        numbers: (values) => ({
            sky: "#d98a68", ground: ground("#c9657a", "rgb(255 226 170 / 70%)", rings),
            pieces: [
                { w: 4.6, h: 2.3, x: 0, z: -1.6, art: rays },
                ...values.slice(0, 4).map((value, index, all) => ({ w: 2.1, h: 1.35, x: (index - (all.length - 1) / 2) * Math.min(1.75, 4.6 / all.length), z: index % 2 ? 0.45 : -0.5, art(c, w, h) { words(c, value, w / 2, h * 0.44, w * 0.94, 1.1, [PLUM, CORAL, WINE, BROWN][index], 700); box(c, w / 2 - 0.5, h - 0.3, 1, 0.34, 0.05, GOLD); } })),
                { w: 0.7, h: 1.0, x: -2.2, z: 0.8, art: FOLK[1] }, { w: 0.7, h: 1.0, x: 2.2, z: 0.8, art: FOLK[3] },
            ],
        }),
        // One team: a house for each department, with its name from the dashboard
        houses: (names) => ({
            sky: "#f3d3a2", ground: ground("#dda55f", "rgb(255 243 224 / 70%)", path("#fbe6c0")),
            pieces: [
                { w: 1.5, h: 2.45, x: -1.1, z: -1.7, art: cloud(CREAM, 1.6) }, { w: 1.2, h: 2.75, x: 1.5, z: -1.7, art: cloud(CREAM, 2) },
                { w: 5.9, h: 1.05, x: 0, z: -1.45, art: hills("#c9756a", "#a8504f", 1.1) },
                ...names.slice(0, 5).map((name, index, all) => ({
                    w: Math.min(1.8, 5.4 / all.length), h: index % 2 ? 2.35 : 1.95, x: (index - (all.length - 1) / 2) * (5.6 / Math.max(3, all.length)), z: index % 2 ? -0.75 : -0.3,
                    art(c, w, h) {
                        const [wall, roof, light] = [[PLUM, WINE, GOLD], [CORAL, "#8c3630", CREAM], ["#c98a3c", BROWN, CREAM]][index % 3];
                        if (index % 3 === 0) { box(c, w * 0.12, 0, w * 0.76, 0.2, 0.03, roof); box(c, 0.06, 0.16, w - 0.12, h, 0.03, wall); }
                        if (index % 3 === 1) { line(c, [[w / 2, 0.02], [w / 2, 0.4]], 0.035, GOLD); shape(c, [[w / 2, 0.03], [w / 2 + 0.34, 0.12], [w / 2, 0.22]], GOLD); shape(c, [[0, 0.82], [w / 2, 0.3], [w, 0.82]], roof); box(c, 0.1, 0.8, w - 0.2, h, 0, wall); }
                        if (index % 3 === 2) { c.beginPath(); c.ellipse(w / 2, 0.5, w / 2 - 0.02, 0.48, 0, Math.PI, 0); c.fillStyle = roof; c.fill(); box(c, 0.06, 0.48, w - 0.12, h, 0, wall); }
                        const top = [0.34, 0.95, 0.62][index % 3];
                        box(c, 0.02, top, w - 0.04, 0.34, 0.04, light); words(c, name, w / 2, top + 0.175, w - 0.2, 0.24, INK);
                        const room = h - top - 0.34;
                        [0.14, w - 0.46].forEach((x) => [0.12, 0.5].forEach((y) => { if (y + 0.3 < room) box(c, x, top + 0.34 + y, 0.32, 0.27, 0.02, "#ffe6a8"); }));
                        c.beginPath(); c.roundRect(w / 2 - 0.17, h - 0.6, 0.34, 0.64, [0.17, 0.17, 0, 0]); c.fillStyle = roof; c.fill(); circle(c, w / 2 + 0.1, h - 0.26, 0.022, GOLD);
                    },
                })),
                { w: 5.5, h: 1.15, x: 0, z: 0.35, art(c, w, h) { // flags between two poles
                    [0.08, w - 0.08].forEach((x) => { line(c, [[x, 0.06], [x, h]], 0.055, CREAM); circle(c, x, 0.07, 0.065, GOLD); });
                    const at = (t) => [0.08 + t * (w - 0.16), 0.12 + Math.sin(t * Math.PI) * 0.3];
                    line(c, Array.from({ length: 30 }, (_, index) => at(index / 29)), 0.028, CREAM);
                    for (let index = 0; index < 15; index += 1) { const [x, y] = at((index + 0.5) / 15); shape(c, [[x - 0.12, y], [x + 0.12, y], [x, y + 0.25]], [CORAL, GOLD, PLUM, CREAM][index % 4]); }
                } },
                { w: 0.7, h: 1.02, x: -1.45, z: 0.95, art: FOLK[3] }, { w: 0.75, h: 1.08, x: -0.65, z: 1.15, art: FOLK[2] }, { w: 0.7, h: 1.0, x: 0.35, z: 1.2, art: FOLK[0] }, { w: 0.7, h: 1.05, x: 1.2, z: 0.95, art: FOLK[1] },
            ],
        }),
    };

    // ---------- From drawing to paper ----------

    function makeCanvas(w, h, dots) {
        const canvas = document.createElement("canvas");
        canvas.width = Math.round(w * dots);
        canvas.height = Math.round(h * dots);
        return canvas;
    }
    const EDGE = 0.04; // the white border, like a sticker
    function cut(piece, dots) {
        const [w, h] = [piece.w + EDGE * 2, piece.h + EDGE];
        const art = makeCanvas(w, h, dots);
        const c = art.getContext("2d");
        c.scale(dots, dots);
        c.translate(EDGE, EDGE);
        piece.art(c, piece.w, piece.h);
        const result = makeCanvas(w, h, dots);
        const r = result.getContext("2d");
        for (let index = 0; index < 20; index += 1) r.drawImage(art, Math.cos((index / 20) * TAU) * EDGE * 0.85 * dots, Math.sin((index / 20) * TAU) * EDGE * 0.85 * dots);
        r.globalCompositeOperation = "source-in";
        r.fillStyle = "#fff8ea";
        r.fillRect(0, 0, result.width, result.height);
        r.globalCompositeOperation = "source-over";
        r.drawImage(art, 0, 0);
        return { canvas: result, w, h };
    }
    function print(scene, w, h, dots) {
        const canvas = makeCanvas(w, h, dots);
        const c = canvas.getContext("2d");
        c.scale(dots, dots);
        scene.ground(c, w, h);
        return canvas;
    }

    window.site.paperArt = {
        scene: (name, values = []) => scenes[name](values),
        cut,
        print,
        // The front of the book: plum leather and gold.
        cover(title, w, h, dots) {
            const canvas = makeCanvas(w, h, dots);
            const c = canvas.getContext("2d");
            c.scale(dots, dots);
            c.fillStyle = "#6a2547"; c.fillRect(0, 0, w, h);
            for (let index = 0; index < 5200; index += 1) { c.fillStyle = index % 2 ? "rgb(30 4 18 / 16%)" : "rgb(255 190 190 / 6%)"; c.beginPath(); c.ellipse(dice(index) * w, dice(index + 0.5) * h, 0.014 + dice(index + 3) * 0.03, 0.012, dice(index + 5) * 3, 0, TAU); c.fill(); }
            c.fillStyle = "rgb(30 4 18 / 35%)"; c.fillRect(0, 0, 0.16, h);
            const foil = c.createLinearGradient(0, 0, w, h); ["#e0b068", "#ffe9bd", "#e6b971", "#fff0cf", "#deac62"].forEach((color, index) => foil.addColorStop(index / 4, color));
            c.strokeStyle = foil;
            [[0.3, 0.035], [0.39, 0.012]].forEach(([edge, width]) => { c.lineWidth = width; c.strokeRect(edge, edge - 0.08, w - edge - 0.2, h - edge * 2 + 0.16); });
            const m = (w + 0.1) / 2;
            c.save(); c.translate(m, h * 0.37);
            for (let index = 0; index < 32; index += 1) { c.rotate(TAU / 32); c.beginPath(); c.moveTo(0, 0.5); c.lineTo(0, index % 2 ? 0.86 : 1.02); c.lineWidth = 0.026; c.lineCap = "round"; c.stroke(); }
            c.restore();
            c.save(); c.translate(m - 0.42, h * 0.37 - 0.3); // an open book in the sun
            c.lineWidth = 0.045; c.lineJoin = "round"; c.beginPath(); c.moveTo(0.42, 0.14); c.quadraticCurveTo(0.2, -0.02, 0, 0.08); c.lineTo(0, 0.52); c.quadraticCurveTo(0.2, 0.42, 0.42, 0.58); c.quadraticCurveTo(0.64, 0.42, 0.84, 0.52); c.lineTo(0.84, 0.08); c.quadraticCurveTo(0.64, -0.02, 0.42, 0.14); c.lineTo(0.42, 0.58); c.stroke();
            c.restore();
            words(c, title, m, h * 0.74, w - 1, 0.66, foil);
            c.lineWidth = 0.016; line(c, [[m - 0.5, h * 0.85], [m + 0.5, h * 0.85]], 0.016, foil);
            return canvas;
        },
        // A finished flat picture, for people who turned animation off.
        still(name, values) {
            const scene = scenes[name](values);
            const canvas = makeCanvas(6.8, 4.3, 160);
            canvas.className = "still";
            canvas.setAttribute("aria-hidden", "true");
            const c = canvas.getContext("2d");
            c.scale(160, 160);
            c.fillStyle = scene.sky; c.fillRect(0, 0, 6.8, 4.3);
            c.save(); c.translate(0.3, 2.75); c.scale(1, 0.33); scene.ground(c, 6.2, 4.2); c.restore();
            [...scene.pieces].sort((a, b) => a.z - b.z).forEach((piece) => {
                const { canvas: art, w, h } = cut(piece, 160);
                c.shadowColor = "rgb(60 10 30 / 35%)"; c.shadowBlur = 14; c.shadowOffsetX = 8; c.shadowOffsetY = 3;
                c.drawImage(art, 3.4 + piece.x - w / 2, 2.75 + (piece.z + 2.1) * 0.33 - h, w, h);
            });
            return canvas;
        },
    };
})();
