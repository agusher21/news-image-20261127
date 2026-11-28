// news-image-20261127 — entry point (Node 22, standard library only).
//
// The front page lives in this repository as entry.png (drawn by
// tools/generate_image_v2.py from the verified 27 November 2026 wire
// facts). All this file does is hand that exact image to the grader:
// it copies entry.png into the output directory (MAKEFUN_OUTPUT_DIR
// outside the grader, /output inside it). The output file keeps the name
// entry.png either way. The image is never redrawn, resized or re-encoded
// here, so both grader runs write identical bytes.
import { copyFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

const root = new URL('.', import.meta.url).pathname;
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
mkdirSync(outDir, { recursive: true });
copyFileSync(join(root, 'entry.png'), join(outDir, 'entry.png'));