// All header animation and menus.
(() => {
    const { canAnimate } = window.site;
    const header = document.getElementById("site-header");
    const main = document.getElementById("content");
    const footer = document.getElementById("site-footer");
    const hasMouse = matchMedia("(hover: hover) and (pointer: fine)");

    // ---------- Dropdowns: the big menus and the user menu ----------

    let openItem = null; // { button, panel }

    function openPanel(button, panel) {
        if (openItem?.panel === panel) return;
        const isSwitch = Boolean(openItem);
        closePanel(true);
        openItem = { button, panel };
        button.setAttribute("aria-expanded", "true");
        header.classList.add("is-open");
        panel.hidden = false;
        if (!canAnimate()) return;

        const sheet = panel.firstElementChild;
        const rows = panel.querySelectorAll("[data-stagger]");
        if (panel.classList.contains("mega")) {
            // The sheet comes down like a curtain. The box and the sheet move in
            // opposite directions, so the text inside stays in its place.
            const curtain = { duration: isSwitch ? 0.01 : 0.65, ease: "expo.out", overwrite: true };
            gsap.fromTo(panel, { yPercent: -100 }, { yPercent: 0, ...curtain });
            gsap.fromTo(sheet, { yPercent: 100 }, { yPercent: 0, ...curtain });
        } else {
            gsap.fromTo(panel, { opacity: 0, y: -10 }, { opacity: 1, y: 0, duration: 0.3, overwrite: true });
        }
        gsap.fromTo(
            rows,
            { opacity: 0, y: 34 },
            { opacity: 1, y: 0, duration: 0.7, ease: "expo.out", stagger: { amount: 0.3 }, delay: isSwitch ? 0 : 0.08, overwrite: true, clearProps: "transform,opacity" },
        );
    }

    function closePanel(isFast = false) {
        if (!openItem) return;
        const { button, panel } = openItem;
        openItem = null;
        button.setAttribute("aria-expanded", "false");
        header.classList.remove("is-open");
        if (isFast || !canAnimate()) {
            if (window.gsap) gsap.killTweensOf([panel, panel.firstElementChild]);
            panel.hidden = true;
            return;
        }
        const hide = () => { panel.hidden = true; };
        if (panel.classList.contains("mega")) {
            const curtain = { duration: 0.4, ease: "power3.in", overwrite: true };
            gsap.to(panel, { yPercent: -100, ...curtain, onComplete: hide });
            gsap.to(panel.firstElementChild, { yPercent: 100, ...curtain });
        } else {
            gsap.to(panel, { opacity: 0, y: -10, duration: 0.2, overwrite: true, onComplete: hide });
        }
    }

    function setUpDropdown(box, button, panel, opensOnHover) {
        let timer;
        button.addEventListener("click", () => {
            if (openItem?.panel === panel) closePanel();
            else openPanel(button, panel);
        });
        box.addEventListener("focusout", (event) => {
            // A click on an empty place has no relatedTarget. The document click handles it.
            if (event.relatedTarget && !box.contains(event.relatedTarget) && openItem?.panel === panel) closePanel();
        });
        if (!opensOnHover) return;
        box.addEventListener("pointerenter", (event) => {
            if (event.pointerType !== "mouse") return;
            clearTimeout(timer);
            timer = setTimeout(() => openPanel(button, panel), openItem ? 60 : 120);
        });
        box.addEventListener("pointerleave", (event) => {
            if (event.pointerType !== "mouse") return;
            clearTimeout(timer);
            timer = setTimeout(() => { if (openItem?.panel === panel) closePanel(); }, 180);
        });
    }

    document.querySelectorAll("[data-mega]").forEach((item) => {
        setUpDropdown(item, item.querySelector(".mega-toggle"), item.querySelector(".mega"), true);
    });
    const userMenu = document.getElementById("user-menu");
    if (userMenu) setUpDropdown(userMenu, userMenu.querySelector(".user-button"), document.getElementById("user-panel"), false);

    document.addEventListener("click", (event) => {
        const isLink = event.target.closest(".mega a");
        if (openItem && (isLink || !openItem.panel.parentElement.contains(event.target))) closePanel();
    });

    // ---------- Mobile menu ----------

    const hamburger = document.getElementById("hamburger");
    const mobileMenu = document.getElementById("mobile-menu");
    const [top, middle, bottom] = hamburger.children;
    let isMobileOpen = false;

    function setMobileMenu(isOpen, isFast = false) {
        if (isOpen === isMobileOpen) return;
        isMobileOpen = isOpen;
        hamburger.setAttribute("aria-expanded", String(isOpen));
        main.inert = isOpen;
        footer.inert = isOpen;
        document.body.style.overflow = isOpen ? "hidden" : "";
        if (isOpen) window.site.lenis?.stop();
        else window.site.lenis?.start();

        if (!canAnimate()) {
            hamburger.classList.toggle("is-x", isOpen);
            mobileMenu.hidden = !isOpen;
            return;
        }

        gsap.to(top, { y: isOpen ? 8 : 0, rotation: isOpen ? 45 : 0, duration: 0.35, overwrite: true });
        gsap.to(middle, { opacity: isOpen ? 0 : 1, scaleX: isOpen ? 0 : 1, duration: 0.25, overwrite: true });
        gsap.to(bottom, { y: isOpen ? -8 : 0, rotation: isOpen ? -45 : 0, duration: 0.35, overwrite: true });

        gsap.killTweensOf(mobileMenu);
        if (isOpen) {
            mobileMenu.hidden = false;
            gsap.fromTo(mobileMenu, { opacity: 0 }, { opacity: 1, duration: 0.25 });
            gsap.fromTo(
                mobileMenu.querySelectorAll("[data-reveal]"),
                { opacity: 0, y: 70 },
                { opacity: 1, y: 0, duration: 0.9, ease: "expo.out", stagger: 0.06, delay: 0.08, overwrite: true },
            );
        } else if (isFast) {
            mobileMenu.hidden = true;
        } else {
            gsap.to(mobileMenu, { opacity: 0, duration: 0.2, onComplete: () => { mobileMenu.hidden = true; } });
        }
    }

    hamburger.addEventListener("click", () => setMobileMenu(!isMobileOpen));
    mobileMenu.addEventListener("click", (event) => {
        if (event.target.closest("a")) setMobileMenu(false);
    });
    mobileMenu.querySelectorAll(".mobile-toggle").forEach((button) => {
        const list = document.getElementById(button.getAttribute("aria-controls"));
        button.addEventListener("click", () => {
            list.hidden = !list.hidden;
            button.setAttribute("aria-expanded", String(!list.hidden));
            if (list.hidden || !canAnimate()) return;
            gsap.fromTo(list.querySelectorAll("p, li"), { opacity: 0, x: -14 }, { opacity: 1, x: 0, duration: 0.4, stagger: { amount: 0.2 }, overwrite: true });
        });
    });
    matchMedia("(min-width: 1240px)").addEventListener("change", () => {
        setMobileMenu(false, true);
        closePanel(true);
    });

    document.addEventListener("keydown", (event) => {
        if (event.key !== "Escape") return;
        if (isMobileOpen) {
            setMobileMenu(false);
            hamburger.focus();
        } else if (openItem) {
            const { button, panel } = openItem;
            if (panel.contains(document.activeElement)) button.focus();
            closePanel();
        }
    });

    // ---------- Scroll: glass, hide and show ----------

    const updateGlass = () => header.classList.toggle("is-scrolled", window.scrollY > 12);
    window.addEventListener("scroll", updateGlass, { passive: true });
    updateGlass();

    document.documentElement.classList.remove("intro");
    if (!window.gsap || !window.ScrollTrigger) return;

    // The bar follows the scroll of the person, so it also works with reduced motion.
    gsap.to("#scroll-progress", {
        scaleX: 1,
        ease: "none",
        scrollTrigger: { start: 0, end: "max", scrub: true },
    });

    let isHidden = false;
    function hideHeader(shouldHide) {
        if (shouldHide === isHidden) return;
        isHidden = shouldHide;
        gsap.to(header, { yPercent: shouldHide ? -100 : 0, duration: shouldHide ? 0.35 : 0.5, overwrite: true });
    }
    ScrollTrigger.create({
        start: 0,
        end: "max",
        onUpdate(self) {
            const isBusy = openItem || isMobileOpen || header.contains(document.activeElement);
            hideHeader(canAnimate() && !isBusy && self.direction === 1 && self.scroll() > 160);
        },
    });
    header.addEventListener("focusin", () => hideHeader(false));

    if (!canAnimate()) return;

    // ---------- First load ----------

    // On the home page, the header waits for the big hands.
    const wait = document.body.classList.contains("home") && window.scrollY < 10 ? 1.5 : 0.1;
    gsap.from("#site-header [data-intro]", { opacity: 0, y: -24, duration: 0.8, delay: wait, stagger: { each: 0.05, from: "center" }, clearProps: "transform,opacity" });

    const logo = document.getElementById("logo");
    const shine = logo.querySelector(".logo-shine");
    if (shine) setUpLogo(logo, shine, wait);
    // ---------- Magnetic button ----------

    document.querySelectorAll("[data-magnetic]").forEach((area) => {
        const button = area.firstElementChild;
        const moveX = gsap.quickTo(button, "x", { duration: 0.4 });
        const moveY = gsap.quickTo(button, "y", { duration: 0.4 });
        area.addEventListener("pointermove", (event) => {
            if (!hasMouse.matches || !canAnimate()) return;
            const box = area.getBoundingClientRect();
            moveX((event.clientX - box.left - box.width / 2) * 0.3);
            moveY((event.clientY - box.top - box.height / 2) * 0.4);
        });
        area.addEventListener("pointerleave", () => {
            moveX(0);
            moveY(0);
        });
    });

    // ---------- Logo ----------

    function setUpLogo(box, shineBox, delay) {
        const name = shineBox.parentElement;
        const text = shineBox.firstElementChild;
        const [left, right, third] = box.querySelectorAll(".logo-mark svg");

        function join(start) {
            const motion = { duration: 0.9, delay: start, ease: "expo.out" };
            gsap.fromTo(left, { xPercent: -26, opacity: 0 }, { xPercent: 0, opacity: 1, ...motion });
            gsap.fromTo(right, { xPercent: 26, opacity: 0 }, { xPercent: 0, opacity: 1, ...motion });
            gsap.fromTo(third, { xPercent: -40, opacity: 0 }, { xPercent: 0, opacity: 1, ...motion, delay: start + 0.2 });
            // The window goes right and the text inside goes left, so the bright
            // text stays exactly over the name.
            const width = name.offsetWidth;
            const from = -shineBox.offsetWidth;
            const slide = { duration: 1.1, delay: start + 0.5, ease: "power1.inOut" };
            gsap.set(shineBox, { opacity: 1 });
            gsap.fromTo(shineBox, { x: from }, { x: width, ...slide, onComplete: () => gsap.set(shineBox, { opacity: 0 }) });
            gsap.fromTo(text, { x: -from }, { x: -width, ...slide });
        }
        gsap.from(name, { opacity: 0, duration: 0.6, delay: delay + 0.4 });
        join(delay);
        box.addEventListener("pointerenter", () => {
            if (!gsap.isTweening(shineBox) && canAnimate()) join(0);
        });
    }
})();
