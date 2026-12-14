// Shared animation setup for every page. header.js and later files use window.site.
(() => {
    const hasGsap = Boolean(window.gsap && window.ScrollTrigger);
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");

    window.site = {
        // False when GSAP did not load, or the person turned animation off.
        canAnimate: () => hasGsap && !reduced.matches,
        lenis: null,
    };
    if (!hasGsap) return;

    gsap.registerPlugin(ScrollTrigger);
    gsap.defaults({ ease: "power3.out", duration: 0.6 });

    // Smooth scrolling, only when animation is allowed.
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
        if (!window.Lenis) return undefined;
        const lenis = new Lenis({ anchors: true });
        const raf = (time) => lenis.raf(time * 1000);
        lenis.on("scroll", ScrollTrigger.update);
        gsap.ticker.add(raf);
        gsap.ticker.lagSmoothing(0);
        window.site.lenis = lenis;

        return () => {
            gsap.ticker.remove(raf);
            lenis.destroy();
            window.site.lenis = null;
        };
    });
})();
