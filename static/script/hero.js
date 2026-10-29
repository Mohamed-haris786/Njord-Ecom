(function () {
    /* 1. Home quote rotator */
    var quote = document.getElementById("nordic-quote");
    if (quote) {
        var quotes = [
            "Claim Njord’s gold, shape your destiny.",
            "Trade winds favor the bold.",
            "Secure your realm’s true treasure.",
            "Awaiting ships bring boundless wealth.",
            "Ignite your future with sacred cargo."
        ];
        var qi = 0;
        setInterval(function () {
            quote.style.opacity = 0;
            setTimeout(function () {
                qi = (qi + 1) % quotes.length;
                quote.textContent = quotes[qi];
                quote.style.opacity = 1;
            }, 500);
        }, 5000);
    }

    /* 2. Scroll reveal: cards mella eri varum (oru dhadava) */
    var sel = ".product-card, .category-card, .cat-block, .order-card, .cart-row, " +
              ".cat-hero, .product-detail-layout, .cart-summary, .home-categories h2";
    var items = document.querySelectorAll(sel);
    items.forEach(function (el, i) {
        el.classList.add("reveal");
        el.style.setProperty("--d", (i % 6) * 70 + "ms");   // stagger
    });
    if ("IntersectionObserver" in window) {
        var io = new IntersectionObserver(function (entries) {
            entries.forEach(function (e) {
                if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
            });
        }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
        items.forEach(function (el) { io.observe(el); });
    } else {
        items.forEach(function (el) { el.classList.add("in"); });
    }

    /* 3. Navbar: scroll pannina sinnadhu aagum */
    var nav = document.querySelector(".njord-navbar");
    function onScroll() { if (nav) nav.classList.toggle("is-scrolled", window.scrollY > 20); }
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });

    /* 4. Messages 4 second-la mella fade aagi poidum */
    document.querySelectorAll(".flash, .message").forEach(function (m) {
        setTimeout(function () {
            m.style.transition = "opacity .6s ease, transform .6s ease";
            m.style.opacity = "0";
            m.style.transform = "translateY(-8px)";
        }, 4000);
    });
})();