import type { Parent, Root } from "mdast";

const colors: Record<string, string> = {
    success: "bg-emerald-600/10 text-emerald-800 dark:bg-[#04b84c]/15 dark:text-[#04b84c]",
    warning: "bg-amber-500/15 text-amber-900 dark:text-amber-300",
    danger: "bg-red-500/10 text-red-800 dark:text-red-400",
    info: "bg-blue-500/10 text-blue-800 dark:text-blue-300",
    secondary: "bg-muted text-muted-foreground",
};

export function badgeClasses(color?: string | null) {
    const tone = color && Object.hasOwn(colors, color) ? colors[color] : colors.secondary;
    return `inline-block w-fit max-w-full rounded-full px-[0.55em] align-middle text-xs leading-5 font-medium wrap-normal ${tone}`;
}

// Only replace the exact inline HTML/text/HTML triple. Markdown code, other
// HTML, and the surrounding list, emphasis and table structure stay intact.
export function remarkTranscriptBadges() {
    function visit(parent: Parent) {
        const nodes = parent.children;
        for (let i = 0; i < nodes.length; i++) {
            const node = nodes[i];
            if ("children" in node) visit(node);
            if (node.type !== "html") continue;
            const open = /^<badge(?: color="(success|warning|danger|info|secondary)")?>$/.exec(node.value);
            const label = nodes[i + 1];
            const close = nodes[i + 2];
            if (
                !open ||
                label?.type !== "text" ||
                !/^[^<>\r\n]{1,160}$/.test(label.value) ||
                close?.type !== "html" ||
                close.value !== "</badge>"
            )
                continue;
            nodes.splice(i, 3, {
                type: "text",
                value: label.value,
                data: {
                    hName: "span",
                    hProperties: {
                        className: badgeClasses(open[1]).split(" "),
                        dataBadge: open[1] ?? "secondary",
                    },
                },
            });
        }
    }
    return (tree: Root) => visit(tree);
}
