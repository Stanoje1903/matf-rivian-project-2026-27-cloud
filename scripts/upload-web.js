import { readdir, readFile } from "node:fs/promises";
import { extname } from "node:path";
import { execFileSync } from "node:child_process";
import { S3Client, PutObjectCommand } from "@aws-sdk/client-s3";

const BUCKET = "ev-chargers-web-local";

const CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".webp": "image/webp",
    ".woff2": "font/woff2"
};

const s3 = new S3Client({
    forcePathStyle: true
});

function getApiUrl() {
    const output = execFileSync(
        "npm",
        ["run", "--silent", "url"],
        { encoding: "utf8" }
    );

    const match = output.match(
        /^GET\s+(http:\/\/[^/\s]+)\/chargers\s*$/m
    );

    if (!match) {
        throw new Error("Unable to determine API Gateway URL.");
    }

    return match[1];
}

async function uploadDirectory(directory, prefix = "") {
    const entries = await readdir(directory, {
        withFileTypes: true
    });

    for (const entry of entries) {
        if (entry.name.startsWith(".")) continue;
        const filePath = `${directory}/${entry.name}`;
        const key = `${prefix}${entry.name}`;

        if (entry.isDirectory()) {
            await uploadDirectory(filePath, `${key}/`);
            continue;
        }

        if (!entry.isFile()) {
            continue;
        }

        const extension = extname(entry.name).toLowerCase();

        if (!Object.hasOwn(CONTENT_TYPES, extension)) continue;
        const contentType = CONTENT_TYPES[extension];

        await s3.send(
            new PutObjectCommand({
                Bucket: BUCKET,
                Key: key,
                Body: await readFile(filePath),
                ContentType: contentType,
                CacheControl: "no-cache"
            })
        );

        console.log(`Uploaded: ${key}`);
    }
}

async function main() {
    const apiUrl = getApiUrl();

    await uploadDirectory("web");

    const websiteUrl =
        `http://${BUCKET}.s3-website.localhost:4566/index.html`;

    console.log("\nWebsite successfully deployed.");
    console.log(`\nAPI URL: ${apiUrl}`);
    console.log(`\nApplication URL:`);
    console.log(`${websiteUrl}?api=${encodeURIComponent(apiUrl)}\n`);
}

main().catch((error) => {
    console.error("Upload failed:", error.message);
    process.exitCode = 1;
});
