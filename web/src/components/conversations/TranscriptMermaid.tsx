import { useEffect, useRef, useState } from "react";
import { mermaidTheme } from "./mermaidTheme";
import { FigureTools, saveImage } from "./FigureTools";
import { DropdownMenuItem } from "@/components/ui/dropdown-menu";
import { useTheme } from "next-themes";

export function supportedDiagram(source: string) {
    if (source.length > 4096 || source.split("\n").length > 64) return false;
    const flow = /^(?:flowchart|graph)[ \t]+(?:TD|TB|BT|LR|RL)[ \t]*\r?\n/.test(source);
    if (!flow && !/^(sequenceDiagram|stateDiagram-v2|erDiagram|gantt|mindmap)\r?\n/.test(source)) return false;

    // Exempt bidirectional connectors only during validation. Pass the original
    // edge to Mermaid so both arrowheads survive, and reject all other '<' uses.
    const checked = flow ? source.replaceAll("<-->", "-->") : source;
    if (/%%|::|\b(click|href|linkStyle|style|classDef|callback|endnote)\b/i.test(checked)) return false;
    if (flow) {
        if (/[^\p{L}\p{M}\p{N} \r\n\t.,:|{}()[\]*?%>_"–—→·+\/-]|:\/\/|^\s*---/mu.test(checked)) return false;
    } else if (/[^a-zA-Z0-9 \r\n\t.,:|{}()[\]*?%>_-]|---/.test(checked)) return false;
    return (checked.match(/->|--|>>/g)?.length ?? 0) <= 80;
}

export function TranscriptMermaid({ source, expanded = false }: { source: string; expanded?: boolean }) {
    const { resolvedTheme } = useTheme();
    const frame = useRef<HTMLIFrameElement>(null);
    const [showSource, setShowSource] = useState(false);
    const [downloadError, setDownloadError] = useState(false);
    const exportImage = useRef<() => void>(() => {});
    const title = source.startsWith("mindmap") ? "Mind map" : `Mermaid ${source.split("\n")[0]} diagram`;
    const [height, setHeight] = useState(240);
    const [failed, setFailed] = useState(false);
    const supported = supportedDiagram(source);
    useEffect(() => {
        if (!supported) return;
        const element = frame.current;
        if (!element) return;
        const nonce = Array.from(crypto.getRandomValues(new Uint32Array(4))).join("-");
        const { themeVariables, css } = mermaidTheme(resolvedTheme === "dark", resolvedTheme === "soft");
        exportImage.current = () => element.contentWindow?.postMessage({ nonce, download: true }, "*");
        function receive(event: MessageEvent) {
            if (event.source !== element?.contentWindow || event.data?.nonce !== nonce) return;
            if ("png" in event.data) {
                const png = event.data.png;
                const ok = typeof png === "string" && png.startsWith("data:image/png;base64,");
                setDownloadError(!ok);
                if (ok) saveImage(png, "diagram.png");
                return;
            }
            const size = event.data.height;
            if (Number.isFinite(size) && size > 0) setHeight(Math.min(1800, Math.ceil(size) + 12));
            else if (size === -1) setFailed(true);
        }
        window.addEventListener("message", receive);
        // The frame has an opaque origin. Only our two scripts can run, with no network
        // access for diagram content. The grammar above excludes HTML and directives.
        const html = `<!doctype html><meta http-equiv="Content-Security-Policy"
            content="default-src 'none'; script-src 'nonce-${nonce}'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'">
            <style>html{background:${themeVariables.background}}body{margin:0;min-width:760px;font:14px system-ui;text-align:center}svg{display:block;margin:auto;${expanded ? "max-width:none!important;width:100%!important" : ""}}</style>
            <script nonce="${nonce}" src="/diagram-engine.js"></script>
            <body><script nonce="${nonce}">
            const report = height => parent.postMessage({nonce:"${nonce}",height},"*");
            (async()=>{
                mermaid.initialize({startOnLoad:false,securityLevel:"strict",maxEdges:80,
                    theme:"base",themeVariables:${JSON.stringify(themeVariables)},htmlLabels:false,
                    flowchart:{htmlLabels:false,curve:"basis",nodeSpacing:32,rankSpacing:42}});
                const {svg}=await mermaid.render("diagram",${JSON.stringify(source).replaceAll("<", "\\u003c")});
                document.body.innerHTML=svg;
                const root=document.querySelector("svg");
                const styles=document.createElementNS("http://www.w3.org/2000/svg","style");
                styles.textContent=${JSON.stringify(css)};
                root.appendChild(styles);
                // SVG text in Mermaid's round mind-map root starts at its centre.
                // Centre the label as a whole, allowing for the inner padding.
                const hub=root.querySelector(".mindmap-node.section-root");
                if(hub){
                    const label=hub.querySelector("text"),circle=hub.querySelector("circle");
                    if(label&&circle){
                        label.setAttribute("text-anchor","middle");
                        const available=circle.r.baseVal.value*1.78;
                        const measured=label.getComputedTextLength();
                        if(measured>available)label.style.fontSize=(15*available/measured)+"px";
                    }
                }
                document.body.style.minWidth="0";
                window.addEventListener("message",async event=>{
                    if(event.source!==parent||event.data?.nonce!=="${nonce}"||!event.data.download)return;
                    let png=null;
                    try{
                        const copy=root.cloneNode(true);
                        const {width,height}=root.viewBox.baseVal;
                        const scale=Math.min(3,3200/Math.max(width,height));
                        const canvas=document.createElement("canvas");
                        canvas.width=Math.ceil(width*scale);canvas.height=Math.ceil(height*scale);
                        copy.style.maxWidth="none";
                        copy.setAttribute("width",canvas.width);
                        copy.setAttribute("height",canvas.height);
                        const img=new Image();
                        img.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(new XMLSerializer().serializeToString(copy));
                        await img.decode();
                        const ctx=canvas.getContext("2d");
                        ctx.fillStyle="${themeVariables.background}";
                        ctx.fillRect(0,0,canvas.width,canvas.height);
                        ctx.drawImage(img,0,0);
                        png=canvas.toDataURL("image/png");
                    }catch{png=null}finally{parent.postMessage({nonce:"${nonce}",png},"*")}
                });
                const measure = () => report(document.body.getBoundingClientRect().height);
                measure();
                new ResizeObserver(measure).observe(document.body);
            })().catch(()=>report(-1));
            </script>`;
        const start = window.setTimeout(() => {
            element.srcdoc = html;
        }, 0);
        return () => {
            window.clearTimeout(start);
            window.removeEventListener("message", receive);
        };
    }, [source, supported, resolvedTheme, expanded]);
    return (
        <figure
            data-layout="mermaid"
            className="group/plot @container relative min-w-0 rounded-xl border border-border bg-card p-4 dark:border-white/15 dark:bg-[#1b1b1b]"
        >
            {supported && !failed && (
                <>
                    <FigureTools
                        title={title}
                        download={() => exportImage.current()}
                        expanded={!expanded && <TranscriptMermaid source={source} expanded />}
                        extra={
                            <DropdownMenuItem onSelect={() => setShowSource(!showSource)}>
                                {showSource ? "Hide Mermaid source" : "View Mermaid source"}
                            </DropdownMenuItem>
                        }
                    />
                    <div className="overflow-auto">
                        <iframe
                            ref={frame}
                            title={title}
                            sandbox="allow-scripts"
                            className="block w-full border-0"
                            style={{ minWidth: expanded ? 760 : undefined }}
                            height={height}
                        />
                    </div>
                </>
            )}
            {downloadError && <p role="alert">The diagram could not be exported as a PNG.</p>}
            {(!supported || failed || showSource) && (
                <details open={showSource} className="text-sm text-muted-foreground">
                    <summary className="cursor-pointer">
                        {!supported || failed
                            ? "Unsupported Mermaid syntax or rendering error"
                            : "View Mermaid source"}
                    </summary>
                    <pre className="max-h-96 overflow-auto">{source}</pre>
                </details>
            )}
        </figure>
    );
}
