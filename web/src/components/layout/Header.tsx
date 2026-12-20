"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Check, ChevronDown, Menu, Moon, Sun, CloudSun } from "lucide-react";
import { useTheme } from "next-themes";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem } from "@/components/ui/dropdown-menu";
import { useSidebarUi } from "@/components/layout/SidebarUiContext";

import { sections, hasChatSidebar } from "./archiveSections";

export function Header() {
    const { setMobileOpen } = useSidebarUi();
    const { theme, setTheme } = useTheme();
    const pathname = usePathname();
    const current = sections.find(([href]) => href === pathname) ?? sections[0];

    return (
        <header className="shrink-0 border-b">
            <div className="flex h-14 items-center gap-2 px-3 md:h-[4.375rem] md:px-10">
                <Button variant="ghost" size="icon" onClick={() => setMobileOpen(true)}
                    aria-label="Open navigation" className={hasChatSidebar(pathname) ? "md:hidden" : "hidden"}>
                    <Menu />
                </Button>
                <Link href="/" title="Return to the conversation browser" className="flex items-center gap-3 font-semibold tracking-tight">
                    <svg viewBox="-12 -12 24 24" className="size-6" fill="none" stroke="currentColor" strokeWidth="1.4" aria-hidden="true">
                        {[0, 60, 120, 180, 240, 300].map(angle => (
                            <path key={angle} transform={`rotate(${angle})`} d="M-3.6 2.08V-5.1A5.7 5.7 0 0 1 7.74-5.97" />
                        ))}
                    </svg>
                    ChatGPT Archive
                </Link>
                <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" className="ml-auto text-muted-foreground" aria-label="Choose theme">
                            <Sun className="theme-icon-light" aria-hidden="true" />
                            <CloudSun className="theme-icon-soft" aria-hidden="true" />
                            <Moon className="theme-icon-dark" aria-hidden="true" />
                        </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                        {([["light", "Light"], ["soft", "Soft"], ["dark", "Dark"], ["system", "System"]] as const).map(([value, label]) => (
                            <DropdownMenuItem key={value} onSelect={() => setTheme(value)}>
                                <span className="flex-1">{label}</span>
                                {theme === value && <Check />}
                            </DropdownMenuItem>
                        ))}
                    </DropdownMenuContent>
                </DropdownMenu>
            </div>
            <nav aria-label="Archive sections" className="flex h-12 items-center border-t bg-(--sidebar-surface) px-3">
                <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                        <Button variant="ghost" className="gap-2 px-2 text-lg data-[state=open]:bg-accent">
                            {current[1]} <ChevronDown className="text-muted-foreground" />
                        </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="start" className="w-60 rounded-2xl p-1 shadow-lg">
                        {sections.map(([href, name, description]) => (
                            <DropdownMenuItem key={href} asChild className="rounded-xl p-2">
                                <Link href={href} aria-current={current[0] === href ? "page" : undefined}>
                                    <span className="flex-1 font-medium">{name}
                                        <span className="block text-xs font-normal text-muted-foreground">{description}</span>
                                    </span>
                                    {current[0] === href && <Check />}
                                </Link>
                            </DropdownMenuItem>
                        ))}
                    </DropdownMenuContent>
                </DropdownMenu>
            </nav>
        </header>
    );
}
