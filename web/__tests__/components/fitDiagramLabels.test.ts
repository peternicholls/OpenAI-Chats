import { expect, it, vi } from "vitest";
import { fitDiagramLabels } from "@/charts/fitDiagramLabels";

it("measures labels within their own shapes and preserves short and uncontained text", () => {
    const context = { font: "", measureText: (t: string) => ({ width: t.length * 7 }) };
    const spy = vi
        .spyOn(HTMLCanvasElement.prototype, "getContext")
        .mockReturnValue(context as unknown as CanvasRenderingContext2D);
    try {
        const svg =
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 160">' +
            '<rect x="25" y="20" width="150" height="40"/><circle cx="240" cy="45" r="26"/>' +
            '<g font-size="12" text-anchor="middle"><text x="100" y="46">A label that exceeds the box width</text>' +
            '<text x="240" y="48">Networks</text><text x="100" y="30">Short</text>' +
            '<text x="100" y="100">Outside the shape</text></g></svg>';
        const src = "data:image/svg+xml;base64," + btoa(svg);
        const fitted = fitDiagramLabels(src);
        const nodes = new DOMParser()
            .parseFromString(atob(fitted.split(",")[1]), "image/svg+xml")
            .querySelectorAll("text");
        expect(Number(nodes[0].getAttribute("textLength"))).toBeCloseTo(127.5);
        expect(nodes[1].hasAttribute("textLength")).toBe(true);
        expect(nodes[2].hasAttribute("textLength")).toBe(false);
        expect(nodes[3].hasAttribute("textLength")).toBe(false);
        expect(fitDiagramLabels(fitted)).toBe(fitted);
    } finally {
        spy.mockRestore();
    }
});
