export const sections = [
    ["/", "ChatGPT", "Read your conversations"],
    ["/codex", "Codex", "Explore your coding sessions"],
    ["/files", "Files", "Browse exported attachments"],
    ["/records", "Archive records", "Browse related export records"],
    ["/statistics", "Statistics", "Overview of your conversations"],
    ["/finance", "Finance", "Review payments and invoices"],
    ["/settings", "Settings", "Adjust archive preferences"],
];

export function hasChatSidebar(pathname: string) {
    return !sections.some(([href]) => href === pathname && href !== "/" && href !== "/settings");
}
