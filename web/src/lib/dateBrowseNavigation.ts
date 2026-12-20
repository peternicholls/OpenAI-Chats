export const DATE_BROWSE_RETURN_TO_KEY = "dateBrowseReturnTo";

export function buildBrowseLocation(pathname: string, queryString?: string): string {
    if (!queryString) {
        return pathname;
    }

    return `${pathname}?${queryString}`;
}

export function sanitizeReturnTo(value?: string | null): string | null {
    if (!value || !value.startsWith("/") || value.startsWith("//")) {
        return null;
    }

    const [pathname] = value.split("?");
    if (pathname === "/date" || pathname.startsWith("/date/")) {
        return null;
    }

    return value;
}

export function getBrowseDestinationLabel(returnTo?: string | null): string {
    const sanitized = sanitizeReturnTo(returnTo) || "/";
    const [pathname] = sanitized.split("?");

    if (pathname.startsWith("/search")) {
        return "Search";
    }

    if (pathname.startsWith("/favorites")) {
        return "Favorites";
    }

    if (pathname.startsWith("/settings")) {
        return "Settings";
    }

    if (pathname.startsWith("/import")) {
        return "Import";
    }

    return "Conversations";
}