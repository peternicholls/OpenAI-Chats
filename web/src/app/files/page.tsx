"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowUp, File, Folder } from "lucide-react";
import { api } from "@/services/api";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

function TextPreview({ name, size }: { name: string; size: number }) {
    const [offset, setOffset] = useState(0);
    const { data, isError } = useQuery({
        queryKey: ["archive", "text", name, offset],
        queryFn: ({ signal }) => api.archiveText(name, offset, signal),
        enabled: size > 0,
    });
    if (!size) return <p>This file is empty.</p>;
    return (
        <>
            {size > 65536 && <div className="flex items-center gap-2 text-sm">
                <Button variant="outline" disabled={!offset} onClick={() => setOffset(offset - 65536)}>Previous</Button>
                {1 + offset / 65536} of {Math.ceil(size / 65536)}
                <Button variant="outline" disabled={offset + 65536 >= size} onClick={() => setOffset(offset + 65536)}>Next</Button>
            </div>}
            <pre key={offset} aria-label="File contents" className="min-h-52 overflow-auto rounded-lg bg-muted p-4 text-xs whitespace-pre-wrap wrap-anywhere">
                {isError ? "Could not read this file." : data ?? "Reading file…"}
            </pre>
        </>
    );
}

function Preview({ name, size }: { name: string; size: number }) {
    const [failed, setFailed] = useState(false);
    const src = api.archiveFileUrl(name, true);
    if (/\.(json|txt|md|csv|html)$/i.test(name)) {
        return <TextPreview name={name} size={size} />;
    }
    if (failed || !/\.(png|jpe?g|gif|webp|dat)$/i.test(name)) return <p>No preview available.</p>;
    // The server validates raster signatures, including images with a .dat suffix.
    // eslint-disable-next-line @next/next/no-img-element
    return <img alt={name} src={src} onError={() => setFailed(true)} className="min-h-0 max-w-full object-contain" />;
}

export default function FilesPage() {
    const { data, isError } = useQuery({ queryKey: ["archive", "files"], queryFn: () => api.archiveFiles() });
    const [folder, setFolder] = useState("");
    const [search, setSearch] = useState("");
    const [selected, select] = useState("");
    const [limit, setLimit] = useState(100);
    function navigate(path: string) {
        setFolder(path);
        setSearch("");
        select("");
        setLimit(100);
    }
    if (!data) return <p>{isError ? "Could not read the export manifest." : "Loading files…"}</p>;
    const paths = Object.keys(data);
    const entries = [...new Set(paths.filter(path => path.startsWith(folder))
        .map(path => path.slice(folder.length).replace(/\/.*$/, "/")))]
        .filter(name => name.toLowerCase().includes(search.toLowerCase()))
        .sort((a, b) => Number(b.endsWith("/")) - Number(a.endsWith("/")) || a.localeCompare(b));
    return (
        <div className="grid h-full min-w-0 gap-6 md:grid-cols-[minmax(18rem,32%)_minmax(0,1fr)]">
            <section className="flex min-h-0 min-w-0 flex-col gap-3 max-md:max-h-72">
                <h1 className="text-xl font-semibold">Export files ({paths.length.toLocaleString()})</h1>
                {folder && <Button variant="outline" onClick={() => navigate(folder.replace(/[^/]+\/$/, ""))}>
                    <ArrowUp /> <span className="truncate">{folder}</span>
                </Button>}
                <Input aria-label="Search this folder" placeholder="Search this folder" value={search}
                    onChange={e => { setSearch(e.target.value); setLimit(100); }} />
                <div key={folder + search} className="overflow-auto">
                    {!entries.length && <p>{paths.length ? "No matching files." : "No export manifest found. Check the archive directory in Settings."}</p>}
                    {entries.slice(0, limit).map(name => {
                        const directory = name.endsWith("/");
                        const Icon = directory ? Folder : File;
                        return (
                            <button key={name} title={name} aria-pressed={selected === folder + name}
                                className="flex w-full items-center gap-2 rounded-lg p-3 text-sm hover:bg-muted aria-pressed:bg-accent"
                                onClick={() => directory ? navigate(folder + name) : select(folder + name)}>
                                <Icon className="size-4 shrink-0" /><span className="truncate">{name}</span>
                            </button>
                        );
                    })}
                    {limit < entries.length && <Button variant="outline" onClick={() => setLimit(limit + 100)}>Show more</Button>}
                </div>
            </section>
            {selected ? (
                <section className="flex min-h-0 min-w-0 flex-col gap-4">
                    <h2 className="font-semibold wrap-anywhere">{selected}</h2>
                    <div className="flex items-center gap-4 text-sm">
                        <a className="underline" href={api.archiveFileUrl(selected)} download>Download file</a>
                        {data[selected].toLocaleString()} bytes
                    </div>
                    <Preview key={selected} name={selected} size={data[selected]} />
                </section>
            ) : <p className="self-center text-center text-muted-foreground">Select a file to preview or download.</p>}
        </div>
    );
}
