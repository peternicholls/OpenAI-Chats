// Produce a private npm tarball from the same components the archive imports.
import { build } from "vite";
import { execFileSync } from "node:child_process";
import { copyFile, mkdtemp, mkdir, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const target = resolve(process.argv[2] ?? "dist");
const stage = await mkdtemp(join(tmpdir(), "chart-kit-"));
try {
    await mkdir(target, { recursive: true });
    await build({
        configFile: false,
        publicDir: false,
        plugins: [
            {
                name: "single-client-boundary",
                enforce: "pre",
                transform(code, id) {
                    if (id.includes("/src/charts/")) return code.replace('"use client";', "");
                },
            },
        ],
        css: { postcss: { plugins: [] } },
        build: {
            lib: {
                entry: resolve("src/charts/index.ts"),
                formats: ["es"],
                fileName: () => "index.js",
                cssFileName: "charts",
            },
            rollupOptions: {
                external: [/^react($|\/)/, "react-dom", "radix-ui", "lucide-react"],
                output: { banner: '"use client";' },
                onwarn(warning, warn) {
                    if (warning.code !== "MODULE_LEVEL_DIRECTIVE") warn(warning);
                },
            },
            outDir: stage,
            emptyOutDir: false,
            minify: false,
        },
    });
    execFileSync(
        process.execPath,
        [
            "node_modules/typescript/bin/tsc",
            "--declaration",
            "--emitDeclarationOnly",
            "--target",
            "es2020",
            "--module",
            "esnext",
            "--moduleResolution",
            "bundler",
            "--jsx",
            "react-jsx",
            "--strict",
            "--types",
            "vite/client",
            "--skipLibCheck",
            "--outDir",
            stage,
            "src/charts/index.ts",
        ],
        { stdio: "inherit" },
    );
    await copyFile("src/charts/README.md", join(stage, "README.md"));
    await writeFile(
        join(stage, "package.json"),
        JSON.stringify(
            {
                name: "@local/transcript-charts",
                version: "0.1.0",
                private: true,
                type: "module",
                exports: {
                    ".": { types: "./index.d.ts", import: "./index.js" },
                    "./charts.css": "./charts.css",
                },
                dependencies: { "lucide-react": "^0.563.0", "radix-ui": "^1.4.3" },
                peerDependencies: { react: ">=18.2 <20", "react-dom": ">=18.2 <20" },
            },
            null,
            2,
        ),
    );
    execFileSync("npm", ["pack", "--ignore-scripts", "--pack-destination", target], {
        cwd: stage,
        stdio: "inherit",
    });
} finally {
    await rm(stage, { recursive: true, force: true });
}
