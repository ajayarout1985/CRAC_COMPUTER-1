import { cp, mkdir } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const frontendRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const source = resolve(frontendRoot, '..', 'static', 'images', 'gallery');
const destination = resolve(frontendRoot, 'public', 'assets', 'gallery');

await mkdir(destination, { recursive: true });
await cp(source, destination, { recursive: true, force: true });
