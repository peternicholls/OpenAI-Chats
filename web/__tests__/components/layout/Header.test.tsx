import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { Header } from "@/components/layout/Header";

vi.mock("next/link", () => ({
    default: ({ children, href, ...props }: React.AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) => (
        <a href={href} {...props}>
            {children}
        </a>
    ),
}));

vi.mock("next/navigation", () => ({ usePathname: () => "/" }));

const sidebarState = {
    setMobileOpen: vi.fn(),
};

vi.mock("@/components/layout/SidebarUiContext", () => ({
    useSidebarUi: () => sidebarState,
}));

describe("Header", () => {
    it("offers archive navigation and theme switching", () => {
        render(<Header />);

        expect(screen.getByRole("button", { name: "ChatGPT" })).toBeVisible();
        expect(screen.getByRole("button", { name: /Toggle light/ })).toBeVisible();
        expect(screen.getByRole("link", { name: "ChatGPT Archive" })).toHaveAttribute("href", "/");
    });
});
