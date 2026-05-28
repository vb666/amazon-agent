() => {
    const results = [];
    const els = document.querySelectorAll("[data-asin]");
    for (const el of els) {
        const asin = el.getAttribute("data-asin");
        if (!asin || asin.length !== 10) continue;
        const titleEl = el.querySelector("h2");
        if (!titleEl) continue;
        const title = titleEl.textContent.trim();
        if (!title) continue;
        let price = 0;
        const priceEl = el.querySelector(".a-price .a-offscreen");
        if (priceEl) {
            price = parseFloat(priceEl.textContent.replace(/[$,]/g, "")) || 0;
        }
        let rating = 0;
        const ratingEl = el.querySelector("[aria-label]");
        if (ratingEl) {
            const label = ratingEl.getAttribute("aria-label") || "";
            const m = label.match(/(\d+\.?\d*)/);
            if (m) rating = parseFloat(m[1]);
        }
        let reviewCount = 0;
        const reviewEls = el.querySelectorAll(".a-size-base");
        for (const re of reviewEls) {
            const text = re.textContent.trim().replace(/[,]/g, "");
            if (/^\d+$/.test(text) && parseInt(text) > 0) {
                reviewCount = parseInt(text);
                break;
            }
        }
        results.push({asin, title: title.substring(0, 200), price, rating, review_count: reviewCount});
        if (results.length >= 5) break;
    }
    return results;
}
