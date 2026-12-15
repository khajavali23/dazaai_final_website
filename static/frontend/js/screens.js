// The pictures on the Living Screen. Each one is drawn by code, piece by piece:
// part = 0 is an empty screen, part = 1 is finished. No picture files.
(() => {
    const PLUM = "#6a2547";
    const DEEP = "#43132b";
    const INK = "#32091f";
    const GOLD = "#e9bd7c";
    const CREAM = "#fff3e0";
    const SAND = "#f6dfbe";
    const ROSE = "#c9657a";
    const TAU = Math.PI * 2;

    const limit = (value) => Math.min(1, Math.max(0, value));
    const step = (part, from, to) => { const t = limit((part - from) / (to - from)); return 1 - (1 - t) ** 3; };
    const mix = (a, b, t) => a + (b - a) * t;

    function box(c, x, y, w, h, r, fill) {
        c.beginPath();
        c.roundRect(x, y, w, h, r);
        if (fill) { c.fillStyle = fill; c.fill(); }
    }
    function circle(c, x, y, r, fill) {
        c.beginPath();
        c.arc(x, y, Math.max(0, r), 0, TAU);
        c.fillStyle = fill;
        c.fill();
    }
    function fade(c, x0, y0, x1, y1, ...colors) {
        const gradient = c.createLinearGradient(x0, y0, x1, y1);
        colors.forEach((color, index) => gradient.addColorStop(index / (colors.length - 1), color));
        return gradient;
    }
    const foil = (c, x, y, w, h) => fade(c, x, y, x + w, y + h, "#c9924a", "#f7dba6", "#dba862", "#fdecc8", "#d59f58");

    // Draws one piece that flies in to its place.
    function piece(c, t, [x, y, w, h], from, draw) {
        if (t <= 0) return;
        c.save();
        c.globalAlpha = limit(t * 2.5);
        c.translate(x + w / 2 + from[0] * (1 - t), y + h / 2 + from[1] * (1 - t));
        c.rotate((1 - t) * 0.12);
        c.scale(mix(1.25, 1, t), mix(1.25, 1, t));
        c.translate(-w / 2, -h / 2);
        draw(w, h);
        c.restore();
    }
    // The plan of a piece, before it is there.
    function plan(c, t, [x, y, w, h], r) {
        if (t >= 1) return;
        c.save();
        c.globalAlpha = 1 - t;
        c.setLineDash([14, 12]);
        c.lineWidth = 3;
        c.strokeStyle = "rgb(106 37 71 / 45%)";
        box(c, x, y, w, h, r);
        c.stroke();
        c.restore();
    }
    // Words on one to three lines, always inside the width.
    function write(c, text, x, y, width, size, color, lines = 3) {
        let rows;
        let letter = size;
        for (; letter > 18; letter -= 4) {
            c.font = `500 ${letter}px Jost, Futura, sans-serif`;
            rows = [""];
            text.split(/\s+/).forEach((word) => {
                const longer = `${rows.at(-1)} ${word}`.trim();
                if (c.measureText(longer).width > width && rows.at(-1)) rows.push(word);
                else rows[rows.length - 1] = longer;
            });
            if (rows.length <= lines && rows.every((row) => c.measureText(row).width <= width)) break;
        }
        c.fillStyle = color;
        c.textBaseline = "top";
        rows.forEach((row, index) => c.fillText(row, x, y + index * letter * 1.02));
        return y + rows.length * letter * 1.02;
    }
    function photo(c, image, x, y, w, h) {
        const scale = Math.max(w / image.naturalWidth, h / image.naturalHeight);
        const [iw, ih] = [image.naturalWidth * scale, image.naturalHeight * scale];
        c.drawImage(image, x + (w - iw) / 2, y + (h - ih) / 2, iw, ih);
    }

    // Hills, a sun and a lake, in the colors of the logo.
    function view(c, w, h, t) {
        c.fillStyle = fade(c, 0, 0, 0, h, "#57183a", "#b04f60", "#f0a779", "#ffe3ac");
        c.fillRect(0, 0, w, h);
        circle(c, w * 0.62, mix(h * 0.9, h * 0.42, t), h * 0.17, "#fff4d6");
        [["#b4586a", 0.6, 0.11, 1.3, 0.4], ["#7d2f50", 0.7, 0.12, 1.9, 2.2], ["#43132b", 0.84, 0.09, 1.2, 4]].forEach(([color, top, size, waves, start]) => {
            c.beginPath();
            c.moveTo(0, h);
            for (let x = 0; x <= w + 10; x += 10) c.lineTo(x, h * (top - Math.sin((x / w) * waves * TAU + start) * size * 0.7 - Math.sin((x / w) * waves * 2.7 * TAU + start) * size * 0.25));
            c.lineTo(w, h);
            c.fillStyle = color;
            c.fill();
        });
    }

    function browser(c, { site }) {
        box(c, 0, 0, 1600, 1000, 34, CREAM);
        c.save();
        box(c, 0, 0, 1600, 1000, 34);
        c.clip();
        c.fillStyle = INK;
        c.fillRect(0, 0, 1600, 76);
        [ROSE, GOLD, "#fbe3b5"].forEach((color, index) => circle(c, 46 + index * 38, 38, 11, color));
        box(c, 200, 16, 900, 44, 22, "#57203c");
        c.font = "400 26px Jost, Futura, sans-serif";
        c.textBaseline = "middle";
        c.fillStyle = "#fbe3b5";
        c.fillText(site, 228, 40);
        c.restore();
    }
    function bar(c, x, y, w, color, h = 14) { box(c, x, y, w, h, h / 2, color); }
    function arrow(c, x, y) {
        c.save();
        c.translate(x, y);
        c.scale(2.6, 2.6);
        c.beginPath();
        [[0, 0], [0, 25], [6.5, 19], [11, 29], [15.5, 27], [11, 17.5], [19.5, 17.5]].forEach(([px, py]) => c.lineTo(px, py));
        c.closePath();
        c.fillStyle = INK;
        c.strokeStyle = "#fff";
        c.lineWidth = 2;
        c.stroke();
        c.fill();
        c.restore();
    }

    // ---------- 1. A website that builds itself ----------

    function website(c, part, info) {
        browser(c, info);
        const nav = [50, 106, 1500, 64];
        const hero = [780, 206, 770, 470];
        const words = [70, 230, 660, 300];
        const button = [70, 570, 280, 84];
        const cards = [0, 1, 2].map((index) => [50 + index * 510, 716, 480, 244]);
        const t = [step(part, 0.02, 0.2), step(part, 0.16, 0.4), step(part, 0.34, 0.54), step(part, 0.48, 0.64), ...cards.map((_, index) => step(part, 0.6 + index * 0.1, 0.78 + index * 0.1))];
        [nav, hero, words, button, ...cards].forEach((place, index) => plan(c, t[index], place, 24));

        piece(c, t[0], nav, [0, -160], (w) => {
            circle(c, 34, 32, 22, PLUM);
            bar(c, 72, 23, 130, PLUM, 18);
            [0, 1, 2, 3].forEach((index) => bar(c, w - 720 + index * 130, 26, 84, "#b98a94"));
            box(c, w - 180, 4, 180, 56, 28, PLUM);
            bar(c, w - 140, 26, 100, SAND);
        });
        piece(c, t[1], hero, [700, -120], (w, h) => {
            box(c, 0, 0, w, h, [h / 2, 30, 30, 30]);
            c.clip();
            if (info.photo) photo(c, info.photo, 0, 0, w, h);
            else view(c, w, h, step(part, 0.3, 0.8));
        });
        piece(c, t[2], words, [-500, 80], (w) => { write(c, info.line, 0, 0, w, 94, DEEP); });
        piece(c, t[3], button, [-200, 300], (w, h) => {
            box(c, 0, 0, w, h, h / 2, foil(c, 0, 0, w, h));
            bar(c, 62, h / 2 - 8, 156, DEEP, 16);
        });
        cards.forEach((place, index) => piece(c, t[4 + index], place, [(index - 1) * 260, 420], (w, h) => {
            box(c, 0, 0, w, h, 28, [PLUM, SAND, "#e3a07f"][index]);
            const light = index === 0 ? GOLD : PLUM;
            circle(c, 70, 74, 36, light);
            bar(c, 34, 146, 270, light, 22);
            bar(c, 34, 190, 380, index === 0 ? "#a86a7e" : "#b97f78");
        }));

        // The hand that puts every piece in its place.
        if (part > 0.01 && part < 0.99) {
            const stops = [[1000, 900], [900, 140], [1180, 440], [380, 380], [210, 615], [290, 830], [800, 830], [1310, 830], [1480, 560]];
            const now = limit(part / 0.96) * (stops.length - 1);
            const index = Math.min(stops.length - 2, Math.floor(now));
            const move = (now - index) ** 2 * (3 - 2 * (now - index));
            arrow(c, mix(stops[index][0], stops[index + 1][0], move), mix(stops[index][1], stops[index + 1][1], move));
        }
    }
    // Some parts of the page rise out of the glass while it is built.
    website.lifts = (part) => {
        const up = Math.sin(Math.PI * limit((part - 0.1) / 0.9)) * 0.18;
        return [
            { rect: [0.475, 0.19, 0.51, 0.5], move: [0, 0, up, 1] },
            { rect: [0.02, 0.7, 0.32, 0.28], move: [0, 0, up * 0.6, 1] },
            { rect: [0.34, 0.7, 0.32, 0.28], move: [0, 0, up * 0.9, 1] },
            { rect: [0.66, 0.7, 0.32, 0.28], move: [0, 0, up * 1.2, 1] },
        ];
    };

    // ---------- 2. A shop: the products come out of the screen ----------

    const products = [
        (c) => { // perfume
            box(c, -26, -150, 52, 46, 8, foil(c, -26, -150, 52, 46));
            box(c, -12, -108, 24, 24, 2, "#b27a3c");
            box(c, -82, -86, 164, 196, 30, fade(c, -82, 0, 82, 0, "#8d3a5c", "#e79aa0", "#8d3a5c"));
            box(c, -50, -24, 100, 76, 6, CREAM);
            bar(c, -32, 2, 64, PLUM, 8);
            bar(c, -20, 20, 40, GOLD, 8);
        },
        (c) => { // bag
            c.lineWidth = 15;
            c.strokeStyle = "#c9924a";
            c.beginPath();
            c.ellipse(0, -52, 58, 84, 0, Math.PI, 0);
            c.stroke();
            c.beginPath();
            c.moveTo(-104, -56); c.lineTo(104, -56); c.lineTo(128, 96); c.quadraticCurveTo(130, 112, 112, 112); c.lineTo(-112, 112); c.quadraticCurveTo(-130, 112, -128, 96);
            c.closePath();
            c.fillStyle = fade(c, 0, -56, 0, 112, "#8f3459", "#4b1431");
            c.fill();
            c.beginPath();
            c.moveTo(-104, -56); c.lineTo(104, -56); c.lineTo(70, 22); c.lineTo(-70, 22);
            c.closePath();
            c.fillStyle = "#a6476b";
            c.fill();
            circle(c, 0, 22, 17, GOLD);
        },
        (c) => { // watch
            box(c, -38, -152, 76, 304, 18, fade(c, -38, 0, 38, 0, "#4b1431", "#8f3459", "#4b1431"));
            circle(c, 0, 0, 94, foil(c, -94, -94, 188, 188));
            circle(c, 0, 0, 76, "#fff8ea");
            c.strokeStyle = DEEP;
            c.lineCap = "round";
            for (let index = 0; index < 12; index += 1) circle(c, Math.sin(index / 12 * TAU) * 62, Math.cos(index / 12 * TAU) * 62, index % 3 ? 3 : 6, "#b27a3c");
            c.lineWidth = 9;
            c.beginPath(); c.moveTo(-30, -20); c.lineTo(0, 0); c.lineTo(34, -40); c.stroke();
        },
        (c) => { // lamp
            box(c, -7, -30, 14, 130, 4, "#b27a3c");
            box(c, -62, 94, 124, 20, 10, foil(c, -62, 94, 124, 20));
            c.beginPath();
            c.moveTo(-52, -140); c.lineTo(52, -140); c.lineTo(104, -16); c.lineTo(-104, -16);
            c.closePath();
            c.fillStyle = fade(c, 0, -140, 0, -16, "#f3a67e", "#fff0c4");
            c.fill();
        },
    ];
    const CARDS = [0, 1, 2, 3].map((index) => [50 + index * 380, 386, 350, 560]);
    const CART = [1470, 138];

    function shop(c, part, info) {
        browser(c, info);
        bar(c, 60, 126, 150, PLUM, 22);
        [0, 1, 2].forEach((index) => bar(c, 1000 + index * 120, 130, 80, "#b98a94"));
        const bump = Math.sin(Math.PI * limit((part - 0.78) / 0.14)) * 10;
        circle(c, ...CART, 40 + bump, PLUM);
        c.strokeStyle = GOLD;
        c.lineWidth = 5;
        c.lineJoin = "round";
        c.beginPath();
        [[-22, -16], [-13, -16], [-6, 9], [14, 9], [20, -9], [-10, -9]].forEach(([x, y]) => c.lineTo(CART[0] + x, CART[1] + y));
        c.stroke();
        circle(c, CART[0] - 3, CART[1] + 19, 4, GOLD);
        circle(c, CART[0] + 12, CART[1] + 19, 4, GOLD);
        write(c, info.line, 60, 206, 1300, 118, DEEP, 1);
        CARDS.forEach(([x, y, w, h], index) => {
            const t = step(part, index * 0.07, 0.24 + index * 0.07);
            plan(c, t, [x, y, w, h], 30);
            piece(c, t, [x, y, w, h], [0, 200], () => {
                box(c, 0, 0, w, h, 30, ["#f3cfae", "#f0b99b", "#f6dfbe", "#dd9b8d"][index]);
                circle(c, w / 2, 205, 138, "rgb(255 250 238 / 55%)");
                c.save();
                c.translate(w / 2, 210);
                c.scale(1.12, 1.12);
                products[index](c);
                c.restore();
                bar(c, 32, 408, 200, DEEP, 20);
                bar(c, 32, 444, 130, "#a4606c");
                box(c, 32, 484, w - 64, 50, 25, PLUM);
                bar(c, w / 2 - 50, 502, 100, GOLD);
            });
        });
        if (part > 0.82) circle(c, CART[0] + 34, CART[1] - 32, 17 * step(part, 0.82, 0.92), "#e2583f");
    }
    shop.lifts = (part) => CARDS.map(([x, y, w, h], index) => {
        const up = step(part, 0.15 + index * 0.07, 0.5 + index * 0.07);
        // The bag flies into the cart. Then a new one comes to its place.
        const isNew = part > 0.88;
        const fly = index === 1 && !isNew ? step(part, 0.55, 0.86) : 0;
        const fresh = index === 1 && isNew ? step(part, 0.88, 1) : 1;
        const [midX, midY] = [x + w / 2, y + h / 2];
        return {
            rect: [(x - 8) / 1600, (y - 8) / 1000, (w + 16) / 1600, (h + 16) / 1000],
            move: [
                ((CART[0] - midX) / 1000) * fly,
                ((midY - CART[1]) / 1000) * fly + Math.sin(Math.PI * fly) * 0.12,
                up * (0.09 + index * 0.045) * (1 - fly) + Math.sin(Math.PI * fly) * 0.35,
                (1 + up * 0.04) * (1 - fly * 0.999) * fresh,
            ],
        };
    });

    // ---------- 3. An app, in layers ----------

    function phone(c, part, info) {
        box(c, 0, 0, 960, 2000, 150, foil(c, 0, 0, 960, 2000));
        box(c, 14, 14, 932, 1972, 138, "#1c0512");
        c.save();
        box(c, 40, 40, 880, 1920, 114);
        c.clip();
        c.fillStyle = fade(c, 0, 0, 0, 2000, "#5b1c3c", "#2c0a1c");
        c.fillRect(0, 0, 960, 2000);
        const t = [0, 1, 2, 3, 4].map((index) => step(part, index * 0.08, 0.26 + index * 0.08));
        piece(c, t[0], [90, 170, 780, 210], [0, -200], (w) => {
            circle(c, 62, 70, 62, foil(c, 0, 8, 124, 124));
            circle(c, 62, 54, 22, DEEP);
            c.beginPath(); c.ellipse(62, 112, 38, 28, 0, Math.PI, 0); c.fillStyle = DEEP; c.fill();
            write(c, info.name, 160, 26, w - 170, 92, CREAM, 1);
        });
        piece(c, t[1], [90, 420, 780, 520], [700, 0], (w, h) => {
            box(c, 0, 0, w, h, 60, foil(c, 0, 0, w, h));
            if (info.photo) { c.clip(); photo(c, info.photo, 0, 0, w, h); return; }
            bar(c, 56, 64, 240, DEEP, 28);
            bar(c, 56, 120, 380, "#8b5430", 48);
            const line = step(part, 0.3, 0.75);
            c.beginPath();
            for (let x = 0; x <= 660 * line; x += 6) c.lineTo(60 + x, 400 - (x / 660) * 130 - Math.sin(x / 62) * 34);
            c.lineWidth = 15;
            c.lineCap = "round";
            c.strokeStyle = DEEP;
            c.stroke();
            if (line > 0.05) circle(c, 60 + 660 * line, 400 - line * 130 - Math.sin(660 * line / 62) * 34, 23, PLUM);
        });
        piece(c, t[2], [90, 1000, 780, 190], [-700, 0], () => {
            [GOLD, ROSE, "#f3a67e", SAND].forEach((color, index) => {
                box(c, index * 203, 0, 170, 170, 52, color);
                const [x, y] = [index * 203 + 85, 85];
                if (index === 0) { box(c, x - 34, y - 34, 68, 68, 14, DEEP); circle(c, x, y, 16, GOLD); }
                if (index === 1) { circle(c, x - 17, y - 10, 25, DEEP); circle(c, x + 17, y - 10, 25, DEEP); c.beginPath(); c.moveTo(x - 40, y); c.lineTo(x + 40, y); c.lineTo(x, y + 45); c.fill(); }
                if (index === 2) { c.beginPath(); c.moveTo(x - 24, y - 36); c.lineTo(x + 38, y); c.lineTo(x - 24, y + 36); c.fillStyle = DEEP; c.fill(); }
                if (index === 3) { circle(c, x, y - 18, 24, DEEP); c.beginPath(); c.ellipse(x, y + 44, 42, 34, 0, Math.PI, 0); c.fill(); }
            });
        });
        piece(c, t[3], [90, 1250, 780, 420], [0, 500], (w) => {
            [0, 1].forEach((index) => {
                box(c, 0, index * 215, w, 190, 48, "#7b3153");
                circle(c, 98, index * 215 + 95, 54, index ? ROSE : GOLD);
                bar(c, 190, index * 215 + 56, 330 - index * 70, CREAM, 26);
                bar(c, 190, index * 215 + 108, 430, "#b77c90", 18);
            });
        });
        piece(c, t[4], [90, 1735, 780, 160], [0, 400], (w, h) => {
            box(c, 0, 0, w, h, 80, CREAM);
            [0, 1, 2, 3].forEach((index) => circle(c, 110 + index * 187, 80, index ? 25 : 50, index ? "#cfa0a0" : PLUM));
        });
        c.restore();
        box(c, 350, 72, 260, 58, 29, "#12020b");
    }
    phone.lifts = (part) => {
        // It opens like a book of glass layers, then closes a little.
        const open = step(part, 0.15, 0.6) * (1 - step(part, 0.78, 1.05) * 0.55);
        return [[0.2, 0.28, 0.46], [0.49, 0.12, 0.3], [0.615, 0.23, 0.2], [0.86, 0.095, 0.36]].map(([top, height, depth]) => ({
            rect: [0.07, top, 0.86, height],
            move: [0, 0, open * depth, 1 + open * 0.06],
        }));
    };

    // ---------- 4. A film that really plays ----------

    const lights = Array.from({ length: 420 }, (_, index) => ((index * 7919) % 997) / 997);
    function film(c, part, info, time) {
        const [w, h] = [2100, 900];
        c.fillStyle = "#050103";
        c.fillRect(0, 0, w, h);
        const on = mix(0.45, 1, step(part, 0.05, 0.3));
        c.save();
        c.globalAlpha = on;
        const pan = time * 16;
        if (info.photo) {
            const zoom = 1.08 + Math.sin(time * 0.12) * 0.06;
            c.translate(w / 2, h / 2);
            c.scale(zoom, zoom);
            photo(c, info.photo, -w / 2, -h / 2, w, h);
        } else {
            c.fillStyle = fade(c, 0, 0, 0, h, "#2a0a26", "#7c2d55", "#e0786a", "#ffce8a");
            c.fillRect(0, 0, w, h);
            const sunY = mix(620, 330, step(part, 0.05, 1)) + Math.sin(time * 0.3) * 8;
            const glow = c.createRadialGradient(1330, sunY, 60, 1330, sunY, 720);
            glow.addColorStop(0, "rgb(255 238 190 / 95%)");
            glow.addColorStop(0.2, "rgb(255 205 140 / 55%)");
            glow.addColorStop(1, "rgb(255 180 120 / 0%)");
            c.fillStyle = glow;
            c.fillRect(0, 0, w, h);
            circle(c, 1330, sunY, 150, "#fff3cf");
            // Three rows of towers. The near row moves faster, like a real camera.
            [["#b4566a", 0.3, 96, 330, 250], ["#6b2346", 0.65, 138, 210, 300], ["#26081a", 1.25, 210, 60, 330]].forEach(([color, speed, size, low, tall], row) => {
                const shift = pan * speed;
                const first = Math.floor(shift / size);
                for (let index = first - 1; index * size - shift < w + size; index += 1) {
                    const dice = lights[(((index * 13 + row * 101) % 420) + 420) % 420];
                    const x = index * size - shift;
                    const height = low + dice * tall;
                    c.fillStyle = color;
                    c.fillRect(x, h - height, size * (0.72 + dice * 0.3), height);
                    if (dice > 0.72) c.fillRect(x + size * 0.36, h - height - 70, 7, 70);
                    if (row === 0) continue;
                    c.fillStyle = row === 1 ? "#f3a67e" : "#ffdf9c";
                    for (let spot = 0; spot < 18; spot += 1) {
                        const lamp = lights[(((index * 31 + spot * 7 + row * 50) % 420) + 420) % 420];
                        const py = h - height + 26 + Math.floor(spot / 3) * 44;
                        if (lamp < step(part, 0.2, 1) * 0.62 && py < h - 10) c.fillRect(x + size * (0.14 + (spot % 3) * 0.21), py, size * 0.1, 20);
                    }
                }
            });
            c.strokeStyle = "#32091f";
            c.lineWidth = 5;
            for (let index = 0; index < 7; index += 1) {
                const x = ((time * 62 + index * 74) % 2500) - 200;
                const y = 190 + Math.abs(index - 3) * 30 + Math.sin(time + index) * 12;
                const wing = Math.sin(time * 7 + index) * 13;
                c.beginPath();
                c.moveTo(x - 25, y - wing); c.quadraticCurveTo(x - 9, y - 8, x, y); c.quadraticCurveTo(x + 9, y - 8, x + 25, y - wing);
                c.stroke();
            }
        }
        c.restore();
        // Dark at the lower left, so the words are easy to read.
        c.fillStyle = fade(c, 0, h, 1000, h * 0.2, "rgb(8 1 5 / 96%)", "rgb(8 1 5 / 80%)", "rgb(8 1 5 / 0%)");
        c.fillRect(0, 0, w, h);
        c.fillStyle = "#050103";
        const bars = mix(h * 0.3, 46, step(part, 0.05, 0.4));
        c.fillRect(0, 0, w, bars);
        c.fillRect(0, h - bars, w, bars);
    }
    film.lifts = () => [];

    const WIDTH = { website: 1600, shop: 1600, phone: 960, film: 2100 };
    const HEIGHT = { website: 1000, shop: 1000, phone: 2000, film: 900 };
    const PAINT = { website, shop, phone, film };

    window.site.screens = {
        ratio: (kind) => WIDTH[kind] / HEIGHT[kind],
        lifts: (kind, part) => PAINT[kind].lifts(part),
        // info: { line, name, site, photo }
        paint(canvas, kind, part, info, time = 0) {
            const c = canvas.getContext("2d");
            c.setTransform(1, 0, 0, 1, 0, 0);
            c.clearRect(0, 0, canvas.width, canvas.height);
            c.setTransform(canvas.width / WIDTH[kind], 0, 0, canvas.height / HEIGHT[kind], 0, 0);
            PAINT[kind](c, part, info, time);
        },
        // A finished picture for people who turned animation off.
        still(kind, info) {
            const canvas = document.createElement("canvas");
            canvas.className = "still";
            canvas.width = WIDTH[kind] * 0.75;
            canvas.height = HEIGHT[kind] * 0.75;
            canvas.setAttribute("aria-hidden", "true");
            window.site.screens.paint(canvas, kind, 1, info, 8);
            return canvas;
        },
    };
})();
