// The 3D world of the Contact page: a golden Earth, and Hyderabad at night.
// It only draws. contact.js decides where the camera is.
(() => {
    const TAU = Math.PI * 2;
    const dice = (n) => { const value = Math.sin(n * 127.1 + 11.3) * 43758.5453; return value - Math.floor(value); };
    const mix = (a, b, t) => a + (b - a) * t;
    const [BODY, GOLD, LIGHT, ROSE, WARM] = [[0.40, 0.15, 0.25], [0.86, 0.62, 0.34], [1.0, 0.86, 0.6], [0.72, 0.34, 0.4], [1.0, 0.74, 0.38]];

    // ---------- The plan of the city: 1 unit is about 1 km ----------

    // The places are where they are in the real city. The buildings are free.
    const at = (latitude, longitude) => [(longitude - 78.43) * 90, -(latitude - 17.405) * 90];
    const PLACES = {
        center: at(17.385, 78.4867),
        charminar: at(17.3616, 78.4747),
        lake: at(17.4239, 78.4738),
        golconda: at(17.3833, 78.4011),
        hitec: at(17.4435, 78.3772),
    };
    const river = (x) => 3.05 + Math.sin(x * 0.55 + 1) * 0.34 + Math.sin(x * 1.3) * 0.1;
    // Hussain Sagar really has the shape of a heart.
    function inLake(x, z, edge = 0) {
        const [u, v] = [(x - PLACES.lake[0]) / (1.02 + edge), -(z - PLACES.lake[1]) / (1.02 + edge)];
        return (u * u + v * v - 0.62) ** 3 - u * u * v ** 3 < 0;
    }
    function curve(points) { // a soft road through some points
        const road = [];
        for (let index = 0; index < points.length - 1; index += 1) {
            const [a, b, c, d] = [points[Math.max(0, index - 1)], points[index], points[index + 1], points[Math.min(points.length - 1, index + 2)]];
            for (let step = 0; step < 14; step += 1) {
                const t = step / 14;
                road.push([0, 1].map((k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3)));
            }
        }
        return [...road, points.at(-1)];
    }
    const { center, charminar, lake, golconda, hitec } = PLACES;
    const ROADS = [
        curve([[-15, -8], hitec, [-1.5, -2.6], [2.2, -0.6], center, [9, 2.6], [16, 4.5]]),
        curve([[3.4, 15], [charminar[0], charminar[1] + 1.2], [charminar[0] + 0.75, charminar[1]], [4.6, 2.9], center, [5.6, -1.4], [4.6, -4.4], [4, -15]]),
        curve([[-16, 5], golconda, [0.4, 1.1], center]),
        curve([[charminar[0] - 0.75, charminar[1]], [1.2, 3.8], [golconda[0] + 0.9, golconda[1] + 0.8], [-6.5, -0.4], hitec, [-4, -9], [-3, -16]]),
        curve([[lake[0] - 1.35, lake[1] + 1.2], [lake[0] - 1.7, lake[1] - 0.3], [lake[0] - 0.8, lake[1] - 1.5], [lake[0] + 0.9, lake[1] - 1.5], [lake[0] + 1.6, lake[1] - 0.2], [lake[0] + 0.9, lake[1] + 1.2], [lake[0] - 1.35, lake[1] + 1.2]]),
        curve([[15, -5], [8.5, -2.6], [5.7, -1.2]]), curve([[12, 12], [7.5, 5.8], [charminar[0] + 0.75, charminar[1]]]),
        curve([[-10, 11], [-3, 6.5], [1.2, 3.8]]),
    ];
    const roadPoints = ROADS.flat();

    function paintGround(size) {
        const canvas = document.createElement("canvas");
        canvas.width = canvas.height = size;
        const c = canvas.getContext("2d");
        const unit = size / 32;
        c.scale(unit, unit);
        c.translate(16, 16);
        c.fillStyle = "#3d0f27";
        c.fillRect(-16, -16, 32, 32);
        for (let index = 0; index < 500; index += 1) {
            c.fillStyle = index % 2 ? "rgb(120 45 75 / 16%)" : "rgb(20 3 12 / 18%)";
            c.fillRect(dice(index) * 32 - 16, dice(index + 900) * 32 - 16, 0.4 + dice(index + 50), 0.4 + dice(index + 70));
        }
        const trace = (points) => { c.beginPath(); points.forEach(([x, z]) => c.lineTo(x, z)); };
        c.lineCap = c.lineJoin = "round";
        c.lineWidth = 0.022; c.strokeStyle = "rgb(233 170 110 / 30%)"; // small streets
        for (let line = -15.75; line < 16; line += 0.84) { trace([[line, -16], [line, 16]]); c.stroke(); trace([[-16, line], [16, line]]); c.stroke(); }
        // Water is marked with a special color. The shader makes it shine.
        c.fillStyle = c.strokeStyle = "#0000ff";
        c.lineWidth = 0.34;
        trace(Array.from({ length: 80 }, (_, index) => { const x = -16 + index * 0.41; return [x, river(x)]; })); c.stroke();
        const shore = Array.from({ length: 160 }, (_, index) => {
            const a = (index / 160) * TAU;
            let far = 0.2;
            while (inLake(lake[0] + Math.cos(a) * far, lake[1] + Math.sin(a) * far) && far < 2) far += 0.008;
            return [lake[0] + Math.cos(a) * far, lake[1] + Math.sin(a) * far];
        });
        trace([...shore, shore[0]]);
        c.lineWidth = 0.14; c.strokeStyle = "#f0b76c"; c.stroke(); c.fill();
        ROADS.forEach((road) => {
            [[0.34, "rgb(255 160 80 / 13%)"], [0.19, "rgb(255 180 100 / 30%)"], [0.085, "#ffc77a"]].forEach(([width, color]) => { c.lineWidth = width; c.strokeStyle = color; trace(road); c.stroke(); });
        });
        return canvas;
    }

    function makeHouses(isSmall) {
        const data = [];
        const step = isSmall ? 0.48 : 0.4;
        let seed = 0;
        for (let gx = -13; gx < 14; gx += step) for (let gz = -13; gz < 12; gz += step) {
            seed += 1;
            const [x, z] = [gx + (dice(seed) - 0.5) * 0.16, gz + (dice(seed + 0.3) - 0.5) * 0.16];
            const far = ([px, pz]) => Math.hypot(x - px, z - pz);
            if (dice(seed + 0.7) < 0.1 || inLake(x, z, 0.26) || Math.abs(z - river(x)) < 0.36) continue;
            if (far(charminar) < 0.95 || far(center) < 0.62 || far(golconda) < 1.15 || far(hitec) < 0.8) continue;
            if (roadPoints.some((point) => Math.abs(point[0] - x) < 0.24 && Math.abs(point[1] - z) < 0.24)) continue;
            const tall = 1.9 * Math.exp(-(far(hitec) ** 2) / 5) + 0.75 * Math.exp(-(far(center) ** 2) / 7) + 0.4 * Math.exp(-((far(lake) - 1.8) ** 2) / 0.6);
            const height = 0.12 + dice(seed + 0.9) ** 2 * 0.34 + tall * (0.25 + dice(seed + 0.5) ** 1.6);
            data.push(x, z, 0.17 + dice(seed + 0.2) * 0.13, 0.17 + dice(seed + 0.4) * 0.13, height, dice(seed + 0.6));
        }
        return new Float32Array(data);
    }

    // ---------- Models: lists of triangles. x y z, side x y z, color r g b, light ----------

    function model() {
        const data = [];
        const add = (points, side, color, light) => points.forEach((point) => data.push(...point, ...side, ...color, light));
        const face = (a, b, c, d, color, light = 0) => {
            const [u, v] = [b.map((n, k) => n - a[k]), d.map((n, k) => n - a[k])];
            const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
            const size = Math.hypot(...n) || 1;
            add([a, b, c, a, c, d], n.map((k) => k / size), color, light);
        };
        return {
            data,
            face,
            box(x, y, z, w, h, d, color, light = 0) {
                const [a, b, e, f] = [x - w / 2, x + w / 2, z - d / 2, z + d / 2];
                const t = y + h;
                face([a, y, f], [b, y, f], [b, t, f], [a, t, f], color, light); face([b, y, e], [a, y, e], [a, t, e], [b, t, e], color, light);
                face([b, y, f], [b, y, e], [b, t, e], [b, t, f], color, light); face([a, y, e], [a, y, f], [a, t, f], [a, t, e], color, light);
                face([a, t, f], [b, t, f], [b, t, e], [a, t, e], color, light);
            },
            // A round thing. profile: [[radius, height], ...]
            round(x, y, z, profile, color, light = 0, sides = 14) {
                for (let index = 0; index < profile.length - 1; index += 1) {
                    const [[r0, h0], [r1, h1]] = [profile[index], profile[index + 1]];
                    const slope = (r0 - r1) / (Math.hypot(r0 - r1, h1 - h0) || 1);
                    for (let side = 0; side < sides; side += 1) {
                        const [p, q] = [(side / sides) * TAU, ((side + 1) / sides) * TAU];
                        const point = (r, h, a) => [x + Math.cos(a) * r, y + h, z + Math.sin(a) * r];
                        const n = (a) => { const flat = Math.sqrt(Math.max(0, 1 - slope * slope)); return [Math.cos(a) * flat, slope, Math.sin(a) * flat]; };
                        [[r0, h0, p], [r1, h1, q], [r0, h0, q], [r0, h0, p], [r1, h1, p], [r1, h1, q]].forEach(([r, h, a]) => data.push(...point(r, h, a), ...n(a), ...color, light));
                    }
                }
            },
            // An arch with light inside, on one of the 4 sides of a tower
            arch(x, y, z, turn, out, w, h, color, light) {
                const points = [[-w / 2, 0], [w / 2, 0]];
                for (let index = 0; index <= 10; index += 1) { const a = (index / 10) * Math.PI; points.push([(Math.cos(a) * w) / 2, h - w * 0.62 + Math.sin(a) ** 0.8 * w * 0.62]); }
                const place = ([px, py]) => [x + Math.cos(turn) * px + Math.sin(turn) * out, y + py, z - Math.sin(turn) * px + Math.cos(turn) * out];
                for (let index = 1; index < points.length - 1; index += 1) add([place(points[0]), place(points[index]), place(points[index + 1])], [Math.sin(turn), 0, Math.cos(turn)], color, light);
            },
        };
    }

    function makeLandmarks() {
        const m = model();
        { // Charminar: four minarets, four arches
            const [x, z] = charminar;
            m.box(x, 0, z, 1.36, 0.06, 1.36, GOLD, 0.1);
            m.box(x, 0.06, z, 0.8, 0.86, 0.8, GOLD, 0.2);
            for (let side = 0; side < 4; side += 1) {
                const turn = (side * Math.PI) / 2;
                m.arch(x, 0.06, z, turn, 0.403, 0.5, 0.72, WARM, 1);
                m.arch(x, 0.08, z, turn, 0.406, 0.34, 0.55, [0.45, 0.17, 0.16], 0.35);
                for (let small = -3; small <= 3; small += 1) m.arch(x + Math.cos(turn) * small * 0.105, 0.98, z - Math.sin(turn) * small * 0.105, turn, 0.403, 0.07, 0.15, WARM, 1);
            }
            m.box(x, 0.92, z, 0.88, 0.045, 0.88, LIGHT, 0.3); m.box(x, 0.965, z, 0.8, 0.2, 0.8, GOLD, 0.2); m.box(x, 1.165, z, 0.88, 0.045, 0.88, LIGHT, 0.3);
            [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([sx, sz]) => {
                m.round(x + sx * 0.42, 0.04, z + sz * 0.42, [[0.12, 0], [0.105, 0.86], [0.15, 0.9], [0.15, 0.95], [0.095, 0.97], [0.09, 1.2], [0.14, 1.24], [0.14, 1.29], [0.085, 1.31], [0.08, 1.56], [0.125, 1.6], [0.125, 1.64], [0.07, 1.66], [0.068, 1.8]], GOLD, 0.24);
                m.round(x + sx * 0.42, 1.84, z + sz * 0.42, [[0.07, 0], [0.105, 0.06], [0.1, 0.13], [0.055, 0.2], [0.012, 0.26], [0.01, 0.38], [0, 0.4]], LIGHT, 0.5);
            });
        }
        { // The statue that stands in the lake
            const [x, z] = [lake[0], lake[1] - 0.12];
            m.round(x, 0.01, z, [[0.2, 0], [0.2, 0.05], [0.12, 0.06], [0.1, 0.14], [0.075, 0.16], [0.085, 0.4], [0.1, 0.56], [0.06, 0.62], [0.035, 0.64], [0.055, 0.69], [0.05, 0.75], [0.02, 0.79], [0, 0.8]], LIGHT, 0.75);
        }
        { // Golconda: a fort on a hill
            const [x, z] = golconda;
            m.round(x, 0, z, [[1.1, 0], [0.95, 0.12], [0.62, 0.42], [0.42, 0.6], [0.3, 0.66], [0, 0.67]], [0.36, 0.14, 0.2], 0.03, 22);
            [[0.98, 0.08, 18], [0.58, 0.42, 12]].forEach(([r, y, count]) => {
                for (let index = 0; index < count; index += 1) { const a = (index / count) * TAU; m.round(x + Math.cos(a) * r, y, z + Math.sin(a) * r, [[0.075, 0], [0.07, 0.17], [0.085, 0.18], [0.085, 0.22], [0, 0.22]], GOLD, 0.3, 8); }
                m.round(x, y, z, [[r + 0.02, 0], [r + 0.02, 0.12], [r - 0.03, 0.12]], ROSE, 0.22, 26);
            });
            m.box(x, 0.64, z, 0.36, 0.2, 0.26, GOLD, 0.3); m.box(x - 0.05, 0.84, z, 0.2, 0.12, 0.18, LIGHT, 0.45);
            [-0.1, 0, 0.1].forEach((side) => m.arch(x + side, 0.66, z, 0, 0.133, 0.07, 0.13, WARM, 1));
        }
        { // HITEC City: round glass towers
            const [x, z] = hitec;
            [[0, 0, 0.36, 1.7], [0.62, 0.42, 0.2, 2.7], [-0.5, 0.45, 0.22, 2.2]].forEach(([dx, dz, r, height]) => {
                m.round(x + dx, 0, z + dz, [[r, 0], [r, height], [r * 0.7, height + 0.05], [0, height + 0.05]], BODY, 0.08, 20);
                for (let y = 0.14; y < height; y += 0.17) m.round(x + dx, y, z + dz, [[r + 0.015, 0], [r + 0.015, 0.055]], [0.95, 0.6, 0.34], 0.1 + dice(y + dx) * 0.45, 20);
                m.round(x + dx, height + 0.05, z + dz, [[0.02, 0], [0.008, 0.5], [0, 0.5]], GOLD, 0.8, 6);
            });
        }
        return new Float32Array(m.data);
    }
    function makePin() {
        const m = model();
        const drop = [[0, 0], [0.05, 0.12]];
        for (let index = 0; index <= 40; index += 1) { const a = -0.95 + (index / 40) * (Math.PI / 2 + 0.95); drop.push([Math.cos(a) * 0.4, 0.98 + Math.sin(a) * 0.4]); }
        m.round(0, 0, 0, drop, [1.0, 0.76, 0.4], 0.42, 30);
        // A plum button on both sides
        [1, -1].forEach((side) => { for (let index = 0; index < 22; index += 1) { const [a, b] = [(index / 22) * TAU, ((index + 1) / 22) * TAU]; const p = (t) => [Math.cos(t) * 0.17 * side, 0.98 + Math.sin(t) * 0.17, side * 0.402]; const mid = [0, 0.98, side * 0.402]; [mid, p(a), p(b)].forEach((q) => m.data.push(...q, 0, 0, side, 0.42, 0.12, 0.26, 0.3)); } });
        return new Float32Array(m.data);
    }
    function makePlane() {
        const m = model();
        const [nose, tail] = [[0, 0.02, 0.62], -0.42];
        const [white, shade] = [[1.0, 0.95, 0.85], [0.95, 0.8, 0.62]];
        [1, -1].forEach((side) => {
            m.face(nose, [side * 0.07, 0.04, tail], [side * 0.46, 0.1, tail], [side * 0.46, 0.1, tail], white, 0.5);
            m.face(nose, [0, -0.2, tail], [side * 0.07, 0.04, tail], [side * 0.07, 0.04, tail], shade, 0.35);
        });
        return new Float32Array(m.data);
    }
    function makeBall() {
        const m = model();
        m.round(0, 0, 0, Array.from({ length: 65 }, (_, index) => { const a = -Math.PI / 2 + (index / 64) * Math.PI; return [Math.cos(a), Math.sin(a)]; }), [1, 1, 1], 0, 96);
        return new Float32Array(m.data);
    }

    // ---------- The land, as golden dots ----------

    async function makeLand(url, home, isSmall) {
        const image = new Image();
        image.src = url;
        await image.decode();
        const canvas = document.createElement("canvas");
        [canvas.width, canvas.height] = [image.naturalWidth, image.naturalHeight];
        const c = canvas.getContext("2d", { willReadFrequently: true });
        c.drawImage(image, 0, 0);
        const { data } = c.getImageData(0, 0, canvas.width, canvas.height);
        const isLand = (lat, lon) => data[(Math.floor(((90 - lat) / 180) * (canvas.height - 1)) * canvas.width + Math.floor(((lon + 180) / 360) * (canvas.width - 1))) * 4] > 127;
        const h = [Math.cos(home[0]) * Math.sin(home[1]), Math.sin(home[0]), Math.cos(home[0]) * Math.cos(home[1])];
        const points = [];
        // x y z, size, r g b, power. Near home there are many more and smaller dots.
        [[isSmall ? 26000 : 46000, 0.0098, -2], [isSmall ? 380000 : 620000, 0.0026, Math.cos(0.2)]].forEach(([count, size, nearest], level) => {
            for (let index = 0; index < count; index += 1) {
                const y = 1 - ((index + 0.5) / count) * 2;
                const flat = Math.sqrt(1 - y * y);
                const a = index * 2.399963;
                const [x, z] = [Math.sin(a) * flat, Math.cos(a) * flat];
                const near = x * h[0] + y * h[1] + z * h[2];
                if (near < nearest) continue;
                const lat = (Math.asin(y) * 180) / Math.PI;
                if (lat < -60 || !isLand(lat, (Math.atan2(x, z) * 180) / Math.PI)) continue;
                const warm = dice(index);
                points.push(x, y, z, size * (0.8 + warm * 0.4), 1, mix(0.68, 0.88, warm), mix(0.36, 0.62, warm), level ? 2 : 1);
            }
        });
        return new Float32Array(points);
    }

    // ---------- Shaders ----------

    const HEAD = "#version 300 es\nprecision highp float;\nprecision highp int;\n";
    const HAZE = "uniform vec3 haze; uniform float fog, time, wave;\nconst vec3 NIGHT = vec3(0.165, 0.031, 0.094);\nconst vec2 MIDDLE = vec2(1.0, 0.3);\n";
    const SHADERS = {
        sky: [`${HEAD}out vec2 p; void main() { p = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0); gl_Position = vec4(p, 0.9999, 1); }`,
            `${HEAD}${HAZE}in vec2 p; uniform vec4 ball; uniform float aspect; out vec4 color;
            void main() {
                vec3 c = mix(vec3(0.20, 0.045, 0.12), vec3(0.09, 0.012, 0.05), clamp(p.y * 0.5 + 0.5, 0.0, 1.0));
                if (ball.z > 0.0) { // warm air around the Earth
                    vec2 q = (p - ball.xy) * vec2(aspect, 1.0);
                    float d = length(q) - ball.z;
                    float side = 0.45 + 0.55 * dot(normalize(q), normalize(vec2(-0.6, 0.8)));
                    c += (vec3(0.95, 0.5, 0.36) * exp(-max(d, 0.0) * 9.0) * 0.62 + vec3(0.6, 0.2, 0.3) * exp(-max(d, 0.0) * 2.6) * 0.36) * side;
                } else c = NIGHT;
                color = vec4(mix(c, haze, fog), 1);
            }`],
        mesh: [`${HEAD}layout(location=0) in vec3 at; layout(location=1) in vec3 side; layout(location=2) in vec3 paint; layout(location=3) in float light;
            uniform mat4 camera, world; out vec3 n, c, w; out float l;
            void main() { vec4 p = world * vec4(at, 1); w = p.xyz; n = mat3(world) * side; c = paint; l = light; gl_Position = camera * p; }`,
            `${HEAD}${HAZE}in vec3 n, c, w; in float l; uniform vec3 eye; uniform int isBall; out vec4 color;
            void main() {
                vec3 m = normalize(n), v = normalize(eye - w);
                if (isBall == 0 && dot(m, v) < 0.0) m = -m;
                vec3 sun = normalize(vec3(-0.55, 0.65, 0.5));
                float day = max(dot(m, sun), 0.0);
                vec3 r;
                if (isBall == 1) {
                    float rim = pow(1.0 - max(dot(m, v), 0.0), 3.2);
                    r = mix(vec3(0.17, 0.035, 0.10), vec3(0.46, 0.15, 0.28), day) + rim * vec3(0.95, 0.5, 0.38) * (0.18 + 0.8 * day);
                } else {
                    r = c * (0.22 + 0.75 * day) * mix(0.75, 1.0, smoothstep(0.0, 0.5, w.y)) + c * l * 1.15;
                    r += vec3(1.0, 0.8, 0.5) * pow(max(dot(normalize(sun + v), m), 0.0), 30.0) * 0.35;
                }
                color = vec4(mix(r, haze, fog), 1);
            }`],
        house: [`${HEAD}layout(location=0) in vec3 at; layout(location=1) in vec3 side; layout(location=4) in vec4 spot; layout(location=5) in vec2 more;
            uniform mat4 camera; out vec3 n, w, inside; out float seed, high;
            void main() {
                high = more.x; seed = more.y;
                vec3 p = vec3(at.x * spot.z + spot.x, at.y * high, at.z * spot.w + spot.y);
                inside = vec3(at.x * spot.z, at.y * high, at.z * spot.w); n = side; w = p; gl_Position = camera * vec4(p, 1);
            }`,
            `${HEAD}${HAZE}in vec3 n, w, inside; in float seed, high; uniform vec3 eye, home; out vec4 color;
            float dice(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 43758.55); }
            void main() {
                float day = max(dot(n, normalize(vec3(-0.55, 0.65, 0.5))), 0.0);
                vec3 wall = mix(vec3(0.33, 0.10, 0.20), vec3(0.52, 0.22, 0.28), seed);
                vec3 r = wall * (0.35 + 0.75 * day) * mix(0.55, 1.0, smoothstep(0.0, 0.5, w.y));
                float near = length(w.xz - home.xz);
                float ring = exp(-pow((near - wave) * 1.3, 2.0)) * step(0.01, wave);
                if (n.y < 0.5) {
                    vec2 q = vec2(abs(n.x) > 0.5 ? inside.z : inside.x, inside.y) / vec2(0.052, 0.062);
                    vec2 cell = fract(q), id = floor(q) + floor(seed * 900.0);
                    float far = smoothstep(26.0, 9.0, length(eye - w));
                    float window = smoothstep(0.14, 0.26, cell.x) * smoothstep(0.88, 0.76, cell.x) * smoothstep(0.2, 0.32, cell.y) * smoothstep(0.86, 0.74, cell.y);
                    float on = step(0.52 - ring * 0.6, dice(id)) * (0.75 + 0.25 * sin(time * 0.7 + dice(id + 3.0) * 40.0));
                    r += mix(vec3(1.0, 0.62, 0.30), vec3(1.0, 0.86, 0.58), dice(id + 7.0)) * mix(0.2, window, far) * on * (0.85 + ring);
                } else r += vec3(0.16, 0.05, 0.06);
                r += vec3(1.0, 0.65, 0.3) * ring * 0.35;
                r = mix(r, NIGHT, smoothstep(8.0, 13.0, length(w.xz - MIDDLE)));
                color = vec4(mix(r, haze, fog), 1);
            }`],
        ground: [`${HEAD}uniform mat4 camera; out vec3 w; out vec2 uv;
            void main() { uv = vec2(gl_VertexID % 2, gl_VertexID / 2); w = vec3(uv.x * 32.0 - 16.0, 0, uv.y * 32.0 - 16.0); gl_Position = camera * vec4(w, 1); }`,
            `${HEAD}${HAZE}in vec3 w; in vec2 uv; uniform sampler2D map; uniform vec3 eye, home; out vec4 color;
            void main() {
                vec3 c = texture(map, uv).rgb;
                float water = smoothstep(0.35, 0.8, c.b - max(c.r, c.g));
                float a = sin(w.x * 21.0 + time * 1.1) + sin(w.z * 27.0 - time * 1.4) + sin((w.x + w.z) * 15.0 + time * 0.8);
                vec3 shine = mix(vec3(0.42, 0.13, 0.25), vec3(0.98, 0.62, 0.42), smoothstep(-2.6, 3.0, a) * 0.75);
                shine += vec3(1.0, 0.85, 0.6) * smoothstep(2.1, 2.9, a) * 0.8;
                c.b = min(c.b, c.r * 0.66 + 0.02); // no blue line around the water
                c = mix(c, shine, water);
                float near = length(w.xz - home.xz);
                // Rings around the pin, and one big wave when a letter arrives
                float pulse = fract(time * 0.35);
                c += vec3(1.0, 0.72, 0.38) * exp(-pow((near - pulse * 1.5) * 16.0, 2.0)) * (1.0 - pulse) * 1.2;
                c += vec3(1.0, 0.62, 0.3) * exp(-near * near * 2.4) * 0.5;
                c += vec3(1.0, 0.7, 0.4) * exp(-pow((near - wave) * 2.2, 2.0)) * step(0.01, wave) * smoothstep(13.0, 4.0, near);
                c = mix(c, NIGHT, smoothstep(8.0, 13.0, length(w.xz - MIDDLE)));
                color = vec4(mix(c, haze, fog), 1);
            }`],
        dots: [`${HEAD}layout(location=0) in vec4 at; layout(location=1) in vec4 paint;
            uniform mat4 camera, world; uniform float scale, fine; uniform vec3 eye; uniform int isGlobe; out vec4 c;
            void main() {
                vec4 p = world * vec4(at.xyz, 1);
                gl_Position = camera * p;
                float power = paint.a;
                float size = at.w;
                if (isGlobe == 1) {
                    vec3 n = normalize(p.xyz), v = normalize(eye - p.xyz);
                    float face = dot(n, v);
                    float day = max(dot(n, normalize(vec3(-0.55, 0.65, 0.5))), 0.0);
                    power = smoothstep(0.02, 0.3, face) * (0.28 + 0.85 * day) * (paint.a > 1.5 ? fine : 1.0 - fine);
                    size *= sqrt(max(face, 0.1));
                }
                gl_PointSize = clamp(size * scale / gl_Position.w, 1.0, 120.0);
                c = vec4(paint.rgb, power);
            }`,
            `${HEAD}${HAZE}in vec4 c; uniform int isGlobe; out vec4 color;
            void main() {
                float d = length(gl_PointCoord - 0.5) * 2.0;
                float shape = isGlobe == 1 ? smoothstep(1.0, 0.72, d) : pow(max(0.0, 1.0 - d), 2.2);
                color = vec4(c.rgb * c.a * shape * (1.0 - fog), 0);
            }`],
    };

    // Returns null when this browser cannot do it.
    window.site.earth = async (canvas, { land, home, isSmall }) => {
        const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance" });
        if (!gl) return null;
        const programs = {};
        Object.entries(SHADERS).forEach(([name, sources]) => {
            const program = gl.createProgram();
            sources.forEach((source, index) => {
                const shader = gl.createShader(index ? gl.FRAGMENT_SHADER : gl.VERTEX_SHADER);
                gl.shaderSource(shader, source);
                gl.compileShader(shader);
                if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(`${name}: ${gl.getShaderInfoLog(shader)}`);
                gl.attachShader(program, shader);
            });
            gl.linkProgram(program);
            if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(`${name}: ${gl.getProgramInfoLog(program)}`);
            const places = {};
            programs[name] = { program, at: (key) => (key in places ? places[key] : (places[key] = gl.getUniformLocation(program, key))) };
        });

        function makeThing(data, parts, stride) { // parts: [[place, length, start], ...]
            const array = gl.createVertexArray();
            gl.bindVertexArray(array);
            const buffer = gl.createBuffer();
            gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
            gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
            parts.forEach(([place, length, start]) => { gl.enableVertexAttribArray(place); gl.vertexAttribPointer(place, length, gl.FLOAT, false, stride * 4, start * 4); });
            return { array, buffer, count: data.length / stride };
        }
        const MESH = [[0, 3, 0], [1, 3, 3], [2, 3, 6], [3, 1, 9]];
        const DOTS = [[0, 4, 0], [1, 4, 4]];
        const things = { ball: makeThing(makeBall(), MESH, 10), landmarks: makeThing(makeLandmarks(), MESH, 10), pin: makeThing(makePin(), MESH, 10), plane: makeThing(makePlane(), MESH, 10) };
        const cube = model();
        cube.box(0, 0, 0, 1, 1, 1, [1, 1, 1]);
        const houses = makeThing(new Float32Array(cube.data), MESH.slice(0, 2), 10);
        const spots = makeHouses(isSmall);
        gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
        gl.bufferData(gl.ARRAY_BUFFER, spots, gl.STATIC_DRAW);
        [[4, 4, 0], [5, 2, 4]].forEach(([place, length, start]) => { gl.enableVertexAttribArray(place); gl.vertexAttribPointer(place, length, gl.FLOAT, false, 24, start * 4); gl.vertexAttribDivisor(place, 1); });
        const landDots = makeThing(await makeLand(land, home, isSmall), DOTS, 8);
        const sparks = makeThing(new Float32Array(8 * 900), DOTS, 8); // changes in every frame
        const empty = gl.createVertexArray();

        const map = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, map);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, paintGround(isSmall ? 2048 : 3072));
        gl.generateMipmap(gl.TEXTURE_2D);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        const smooth = gl.getExtension("EXT_texture_filter_anisotropic");
        if (smooth) gl.texParameterf(gl.TEXTURE_2D, smooth.TEXTURE_MAX_ANISOTROPY_EXT, 8);
        gl.enable(gl.DEPTH_TEST);
        gl.blendFunc(gl.ONE, gl.ONE);

        let shared = null;
        function use(name) {
            const { program, at: place } = programs[name];
            gl.useProgram(program);
            Object.entries(shared).forEach(([key, value]) => {
                const spot = place(key);
                if (!spot) return;
                if (typeof value === "number") gl.uniform1f(spot, value);
                else if (value.length === 16) gl.uniformMatrix4fv(spot, false, value);
                else if (value.length === 4) gl.uniform4fv(spot, value);
                else gl.uniform3fv(spot, value);
            });
            return place;
        }
        function mesh(thing, world, isBall = 0) {
            const place = use("mesh");
            gl.uniformMatrix4fv(place("world"), false, world);
            gl.uniform1i(place("isBall"), isBall);
            gl.bindVertexArray(thing.array);
            gl.drawArrays(gl.TRIANGLES, 0, thing.count);
        }
        function dots(thing, world, isGlobe, count = thing.count) {
            if (!count) return;
            const place = use("dots");
            gl.uniformMatrix4fv(place("world"), false, world);
            gl.uniform1i(place("isGlobe"), isGlobe);
            gl.enable(gl.BLEND);
            gl.depthMask(false);
            if (isGlobe) gl.disable(gl.DEPTH_TEST); // the shader hides the dots behind the Earth
            gl.bindVertexArray(thing.array);
            gl.drawArrays(gl.POINTS, 0, count);
            gl.depthMask(true);
            gl.enable(gl.DEPTH_TEST);
            gl.disable(gl.BLEND);
        }
        const still = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);

        return {
            PLACES,
            ROADS,
            // scene: camera, eye, time, haze, fog, wave, home, scale, aspect, ball, fine, sparks (numbers),
            //        globe: matrix or null, pin: matrix, plane: matrix or null
            draw({ globe, pin, plane, sparks: list, ...rest }) {
                shared = rest;
                gl.viewport(0, 0, canvas.width, canvas.height);
                gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
                use("sky");
                gl.bindVertexArray(empty);
                gl.depthMask(false);
                gl.drawArrays(gl.TRIANGLES, 0, 3);
                gl.depthMask(true);
                if (globe) {
                    mesh(things.ball, globe, 1);
                    dots(landDots, globe, 1);
                } else {
                    use("ground");
                    gl.bindVertexArray(empty);
                    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
                    use("house");
                    gl.bindVertexArray(houses.array);
                    gl.drawArraysInstanced(gl.TRIANGLES, 0, houses.count, spots.length / 6);
                    mesh(things.landmarks, still);
                    mesh(things.pin, pin);
                    if (plane) mesh(things.plane, plane);
                }
                gl.bindBuffer(gl.ARRAY_BUFFER, sparks.buffer);
                gl.bufferSubData(gl.ARRAY_BUFFER, 0, list);
                dots(sparks, still, 0, list.length / 8);
            },
        };
    };
})();
