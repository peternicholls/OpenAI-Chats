"use client";

import type { ReactNode } from "react";
import { Dialog, DropdownMenu } from "radix-ui";
import { Download, Ellipsis, Maximize2, Table2, ChartColumn, X } from "lucide-react";
import styles from "./charts.module.css";

export function saveImage(url: string, name: string) {
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    link.click();
}

export function FigureTools({
    title,
    download,
    expanded,
    table,
    toggleTable,
    extra,
    inline = false,
    dark,
}: {
    title: string;
    download: () => void;
    expanded?: ReactNode;
    table?: boolean;
    toggleTable?: () => void;
    extra?: ReactNode;
    inline?: boolean;
    dark?: boolean;
}) {
    const downloadText = "Download as image";
    return (
        <div className={styles.tools} data-inline={inline}>
            <button type="button" title={downloadText} aria-label={downloadText} onClick={download}>
                <Download size={16} />
            </button>
            {expanded && (
                <Dialog.Root>
                    <Dialog.Trigger title="Enlarge" aria-label="Enlarge">
                        <Maximize2 size={16} />
                    </Dialog.Trigger>
                    <Dialog.Portal>
                        <Dialog.Overlay className={styles.backdrop} />
                        <Dialog.Content data-dark={dark} className={styles.dialog} aria-describedby={undefined}>
                            <header>
                                <Dialog.Title>{title}</Dialog.Title>
                                <Dialog.Close aria-label="Close">
                                    <X size={18} />
                                </Dialog.Close>
                            </header>
                            {expanded}
                        </Dialog.Content>
                    </Dialog.Portal>
                </Dialog.Root>
            )}
            <DropdownMenu.Root>
                <DropdownMenu.Trigger aria-label="Chart options" title="Chart options">
                    <Ellipsis size={18} />
                </DropdownMenu.Trigger>
                <DropdownMenu.Portal>
                    <DropdownMenu.Content data-dark={dark} align="end" sideOffset={5} className={styles.menu}>
                        {toggleTable && (
                            <DropdownMenu.Item onSelect={toggleTable}>
                                {table ? <ChartColumn size={16} /> : <Table2 size={16} />}
                                {table ? "View as chart" : "View as table"}
                            </DropdownMenu.Item>
                        )}
                        <DropdownMenu.Item onSelect={download}>
                            <Download size={16} />
                            {downloadText}
                        </DropdownMenu.Item>
                        {extra}
                    </DropdownMenu.Content>
                </DropdownMenu.Portal>
            </DropdownMenu.Root>
        </div>
    );
}
