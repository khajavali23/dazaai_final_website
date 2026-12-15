// The 3D engine of the Services page: one WebGL draw call for thousands of tiles.
// It knows nothing about the page. It moves every tile from shape A to shape B.
//
// A shape is a Float32Array with 12 numbers for each tile:
// x, y, z, turn | width, height, 0, picture (-1 = gold foil) | u, v, width, height in the picture
(() => {
    const LIFTS = 6;

    const VERTEX = `#version 300 es
    precision highp float;
    layout(location=0) in vec3 corner;
    layout(location=1) in vec3 side;
    layout(location=2) in vec4 seed;
    layout(location=3) in vec4 a0; layout(location=4) in vec4 a1; layout(location=5) in vec4 a2;
    layout(location=6) in vec4 b0; layout(location=7) in vec4 b1; layout(location=8) in vec4 b2;
    uniform mat4 view, matA, matB;
    uniform float part, time, mode, scatter;
    uniform vec2 silk, tunnel;      // for A and B
    uniform vec3 pointer;           // x, y, power
    uniform vec2 ratio;             // width / height of A and B
    uniform vec4 rectA[${LIFTS}], moveA[${LIFTS}], rectB[${LIFTS}], moveB[${LIFTS}];
    out vec3 uvA, uvB, normal, world;
    out float blend, edge;
    flat out float rnd;
    const float PI = 3.14159265;

    vec3 spin(vec3 v, vec3 axis, float angle) {
        float c = cos(angle), s = sin(angle);
        return v * c + cross(axis, v) * s + axis * dot(axis, v) * (1.0 - c);
    }

    void place(vec4 p, vec4 s, vec4 t, vec3 cube, vec3 face, mat4 mat, float wave, float flow, float wide,
               vec4 rects[${LIFTS}], vec4 moves[${LIFTS}], out vec3 center, out vec3 off, out vec3 n) {
        center = p.xyz;
        float grow = 1.0;
        for (int i = 0; i < ${LIFTS}; i++) {
            vec4 r = rects[i];
            if (r.z > 0.0 && t.x > r.x && t.x < r.x + r.z && t.y > r.y && t.y < r.y + r.w) {
                vec2 mid = vec2((r.x + r.z * 0.5 - 0.5) * wide, 0.5 - r.y - r.w * 0.5);
                grow = moves[i].w;
                center.xy = mid + (center.xy - mid) * grow + moves[i].xy;
                center.z += moves[i].z;
            }
        }
        off = cube * vec3(s.xy, min(s.x, s.y) * 0.8) * grow;
        n = face;
        if (wave > 0.0) {
            vec2 q = center.xy * 2.2;
            float a = q.x * 1.3 + time * 0.8, b = q.y * 2.1 - time * 0.6 + q.x * 0.5, c = (q.x - q.y) * 2.7 + time * 1.1;
            center.z += wave * (sin(a) * 0.12 + sin(b) * 0.08 + sin(c) * 0.03);
            vec2 slope = wave * 2.2 * vec2(cos(a) * 0.156 + cos(b) * 0.04 + cos(c) * 0.081, cos(b) * 0.168 - cos(c) * 0.081);
            slope += wave * (seed.xy - 0.5) * 0.35; // like sequins: no two are equal
            off.z += dot(off.xy, slope);
            n = normalize(n + vec3(-slope * n.z, dot(slope, n.xy)));
        }
        if (flow > 0.0) center.z = mod(center.z + time * 1.6, 46.0) - 32.0;
        float c = cos(p.w), d = sin(p.w);
        mat3 yaw = mat3(c, 0, -d, 0, 1, 0, d, 0, c);
        center = (mat * vec4(center, 1.0)).xyz;
        off = mat3(mat) * yaw * off;
        n = normalize(mat3(mat) * yaw * n);
    }

    void main() {
        bool isTurn = mode > 1.5, isFlip = mode < 0.5;
        // In a turn, the picture lies on its side at the end, so the corners change too.
        vec3 cornerB = isTurn ? vec3(-corner.y, corner.x, corner.z) : corner;
        vec3 sideB = isTurn ? vec3(-side.y, side.x, side.z) : side;
        vec3 ca, oa, na, cb, ob, nb;
        place(a0, a1, a2, corner, side, matA, silk.x, tunnel.x, ratio.x, rectA, moveA, ca, oa, na);
        place(b0, b1, b2, cornerB, sideB, matB, silk.y, tunnel.y, ratio.y, rectB, moveB, cb, ob, nb);

        float wait = isFlip ? (a2.x * 0.7 + a2.y * 0.3) : isTurn ? seed.x * 0.12 : seed.x * 0.5 + a2.y * 0.5;
        float room = isTurn ? 0.14 : 0.5;
        float e = clamp((part - wait * room) / (1.0 - room), 0.0, 1.0);
        e = e * e * (3.0 - 2.0 * e);
        float air = sin(PI * e);
        vec3 wild = normalize(seed.xyz - 0.5 + 0.001);
        vec3 center, off, n;

        if (isTurn) {
            float back = -PI * 0.5, now = PI * 0.5 * e;
            vec3 z = vec3(0, 0, 1);
            center = spin(mix(ca, spin(cb, z, back), e), z, now);
            off = spin(mix(oa, spin(ob, z, back), e), z, now);
            n = spin(mix(na, spin(nb, z, back), e), z, now);
            float loose = step(0.62, seed.w);
            center += air * loose * (wild * 4.5 + vec3(0, 0, 3.5 * seed.y));
            off = spin(off, wild, loose * e * PI * 2.0);
            n = spin(n, wild, loose * e * PI * 2.0);
        } else {
            center = mix(ca, cb, e);
            off = mix(oa, ob, e);
            n = normalize(mix(na, nb, e) + 0.0001);
            if (isFlip) {
                vec3 axis = normalize(mat3(matA) * vec3(0.25, 1, 0));
                float angle = (e < 0.5 ? e : e - 1.0) * PI;
                off = spin(off, axis, angle);
                n = spin(n, axis, angle);
                center += normalize(mat3(matA) * vec3(0, 0, 1)) * air * (1.1 + seed.y * 0.9);
            } else {
                // The storm: around once, out of the screen, and some tiles pass your face.
                center += air * (wild * vec3(6.5, 4.5, 6.0) * (0.35 + seed.w) + vec3(0, 0, 3.0));
                center = spin(center, normalize(vec3(0.15, 1, 0.1)), e * PI * 2.0);
                float rounds = PI * 2.0 * (1.0 + floor(seed.y * 3.0)) * e;
                off = spin(off, wild, rounds);
                n = spin(n, wild, rounds);
            }
        }

        // First load: the tiles fall in from everywhere.
        float far = clamp(scatter * 1.6 - seed.w * 0.6, 0.0, 1.0);
        center += far * (wild * 16.0 + vec3(0, 9, 6));
        off = spin(off, wild, far * 9.0);
        n = spin(n, wild, far * 9.0);

        // The mouse brushes over the tiles.
        vec2 away = center.xy - pointer.xy;
        float touch = exp(-dot(away, away) * 1.1) * pointer.z;
        vec3 hinge = normalize(vec3(-away.y, away.x, 0.0) + 0.0001);
        off = spin(off, hinge, touch * 1.1);
        n = spin(n, hinge, touch * 1.1);
        center.z += touch * 0.9;

        world = center + off;
        normal = n;
        uvA = vec3(a2.xy + corner.xy * vec2(a2.z, -a2.w), a1.w);
        uvB = vec3(b2.xy + cornerB.xy * vec2(b2.z, -b2.w), b1.w);
        blend = isFlip ? step(0.5, e) : smoothstep(0.35, 0.65, e);
        edge = 1.0 - abs(side.z);
        rnd = seed.z;
        gl_Position = view * vec4(world, 1.0);
        if (a1.x + b1.x == 0.0) gl_Position = vec4(2, 2, 2, 1);
    }`;

    const FRAGMENT = `#version 300 es
    precision highp float;
    precision highp sampler2DArray;
    in vec3 uvA, uvB, normal, world;
    in float blend, edge;
    flat in float rnd;
    uniform sampler2DArray pictures;
    uniform float eye;
    out vec4 color;

    void main() {
        vec3 n = normalize(normal);
        vec3 look = normalize(vec3(0, 0, eye) - world);
        vec3 lamp = normalize(vec3(-0.35, 0.75, 0.75));
        float facing = max(dot(n, look), 0.0);
        float shine = pow(max(dot(reflect(-lamp, n), look), 0.0), 14.0);

        vec3 foil = mix(vec3(0.30, 0.07, 0.18), vec3(0.80, 0.50, 0.24), smoothstep(0.35, 1.0, rnd));
        foil = foil * (0.25 + 0.75 * facing) + vec3(1.0, 0.80, 0.50) * shine * 0.95;

        vec4 a = texture(pictures, vec3(uvA.xy, max(uvA.z, 0.0)));
        vec4 b = texture(pictures, vec3(uvB.xy, max(uvB.z, 0.0)));
        float lit = 0.3 + 0.7 * smoothstep(0.0, 0.85, facing);
        a = uvA.z < -0.5 ? vec4(foil, 1) : vec4(a.rgb / max(a.a, 0.01) * lit, a.a);
        b = uvB.z < -0.5 ? vec4(foil, 1) : vec4(b.rgb / max(b.a, 0.01) * lit, b.a);
        vec4 mixed = mix(a, b, blend);
        if (mixed.a < 0.5) discard;

        vec3 gold = mix(vec3(0.42, 0.20, 0.16), vec3(0.97, 0.78, 0.48), 0.25 + 0.75 * max(dot(n, lamp), 0.0));
        vec3 result = mix(mixed.rgb, gold, step(0.5, edge));
        result = mix(vec3(0.07, 0.01, 0.04), result, exp(-max(-world.z - 4.0, 0.0) * 0.085)); // far = dark
        color = vec4(result, 1.0);
    }`;

    function compile(gl, type, source) {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
        return shader;
    }

    // A small box: 6 sides, 2 triangles each. [corner, side] for every point.
    function makeBox() {
        const points = [];
        for (let axis = 0; axis < 3; axis += 1) {
            [-1, 1].forEach((sign) => {
                const order = [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]];
                if (sign < 0) order.reverse();
                order.forEach(([p, q]) => {
                    const corner = [0, 0, 0];
                    const side = [0, 0, 0];
                    corner[axis] = sign / 2;
                    corner[(axis + 1) % 3] = p / 2;
                    corner[(axis + 2) % 3] = q / 2;
                    side[axis] = sign;
                    points.push(...corner, ...side);
                });
            });
        }
        return new Float32Array(points);
    }

    // Returns null when this browser cannot do it.
    window.site.tiles = (canvas, { count, pictures, size, shapes }) => {
        const gl = canvas.getContext("webgl2", { alpha: true, antialias: true, powerPreference: "high-performance" });
        if (!gl) return null;

        const program = gl.createProgram();
        gl.attachShader(program, compile(gl, gl.VERTEX_SHADER, VERTEX));
        gl.attachShader(program, compile(gl, gl.FRAGMENT_SHADER, FRAGMENT));
        gl.linkProgram(program);
        if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
        gl.useProgram(program);

        const places = {};
        const at = (name) => (places[name] ??= gl.getUniformLocation(program, name));

        function makeBuffer(data) {
            const buffer = gl.createBuffer();
            gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
            gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
            return buffer;
        }
        function read(index, length, stride, offset, perTile) {
            gl.enableVertexAttribArray(index);
            gl.vertexAttribPointer(index, length, gl.FLOAT, false, stride * 4, offset * 4);
            gl.vertexAttribDivisor(index, perTile ? 1 : 0);
        }
        makeBuffer(makeBox());
        read(0, 3, 6, 0, false);
        read(1, 3, 6, 3, false);
        makeBuffer(Float32Array.from({ length: count * 4 }, Math.random));
        read(2, 4, 4, 0, true);
        const buffers = shapes.map(makeBuffer);
        function useShape(shape, first) {
            gl.bindBuffer(gl.ARRAY_BUFFER, buffers[shape]);
            for (let index = 0; index < 3; index += 1) read(first + index, 4, 12, index * 4, true);
        }

        gl.bindTexture(gl.TEXTURE_2D_ARRAY, gl.createTexture());
        gl.texStorage3D(gl.TEXTURE_2D_ARRAY, Math.floor(Math.log2(size)) + 1, gl.RGBA8, size, size, Math.max(1, pictures));
        gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        const smooth = gl.getExtension("EXT_texture_filter_anisotropic");
        if (smooth) gl.texParameterf(gl.TEXTURE_2D_ARRAY, smooth.TEXTURE_MAX_ANISOTROPY_EXT, 8);
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);

        gl.enable(gl.DEPTH_TEST);
        gl.enable(gl.CULL_FACE);
        gl.clearColor(0, 0, 0, 0);

        const lifts = { A: new Float32Array(LIFTS * 8), B: new Float32Array(LIFTS * 8) };
        function setLifts(name, list = []) {
            const data = lifts[name].fill(0);
            list.slice(0, LIFTS).forEach(({ rect, move }, index) => {
                data.set(rect, index * 4);
                data.set(move, (LIFTS + index) * 4);
            });
            gl.uniform4fv(at(`rect${name}`), data.subarray(0, LIFTS * 4));
            gl.uniform4fv(at(`move${name}`), data.subarray(LIFTS * 4));
        }

        return {
            setPicture(index, source) {
                gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, index, size, size, 1, gl.RGBA, gl.UNSIGNED_BYTE, source);
                gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
            },
            // a, b: { shape, matrix, silk, tunnel, ratio, lifts }
            draw({ a, b, part, mode, time, scatter, pointer, view, eye }) {
                gl.viewport(0, 0, canvas.width, canvas.height);
                gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
                useShape(a.shape, 3);
                useShape(b.shape, 6);
                gl.uniformMatrix4fv(at("view"), false, view);
                gl.uniformMatrix4fv(at("matA"), false, a.matrix);
                gl.uniformMatrix4fv(at("matB"), false, b.matrix);
                gl.uniform1f(at("part"), part);
                gl.uniform1f(at("mode"), mode);
                gl.uniform1f(at("time"), time);
                gl.uniform1f(at("scatter"), scatter);
                gl.uniform1f(at("eye"), eye);
                gl.uniform2f(at("silk"), a.silk || 0, b.silk || 0);
                gl.uniform2f(at("tunnel"), a.tunnel || 0, b.tunnel || 0);
                gl.uniform2f(at("ratio"), a.ratio || 1, b.ratio || 1);
                gl.uniform3fv(at("pointer"), pointer);
                setLifts("A", a.lifts);
                setLifts("B", b.lifts);
                gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, count);
            },
        };
    };
})();
