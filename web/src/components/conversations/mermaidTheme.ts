// Mermaid injects per-diagram CSS into the SVG. Scope overrides to the sandbox's
// root SVG and carry them with the diagram when creating a local PNG.
export function mermaidTheme(dark: boolean, soft = false) {
    const ink = soft ? "#292825" : dark ? "#e2e8f0" : "#25374b";
    const line = soft ? "#706b58" : dark ? "#94a3b8" : "#64748b";
    const surface = soft ? "#f4f3f0" : dark ? "#1b1b1b" : "#ffffff";
    const primary = soft ? "#e2dfd6" : dark ? "#203845" : "#e5f1f6";
    const border = soft ? "#706b58" : dark ? "#639cb6" : "#287c9e";
    const branches = soft
        ? [["#e2dfd6", "#706b58"], ["#dce9e2", "#397f79"], ["#eee2cc", "#a08435"], ["#e8dfee", "#8966a0"]]
        : dark
        ? [
              ["#243c49", "#73b4d0"],
              ["#253d37", "#83bda6"],
              ["#473922", "#d7a85d"],
              ["#392f47", "#b594ce"],
          ]
        : [
              ["#e5f1f6", "#287c9e"],
              ["#e5f2ec", "#548d77"],
              ["#faf0df", "#c28b3d"],
              ["#f1eaf7", "#9269b2"],
          ];
    const themeVariables = {
        darkMode: dark,
        background: surface,
        fontFamily: "system-ui, sans-serif",
        fontSize: "15px",
        primaryColor: primary,
        primaryTextColor: ink,
        primaryBorderColor: border,
        secondaryColor: branches[1][0],
        tertiaryColor: branches[3][0],
        textColor: ink,
        lineColor: line,
        edgeLabelBackground: surface,
        actorBkg: primary,
        actorBorder: border,
        actorTextColor: ink,
        actorLineColor: line,
        signalColor: line,
        signalTextColor: ink,
        sequenceNumberColor: ink,
        sectionBkgColor: primary,
        altSectionBkgColor: surface,
        sectionBkgColor2: primary,
        taskBkgColor: "#286a85",
        taskBorderColor: border,
        taskTextColor: "#ffffff",
        taskTextOutsideColor: ink,
        taskTextLightColor: "#ffffff",
        gridColor: line,
        titleColor: ink,
    };
    const css = `
        #diagram .node .label-container, #diagram rect.actor {
            fill:${primary}!important;stroke:${border}!important;stroke-width:1.3px!important;
        }
        #diagram rect.label-container, #diagram rect.actor {rx:8px;ry:8px}
        #diagram .nodeLabel, #diagram .nodeLabel p, #diagram .nodeLabel tspan,
        #diagram .edgeLabel, #diagram .edgeLabel p, #diagram .edgeLabel tspan,
        #diagram .node text, #diagram text.actor, #diagram text.messageText {
            color:${ink}!important;fill:${ink}!important;font-family:system-ui,sans-serif!important
        }
        #diagram .edgeLabel rect, #diagram .edgeLabel p {fill:${surface}!important;background:${surface}!important}
        #diagram .edgePaths path {stroke:${line}!important;stroke-width:1.65px!important}
        #diagram .arrowMarkerPath, #diagram .state-start {fill:${line}!important;stroke:${line}!important}
        #diagram .section-root text {text-anchor:middle!important}
        #diagram .section {fill:${primary}!important}
        #diagram .section1, #diagram .section3 {fill:${surface}!important}
        #diagram .grid line {stroke:${line}!important;opacity:.32}
        #diagram .tick text, #diagram .titleText, #diagram .sectionTitle {fill:${ink}!important}
        #diagram .mindmap-node .node-line- {display:none}
        #diagram .mindmap-node.section-root circle {fill:#286a85!important;stroke:${border}!important}
        #diagram .section-root .nodeLabel, #diagram .section-root .nodeLabel p,
        #diagram .section-root text, #diagram .section-root tspan {fill:white!important;color:white!important;font-weight:600}
        ${branches
            .map(
                ([fill, stroke], i) => `
            #diagram .mindmap-node.section-${i} .node-bkg {fill:${fill}!important;stroke:${stroke}!important;stroke-width:1.3px!important}
            #diagram .edgePaths .section-edge-${i} {stroke:${stroke}!important;stroke-width:2px!important}
            #diagram .edgePaths .section-edge-${i}.edge-depth-1 {stroke-width:3px!important}
        `,
            )
            .join("")}
    `;
    return { themeVariables, css };
}
