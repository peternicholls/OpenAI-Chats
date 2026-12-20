const prefix = "data:image/svg+xml;base64,";

function number(el: Element, key: string, fallback = NaN) {
    const raw = el.getAttribute(key);
    return raw === null ? fallback : Number(raw);
}

// Find a label's own node rather than a larger panel behind the node.
function labelSpace(shape: Element, x: number, y: number, size: number) {
    const top = y - size * 0.8,
        bottom = y + size * 0.2;
    if (shape.localName === "rect") {
        const left = number(shape, "x", 0),
            edge = number(shape, "y", 0);
        const width = number(shape, "width"),
            height = number(shape, "height");
        if (Math.abs(left + width / 2 - x) > 1 || top < edge || bottom > edge + height) return Infinity;
        return width - 2 * Math.min(size, width * 0.075) - 2 * Math.abs(left + width / 2 - x);
    }
    const cx = number(shape, "cx", 0),
        cy = number(shape, "cy", 0);
    const rx = number(shape, "rx", number(shape, "r")),
        ry = number(shape, "ry", number(shape, "r"));
    if (Math.abs(cx - x) > 1 || Math.abs(cy - y) > 0.5 * ry) return Infinity;
    const dy = Math.max(Math.abs(top - cy), Math.abs(bottom - cy));
    if (dy >= ry) return Infinity;
    return 2 * (rx * Math.sqrt(1 - (dy / ry) ** 2) - Math.abs(cx - x) - Math.min(size * 0.45, rx * 0.13));
}

/** Measure the actual font in the browser. Input must already be a validated static
 * SVG image. The detached document is never inserted into the page. */
export function fitDiagramLabels(src: string): string {
    if (typeof document === "undefined" || !src.startsWith(prefix) || src.length > 250000) return src;
    const xml = atob(src.slice(prefix.length));
    if (!xml.includes("<text") || !/<(?:rect|circle|ellipse)\b/.test(xml)) return src;
    const decoded = new TextDecoder().decode(Uint8Array.from(xml, (c) => c.charCodeAt(0)));
    const doc = new DOMParser().parseFromString(decoded, "image/svg+xml");
    if (doc.documentElement.localName !== "svg" || doc.querySelector("parsererror")) return src;
    const shapes = Array.from(doc.querySelectorAll("rect,circle,ellipse")).filter(
        (s) => !s.closest("defs,marker,[transform]"),
    );
    if (!shapes.length) return src;
    const ctx = document.createElement("canvas").getContext("2d");
    if (!ctx) return src;
    let changed = false;
    for (const el of doc.querySelectorAll("text")) {
        if (el.children.length || el.closest("defs,marker,[transform]") || el.hasAttribute("textLength"))
            continue;
        const inherited = (key: string) => el.closest("[" + key + "]")?.getAttribute(key);
        if (inherited("text-anchor") !== "middle") continue;
        const size = Number(inherited("font-size")),
            x = number(el, "x"),
            y = number(el, "y");
        if (!(size > 0) || ![x, y, size].every(Number.isFinite)) continue;
        const space = Math.min(...shapes.map((s) => labelSpace(s, x, y, size)).filter((n) => n > 0));
        if (!Number.isFinite(space)) continue;
        ctx.font = `${inherited("font-weight") ?? "normal"} ${size}px ${inherited("font-family") ?? "system-ui, sans-serif"}`;
        const label = el.textContent?.trim() ?? "";
        const measured = ctx.measureText(label).width;
        if (measured <= space) continue;
        // Adjust just this label, preserving its centre and all connectors.
        el.setAttribute("font-size", String(+((size * space) / measured).toFixed(3)));
        el.setAttribute("textLength", String(+space.toFixed(3)));
        el.setAttribute("lengthAdjust", "spacingAndGlyphs");
        changed = true;
    }
    if (!changed) return src;
    const bytes = new TextEncoder().encode(new XMLSerializer().serializeToString(doc.documentElement));
    return prefix + btoa(Array.from(bytes, (b) => String.fromCharCode(b)).join(""));
}
