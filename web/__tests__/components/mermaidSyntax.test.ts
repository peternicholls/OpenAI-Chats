import { describe, expect, it } from "vitest";
import { supportedDiagram } from "@/components/conversations/TranscriptMermaid";

describe("bounded Mermaid syntax", () => {
    it.each(["flowchart TD", "flowchart LR", "graph TB", "graph RL", "flowchart BT"])(
        "supports %s and two-way links",
        (header) => {
            expect(supportedDiagram(header + '\n A[(Store)] <-->|"Data — feedback"| B[Review]')).toBe(true);
        },
    );
    it.each([
        'A --> B\nclick A "https://example.org"',
        "A[</script>]",
        "A[<img src=x>]",
        "A[<br/>]",
        "A --> B\n%%{init: {}}%%",
        "A --> B\nclassDef x fill:red",
        "A --> B\n---",
    ])("blocks active or non-allowlisted syntax", (body) => {
        expect(supportedDiagram("flowchart TD\n" + body)).toBe(false);
    });
    it("keeps limits on reverse edges and input size", () => {
        expect(supportedDiagram("flowchart TD\nA" + " <--> A".repeat(81))).toBe(false);
        expect(supportedDiagram("flowchart TD\nA[" + "a".repeat(4096) + "]")).toBe(false);
    });
});
