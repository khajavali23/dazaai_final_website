// Shared by the Staffing and Training pages. The scroll moves a camera from one
// stop to the next. Each page only draws its own world.
//
// window.site.journey({
//     track:  the tall element that gives the scroll length,
//     stops:  [{ element, index, kind }, ...],
//     scroll: { kind: [scroll to get there, scroll to look at it] }, 1 = one screen,
//     view:   { camera: 0, ... } the numbers that the scroll changes,
//     draw:   draws the view,
//     extend: (story, stop, look) => {} adds more movement to a stop (optional),
// })
(() => {
    window.site.journey = ({ track, stops, scroll, view, draw, extend }) => {
        const { clamp } = gsap.utils;
        const story = gsap.timeline({ paused: true, onUpdate: draw });
        const places = []; // the time when the camera is exactly at each stop

        stops.forEach((stop, index) => {
            const [travel, look] = scroll[stop.kind];
            // While you look, the camera still moves a little. So it never feels frozen.
            const slow = index === stops.length - 1 ? 0 : 0.045;
            if (index) story.to(view, { camera: index - slow, duration: travel, ease: "power2.inOut" });
            places.push(story.duration() + look * (stop.lookAt ?? 0.5));
            story.to(view, { camera: index + slow, duration: look, ease: "none" });
            extend?.(story, stop, look);
        });
        track.style.height = `${(story.duration() + 1) * 100}vh`;

        const trigger = ScrollTrigger.create({
            trigger: track,
            start: "top top",
            end: "bottom bottom",
            animation: story,
            scrub: 0.7,
            onRefresh: draw,
        });
        draw();

        // ---------- Links fly to a stop ----------

        function flyTo(stop, isFast) {
            const top = trigger.start + (trigger.end - trigger.start) * (places[stop.index] / story.duration());
            const { lenis } = window.site;
            if (!lenis) {
                window.scrollTo(0, top);
                return;
            }
            const far = Math.abs(top - window.scrollY) / window.innerHeight;
            lenis.scrollTo(top, isFast ? { immediate: true, force: true } : { duration: clamp(1, 2.6, far * 0.35), force: true });
        }

        // The id can be on the stop, or on something inside it.
        function findStop(hash) {
            const target = hash.length > 1 && document.getElementById(decodeURIComponent(hash.slice(1)));
            return target && stops.find((stop) => stop.element.contains(target));
        }

        document.addEventListener("click", (event) => {
            const link = event.target.closest("a[href*='#']");
            if (!link || link.pathname !== location.pathname) return;
            const stop = findStop(link.hash);
            if (!stop) return;
            event.preventDefault();
            history.replaceState(null, "", link.hash);
            // A moment later, so it wins over the normal link scrolling.
            setTimeout(() => flyTo(stop), 0);
        });
        // Opened from another page, like /staffing/#bulk-hiring
        window.addEventListener("load", () => {
            const stop = findStop(location.hash);
            if (stop) setTimeout(() => { flyTo(stop, true); trigger.getTween?.()?.progress(1); }, 60);
        });
        // The address changed on this page, for example with the Back button.
        window.addEventListener("hashchange", () => {
            const stop = findStop(location.hash);
            if (stop) setTimeout(() => flyTo(stop, true), 0);
        });

        // Keyboard: Tab can go to a button that is still far away. Fly to it.
        stops.forEach((stop) => stop.element.addEventListener("focusin", (event) => {
            if (event.target.matches(":focus-visible")) flyTo(stop, true);
        }));
    };
})();
