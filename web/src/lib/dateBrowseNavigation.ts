const DATE_BROWSE_RETURN_TO_KEY = "dateBrowseReturnTo";

function reportStorageUnavailable(error: unknown): void {
    if (!(error instanceof DOMException) || !["SecurityError", "QuotaExceededError"].includes(error.name)) {
        throw error;
    }

    console.warn("Date browsing could not access session storage.", error.name);
}

export function rememberBrowseLocation(location: string): void {
    try {
        window.sessionStorage.setItem(DATE_BROWSE_RETURN_TO_KEY, location);
    } catch (error) {
        reportStorageUnavailable(error);
    }
}

export function readRememberedBrowseLocation(): string | null {
    try {
        return sanitizeReturnTo(window.sessionStorage.getItem(DATE_BROWSE_RETURN_TO_KEY));
    } catch (error) {
        reportStorageUnavailable(error);
        return null;
    }
}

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