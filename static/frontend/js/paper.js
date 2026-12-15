// The 3D engine of the story book: pages that bend, paper that stands up, soft
// shadows and paper birds. It only draws. about.js decides what and when.
(() => {
    // Every shape is made from the number of its points, so there are no model files.
    const SHAPES = `
    uniform mat4 world;
    uniform int shape;          // 0 paper, 1 page, 2 floor, 3 bird, 4 box
    uniform vec3 size;          // page: width, depth, turn (0 to PI)
    uniform float bend, time, flock;
    out vec2 uv;
    out vec3 place, normal, inside;
    out float tint;
    const float PI = 3.14159265;
    float dice(float n) { return fract(sin(n * 127.1) * 43758.5453); }

    vec2 corner(int id) { return vec2(id == 1 || id == 2 || id == 4 ? 1.0 : 0.0, id == 2 || id == 4 || id == 5 ? 1.0 : 0.0); }

    void shapeIt() {
        vec3 p, n;
        uv = vec2(0); inside = vec3(0, 1, 0); tint = 0.0;
        if (shape == 0) {
            uv = corner(gl_VertexID % 6);
            p = vec3(uv.x - 0.5, uv.y, 0.0);
            n = vec3(0, 0, 1);
        } else if (shape == 1) {
            vec2 c = corner(gl_VertexID % 6);
            float s = (float(gl_VertexID / 6) + c.x) / 28.0;
            float curl = -bend * sin(size.z), start = size.z + bend * 0.32 * sin(size.z);
            float now = start + curl * s;
            vec2 q = abs(curl) < 0.001 ? vec2(cos(start), sin(start)) * s
                : vec2(sin(now) - sin(start), cos(start) - cos(now)) / curl;
            p = vec3(q * size.x, (0.5 - c.y) * size.y);
            n = vec3(-sin(now), cos(now), 0);
            uv = vec2(s, c.y);
        } else if (shape == 2) {
            uv = corner(gl_VertexID % 6);
            p = vec3((uv.x - 0.5) * 90.0, 0, (0.5 - uv.y) * 90.0);
            n = vec3(0, 1, 0);
        } else if (shape == 3) {
            float me = float(gl_InstanceID);
            float a = dice(me + 1.0), b = dice(me + 7.3), c = dice(me + 13.7);
            float life = fract(a + time * (0.035 + b * 0.03));
            float born = smoothstep(0.0, 0.12, life) * smoothstep(0.0, 0.35, flock * 1.5 - a * 0.5);
            float turn = b * 6.283 + life * (3.0 + c * 3.0);
            float wide = 0.5 + sqrt(life) * (3.4 + c * 5.5);
            float flap = sin(time * (7.0 + c * 5.0) + me) * 0.75 + 0.15;
            int part = gl_VertexID / 3, point = gl_VertexID % 3;
            vec3 q;
            if (part < 2) { // two wings
                float sideway = part == 0 ? 1.0 : -1.0;
                q = point == 0 ? vec3(0, 0, 0.34) : point == 1 ? vec3(0, 0, -0.26) : vec3(sideway * cos(flap) * 0.82, sin(flap) * 0.82, -0.12);
            } else if (part == 2) { // body
                q = point == 0 ? vec3(0, 0.02, 0.36) : point == 1 ? vec3(0, -0.2, -0.02) : vec3(0, 0.02, -0.3);
            } else if (part == 3) { // neck and head
                q = point == 0 ? vec3(0, 0.0, 0.2) : point == 1 ? vec3(0, -0.08, 0.1) : vec3(0, 0.26, 0.62);
            } else { // tail
                q = point == 0 ? vec3(0, 0.0, -0.12) : point == 1 ? vec3(0, -0.06, -0.2) : vec3(0, 0.3, -0.66);
            }
            q *= (0.42 + c * 0.55) * born;
            float face = -turn;
            mat3 yaw = mat3(cos(face), 0, -sin(face), 0, 1, 0, sin(face), 0, cos(face));
            p = yaw * q + vec3(cos(turn) * wide, 0.2 + life * life * 5.0 + life * 5.5, sin(turn) * wide * 0.8);
            n = yaw * normalize(vec3(part == 0 ? -sin(flap) : part == 1 ? sin(flap) : 1.0, part < 2 ? cos(flap) : 0.0, 0.0));
            tint = c;
        } else {
            int f = gl_VertexID / 6;
            vec2 c = corner(gl_VertexID % 6) - 0.5;
            float s = f % 2 == 0 ? 0.5 : -0.5;
            p = f < 2 ? vec3(c.x, s, -c.y) : f < 4 ? vec3(s, c.y, c.x) : vec3(c, s);
            n = (f < 2 ? vec3(0, 1, 0) : f < 4 ? vec3(1, 0, 0) : vec3(0, 0, 1)) * sign(s);
            uv = c + 0.5;
            inside = n;
        }
        vec4 w = world * vec4(p, 1.0);
        place = w.xyz;
        normal = mat3(world) * n;
    }`;

    const VERTEX = `#version 300 es
    precision highp float;
    precision highp int;
    uniform mat4 camera, lamp;
    out vec4 shade;
    ${SHAPES}
    void main() {
        shapeIt();
        shade = lamp * vec4(place, 1.0);
        gl_Position = camera * vec4(place, 1.0);
    }`;

    const FRAGMENT = `#version 300 es
    precision highp float;
    precision highp int;
    precision highp sampler2DShadow;
    in vec2 uv;
    in vec3 place, normal, inside;
    in vec4 shade;
    in float tint;
    uniform int shape, look;    // look: 0 picture, 1 one color, 2 page edges, 3 cover
    uniform sampler2D front, back;
    uniform sampler2DShadow shadows;
    uniform vec3 color, sky, eye, sunAt;
    uniform float base, time;
    out vec4 result;

    float light() {
        vec3 q = shade.xyz * 0.5 + 0.5;
        if (any(lessThan(q, vec3(0))) || any(greaterThan(q, vec3(1)))) return 1.0;
        float sum = 0.0;
        for (int x = -2; x <= 2; x++) for (int y = -2; y <= 2; y++)
            sum += texture(shadows, vec3(q.xy + vec2(x, y) * 0.0011, q.z - 0.0016));
        return sum / 25.0;
    }
    float grain(vec2 p) { return fract(sin(dot(floor(p), vec2(12.9898, 78.233))) * 43758.5453); }

    void main() {
        vec3 n = normalize(normal), view = normalize(eye - place);
        if (dot(n, view) < 0.0) n = -n;
        vec4 c = vec4(color, 1.0);
        float gold = 0.0;

        if (shape == 0) {
            c = texture(front, uv);
            if (c.a < 0.5) discard;
            c.rgb /= c.a;
            if (look == 1) c.rgb = color; // the layers behind are plain paper
            if (!gl_FrontFacing) c.rgb = mix(c.rgb, vec3(0.97, 0.9, 0.8), 0.75);
        } else if (shape == 1) {
            // The same sheet: one picture above, one picture below.
            bool isUp = gl_FrontFacing;
            c = isUp ? texture(front, vec2(0.5 + uv.x * 0.5, uv.y)) : texture(back, vec2(0.5 - uv.x * 0.5, uv.y));
            c.rgb *= 1.0 - 0.38 * exp(-uv.x * 16.0); // darker in the middle of the book
        } else if (shape == 2) {
            float s = light();
            float far = smoothstep(16.0, 5.0, length(place.xz));
            result = vec4(sky * mix(1.0, mix(0.66, 1.03, s), far), 1.0);
            return;
        } else if (shape == 3) {
            c.rgb = tint < 0.45 ? vec3(1.0, 0.95, 0.85) : tint < 0.8 ? vec3(0.96, 0.77, 0.45) : vec3(0.91, 0.52, 0.45);
        } else if (look == 2) {
            float line = fract(place.y * 70.0);
            c.rgb = vec3(0.97, 0.90, 0.78) * (0.86 + 0.14 * step(0.35, line));
        } else if (look == 3) {
            if (inside.y > 0.5) { c = texture(front, vec2(uv.x, uv.y)); gold = smoothstep(0.45, 0.7, c.r); }
            else if (inside.y < -0.5) c = texture(back, vec2(0.5 - uv.x * 0.5, uv.y));
        }

        float facing = max(dot(n, sunAt), 0.0);
        float lit = min(light(), smoothstep(0.0, 0.25, facing)) * (0.78 + 0.22 * facing);
        float ground = shape == 0 ? smoothstep(-0.25, 0.9, place.y - base) : 1.0; // dark where paper meets the page
        vec3 shadow = vec3(0.60, 0.45, 0.50), sunny = vec3(1.08, 1.06, 1.03);
        vec3 rgb = c.rgb * mix(shadow, sunny, lit) * mix(0.76, 1.0, ground);
        rgb *= 0.975 + 0.05 * grain(uv * 420.0);
        vec3 halfway = normalize(sunAt + view);
        float shine = pow(max(dot(n, halfway), 0.0), 18.0);
        rgb += gold * (shine * 0.55 + 0.35 * exp(-pow((fract(uv.x * 0.45 + uv.y * 0.3 - time * 0.13) - 0.5) * 9.0, 2.0))) * vec3(1.0, 0.85, 0.55);
        result = vec4(rgb, 1.0);
    }`;

    const SHADOW_VERTEX = `#version 300 es
    precision highp float;
    precision highp int;
    uniform mat4 lamp;
    ${SHAPES}
    void main() { shapeIt(); gl_Position = lamp * vec4(place, 1.0); }`;
    const SHADOW_FRAGMENT = `#version 300 es
    precision highp float;
    precision highp int;
    in vec2 uv;
    uniform int shape;
    uniform sampler2D front;
    void main() { if (shape == 0 && texture(front, uv).a < 0.5) discard; }`;

    const POINTS = [6, 168, 6, 15, 36];
    const MAP = 2048;

    function makeProgram(gl, vertex, fragment) {
        const program = gl.createProgram();
        [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]].forEach(([type, source]) => {
            const shader = gl.createShader(type);
            gl.shaderSource(shader, source);
            gl.compileShader(shader);
            if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(shader));
            gl.attachShader(program, shader);
        });
        gl.linkProgram(program);
        if (!gl.getProgramParameter(program, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(program));
        const places = {};
        return { program, at: (name) => (name in places ? places[name] : (places[name] = gl.getUniformLocation(program, name))) };
    }

    // Returns null when this browser cannot do it.
    window.site.paper = (canvas) => {
        const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance" });
        if (!gl) return null;
        const main = makeProgram(gl, VERTEX, FRAGMENT);
        const dark = makeProgram(gl, SHADOW_VERTEX, SHADOW_FRAGMENT);
        gl.bindVertexArray(gl.createVertexArray());

        const map = gl.createTexture();
        gl.activeTexture(gl.TEXTURE2);
        gl.bindTexture(gl.TEXTURE_2D, map);
        gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, MAP, MAP);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        const frame = gl.createFramebuffer();
        gl.bindFramebuffer(gl.FRAMEBUFFER, frame);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, map, 0);
        gl.drawBuffers([gl.NONE]);
        gl.activeTexture(gl.TEXTURE0);

        const smooth = gl.getExtension("EXT_texture_filter_anisotropic");
        function makePicture(source) {
            const texture = gl.createTexture();
            gl.bindTexture(gl.TEXTURE_2D, texture);
            gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
            gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, source);
            gl.generateMipmap(gl.TEXTURE_2D);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
            if (smooth) gl.texParameterf(gl.TEXTURE_2D, smooth.TEXTURE_MAX_ANISOTROPY_EXT, 8);
            return texture;
        }
        const empty = makePicture(new ImageData(new Uint8ClampedArray([255, 255, 255, 255]), 1, 1));
        const SHAPE = { paper: 0, page: 1, floor: 2, bird: 3, box: 4 };
        const LOOK = { picture: 0, plain: 1, edges: 2, cover: 3 };
        gl.enable(gl.DEPTH_TEST);

        function drawAll({ program, at }, things, scene, isShadow) {
            gl.useProgram(program);
            gl.uniformMatrix4fv(at("lamp"), false, scene.lamp);
            gl.uniform1f(at("time"), scene.time);
            gl.uniform1f(at("flock"), scene.flock);
            gl.uniform1i(at("front"), 0);
            if (!isShadow) {
                gl.uniformMatrix4fv(at("camera"), false, scene.camera);
                gl.uniform1i(at("back"), 1);
                gl.uniform1i(at("shadows"), 2);
                gl.uniform3fv(at("sky"), scene.sky);
                gl.uniform3fv(at("eye"), scene.eye);
                gl.uniform3fv(at("sunAt"), scene.sunAt);
            }
            things.forEach((thing) => {
                if (isShadow && thing.shape === "floor") return;
                const shape = SHAPE[thing.shape];
                gl.uniform1i(at("shape"), shape);
                gl.uniformMatrix4fv(at("world"), false, thing.world);
                gl.uniform3fv(at("size"), thing.size || [0, 0, 0]);
                gl.uniform1f(at("bend"), thing.bend || 0);
                gl.activeTexture(gl.TEXTURE0);
                gl.bindTexture(gl.TEXTURE_2D, thing.front || empty);
                if (!isShadow) {
                    gl.activeTexture(gl.TEXTURE1);
                    gl.bindTexture(gl.TEXTURE_2D, thing.back || empty);
                    gl.uniform1i(at("look"), LOOK[thing.look || "picture"]);
                    gl.uniform3fv(at("color"), thing.color || [1, 1, 1]);
                    gl.uniform1f(at("base"), thing.base || 0);
                }
                gl.drawArraysInstanced(gl.TRIANGLES, 0, POINTS[shape], thing.count || 1);
            });
        }

        return {
            makePicture,
            // scene: { things, camera, lamp, eye, sunAt, sky, time, flock }
            draw(scene) {
                gl.bindFramebuffer(gl.FRAMEBUFFER, frame);
                gl.viewport(0, 0, MAP, MAP);
                gl.activeTexture(gl.TEXTURE2);
                gl.bindTexture(gl.TEXTURE_2D, null); // it cannot be read while we draw on it
                gl.clear(gl.DEPTH_BUFFER_BIT);
                drawAll(dark, scene.things, scene, true);
                gl.bindFramebuffer(gl.FRAMEBUFFER, null);
                gl.viewport(0, 0, canvas.width, canvas.height);
                gl.activeTexture(gl.TEXTURE2);
                gl.bindTexture(gl.TEXTURE_2D, map);
                gl.clearColor(...scene.sky, 1);
                gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
                drawAll(main, scene.things, scene, false);
            },
        };
    };
})();
