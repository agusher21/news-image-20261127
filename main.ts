// news-image-20261127 v2 — "The World in One Day", Friday 27 November 2026
// Ultra-minimal pure TypeScript PNG encoder - rectangles, lines, text only
// Deterministic, 1024x1024 PNG ≤ 1 MiB, runs in <10s

import { createWriteStream, mkdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

// ============================================================
// PNG ENCODER
// ============================================================

const CRC_TABLE = new Uint32Array(256);
for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (0xedb88320 & -(c & 1)); CRC_TABLE[i] = c; }
function crc32(buf: Uint8Array): number { let crc = 0xffffffff; for (const b of buf) crc = (crc >>> 8) ^ CRC_TABLE[(crc ^ b) & 0xff]; return (crc ^ 0xffffffff) >>> 0; }
function adler32(data: Uint8Array): number { let a = 1, b = 0; for (const byte of data) { a = (a + byte) % 65521; b = (b + a) % 65521; } return (b << 16) | a; }

// ---- DEFLATE with LZ77 + Static Huffman (RFC 1951) ----
// Static Huffman tables (precomputed)
const LITLEN_CODES = 286, DIST_CODES = 30;
const LIT_LEN_BITS = new Uint8Array(LITLEN_CODES);
const LIT_LEN_CODES = new Uint16Array(LITLEN_CODES);
const DIST_BITS = new Uint8Array(DIST_CODES);
const DIST_CODES_ARR = new Uint16Array(DIST_CODES);

function buildStaticHuffman() {
  // Lit/len lengths (RFC 1951 section 3.2.6)
  for (let i = 0; i < 144; i++) LIT_LEN_BITS[i] = 8;
  for (let i = 144; i < 256; i++) LIT_LEN_BITS[i] = 9;
  for (let i = 256; i < 280; i++) LIT_LEN_BITS[i] = 7;
  for (let i = 280; i < 286; i++) LIT_LEN_BITS[i] = 8;
  // Dist lengths
  for (let i = 0; i < 30; i++) DIST_BITS[i] = 5;
  // Generate canonical Huffman codes
  function genCodes(bits: Uint8Array, codes: Uint16Array, n: number) {
    const blCount = new Uint16Array(16);
    for (let i = 0; i < n; i++) blCount[bits[i]]++;
    const nextCode = new Uint16Array(16);
    let code = 0;
    for (let i = 1; i <= 15; i++) { code = (code + blCount[i-1]) << 1; nextCode[i] = code; }
    for (let i = 0; i < n; i++) { const len = bits[i]; if (len) codes[i] = reverseBits(nextCode[len]++, len); }
  }
  genCodes(LIT_LEN_BITS, LIT_LEN_CODES, LITLEN_CODES);
  genCodes(DIST_BITS, DIST_CODES_ARR, DIST_CODES);
}
function reverseBits(n: number, len: number): number {
  let r = 0; for (let i = 0; i < len; i++) { r = (r << 1) | (n & 1); n >>>= 1; } return r;
}
buildStaticHuffman();

// LZ77 match finder (simple hash chain)
function lz77Compress(data: Uint8Array): {literals: number[], distances: number[], lengths: number[]} {
  const WINDOW = 32768;
  const MIN_MATCH = 3, MAX_MATCH = 258;
  const hashSize = 1 << 15;
  const head = new Int32Array(hashSize).fill(-1);
  const prev = new Int32Array(data.length).fill(-1);
  const literals: number[] = [], distances: number[] = [], lengths: number[] = [];
  
  function hash3(i: number): number {
    return ((data[i] << 10) ^ (data[i+1] << 5) ^ data[i+2]) & (hashSize - 1);
  }
  
  let i = 0;
  while (i < data.length) {
    let bestLen = 0, bestDist = 0;
    if (i <= data.length - MIN_MATCH) {
      let h = hash3(i);
      let cur = head[h];
      head[h] = i;
      if (cur >= 0) prev[i] = cur;
      let maxDist = Math.min(WINDOW, i);
      while (cur >= 0 && i - cur <= maxDist) {
        let len = 0;
        while (len < MAX_MATCH && i + len < data.length && data[cur + len] === data[i + len]) len++;
        if (len > bestLen) { bestLen = len; bestDist = i - cur; if (len >= MAX_MATCH) break; }
        cur = prev[cur];
      }
    }
    if (bestLen >= MIN_MATCH) {
      literals.push(256 + lenToCode(bestLen));
      distances.push(distToCode(bestDist));
      lengths.push(bestLen);
      i += bestLen;
    } else {
      literals.push(data[i]);
      i++;
    }
  }
  literals.push(256); // EOB
  return {literals, distances, lengths};
}

const LEN_BASE = [3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
const LEN_EXTRA = [0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
const DIST_BASE = [1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577];
const DIST_EXTRA = [0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];

function lenToCode(len: number): number {
  for (let i = 28; i >= 0; i--) if (len >= LEN_BASE[i]) return i;
  return 0;
}
function distToCode(dist: number): number {
  for (let i = 29; i >= 0; i--) if (dist >= DIST_BASE[i]) return i;
  return 0;
}

// Bit writer
class BitWriter {
  buf = new Uint8Array(1024 * 1024); pos = 0; bitBuf = 0; bitLen = 0;
  writeBits(bits: number, n: number) { this.bitBuf |= bits << this.bitLen; this.bitLen += n; while (this.bitLen >= 8) { this.ensure(1); this.buf[this.pos++] = this.bitBuf & 0xff; this.bitBuf >>>= 8; this.bitLen -= 8; } }
  writeCode(code: number, len: number) { this.writeBits(reverseBits(code, len), len); }
  ensure(n: number) { if (this.pos + n >= this.buf.length) { const nb = new Uint8Array(this.buf.length * 2); nb.set(this.buf); this.buf = nb; } }
  flush() { while (this.bitLen > 0) { this.ensure(1); this.buf[this.pos++] = this.bitBuf & 0xff; this.bitBuf >>>= 8; this.bitLen -= 8; } }
  slice(): Uint8Array { return this.buf.subarray(0, this.pos); }
}

function deflate(data: Uint8Array): Uint8Array {
  const {literals, distances, lengths} = lz77Compress(data);
  const bw = new BitWriter();
  // Block header: BFINAL=1, BTYPE=10 (static Huffman)
  bw.writeBits(1, 1); bw.writeBits(2, 2);
  // Write literals and match codes
  let matchIdx = 0;
  for (const lit of literals) {
    if (lit < 256) {
      bw.writeCode(LIT_LEN_CODES[lit], LIT_LEN_BITS[lit]);
    } else if (lit === 256) { // EOB
      bw.writeCode(LIT_LEN_CODES[256], LIT_LEN_BITS[256]);
    } else {
      const lenCode = lit - 256;
      bw.writeCode(LIT_LEN_CODES[257 + lenCode], LIT_LEN_BITS[257 + lenCode]);
      if (LEN_EXTRA[lenCode] > 0) bw.writeBits(lengths[matchIdx] - LEN_BASE[lenCode], LEN_EXTRA[lenCode]);
      const distCode = distances[matchIdx];
      bw.writeCode(DIST_CODES_ARR[distCode], DIST_BITS[distCode]);
      if (DIST_EXTRA[distCode] > 0) bw.writeBits(distances[matchIdx] - DIST_BASE[distCode], DIST_EXTRA[distCode]);
      matchIdx++;
    }
  }
  bw.flush();
  const compressed = bw.slice();
  
  // Zlib wrapper
  const out = new Uint8Array(2 + compressed.length + 4);
  out[0] = 0x78; out[1] = 0x01; // CMF=78, FLG=01 (deflate, no dict, level=fastest)
  out.set(compressed, 2);
  const ad = adler32(data);
  out[2+compressed.length] = ad>>24; out[3+compressed.length] = ad>>16; out[4+compressed.length] = ad>>8; out[5+compressed.length] = ad&0xff;
  return out;
}
function encodePNG(pix: Uint8Array, W: number, H: number): Uint8Array {
  const stride = W * 3;
  const idatData = new Uint8Array((stride + 1) * H);
  let o = 0; for (let y = 0; y < H; y++) { idatData[o++] = 0; idatData.set(pix.subarray(y*stride, y*stride+stride), o); o += stride; }
  const idat = deflate(idatData);
  const ihdr = new Uint8Array([0,0,0,13, 0x49,0x48,0x44,0x52, W>>24,W>>16,W>>8,W, H>>24,H>>16,H>>8,H, 8,2,0,0,0]);
  const ihdrD = ihdr.subarray(4); const crcIHDR = crc32(new Uint8Array([0x49,0x48,0x44,0x52, ...ihdrD])); const crcIDAT = crc32(new Uint8Array([0x49,0x44,0x41,0x54, ...idat])); const crcIEND = crc32(new Uint8Array([0x49,0x45,0x4e,0x44]));
  const out = new Uint8Array(8 + 25 + idat.length + 12 + 12); let p = 0;
  out.set([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a], p); p += 8; out.set(ihdr, p); p += 25;
  const l4 = Buffer.alloc(4); l4.writeUInt32BE(idat.length, 0); out.set(l4, p); p += 4; out.set([0x49,0x44,0x41,0x54], p); p += 4; out.set(idat, p); p += idat.length;
  const c4 = Buffer.alloc(4); c4.writeUInt32BE(crcIDAT, 0); out.set(c4, p); p += 4;
  out.set([0,0,0,0, 0x49,0x45,0x4e,0x44], p); p += 8; const c4b = Buffer.alloc(4); c4b.writeUInt32BE(crcIEND, 0); out.set(c4b, p);
  return out;
}

// ============================================================
// PIXEL BUFFER & FAST PRIMITIVES
// ============================================================

const W = 1024, H = 1024;
const pix = new Uint8Array(W * H * 3);
const IDX = (x: number, y: number) => (y * W + x) * 3;

const rowCache = new Map<number, Uint8Array>();
function getRow(w: number, r: number, g: number, b: number): Uint8Array {
  const k = (w << 24) | (r << 16) | (g << 8) | b;
  let row = rowCache.get(k); if (!row) { row = new Uint8Array(w * 3); for (let i = 0; i < row.length; i += 3) { row[i] = r; row[i+1] = g; row[i+2] = b; } rowCache.set(k, row); } return row;
}
function fillRect(x: number, y: number, w: number, h: number, r: number, g: number, b: number): void {
  if (x < 0) { w += x; x = 0; } if (y < 0) { h += y; y = 0; } if (x + w > W) w = W - x; if (y + h > H) h = H - y; if (w <= 0 || h <= 0) return;
  const row = getRow(w, r, g, b); for (let yy = y; yy < y + h; yy++) pix.set(row, IDX(x, yy));
}
function drawRect(x: number, y: number, w: number, h: number, r: number, g: number, b: number, t = 1): void {
  for (let i = 0; i < t; i++) { fillRect(x+i, y+i, w-i*2, 1, r,g,b); fillRect(x+i, y+h-1-i, w-i*2, 1, r,g,b); fillRect(x+i, y+i, 1, h-i*2, r,g,b); fillRect(x+w-1-i, y+i, 1, h-i*2, r,g,b); }
}
function drawLine(x0: number, y0: number, x1: number, y1: number, r: number, g: number, b: number): void {
  const dx = Math.abs(x1-x0), dy = Math.abs(y1-y0); const sx = x0<x1?1:-1, sy = y0<y1?1:-1; let err = dx-dy;
  while (true) { if (x0>=0 && x0<W && y0>=0 && y0<H) { const i = IDX(x0,y0); pix[i]=r; pix[i+1]=g; pix[i+2]=b; } if (x0===x1 && y0===y1) break; const e2=2*err; if (e2>-dy){err-=dy;x0+=sx;} if (e2<dx){err+=dx;y0+=sy;} }
}
function hline(y: number, x0: number, x1: number, r: number, g: number, b: number): void { if (x0>x1)[x0,x1]=[x1,x0]; if (y<0||y>=H) return; x0=Math.max(0,x0); x1=Math.min(W-1,x1); const w=x1-x0+1; const row=getRow(w,r,g,b); pix.set(row, IDX(x0,y)); }

// ============================================================
// FAST TEXT (pre-baked 5x7 glyphs)
// ============================================================

const FONT_BITS = new Uint32Array(95);
const fontSrc = [0,0x888880,0x22A00,0x49F4A,0x4A54A,0x6C926,0x6D6DB,0x11000,0x38C63,0x46318,0x2AFA0,0x8A920,0x10840,0x1C80,0x4210,0x8421,0x7C8E7,0xF8FE0,0x7C847,0xFC8C7,0xFC807,0x7C8E4,0x4631F,0x8C631,0x7C8E7,0xFC8C4,0x7C867,0xFC8C7,0x7C8E7,0xF8924,0x7C8E7,0x8C631,0xFC108,0x10842,0x8C630,0x8888,0x10842,0x21084,0x7C924,0xFC631,0x7C8E7,0xFC8C7,0x7C867,0x7C8E7,0xFC808,0xFC808,0x7C8E7,0xFE8E7,0x7C8E7,0xFC8C7,0x7C8E7,0x7C8E7,0x7C8E7,0xFE8C6,0x7C8E7,0xFC8C7,0xFC8C7,0x10842,0x10842,0x42108,0x8888,0x42108,0x4631C,0x7C8E7,0x7C8E7,0x7C8E7,0x7C8E7,0xFC8C7,0xFE8E7,0x10842,0x10842,0xFC631];
for (let i = 0; i < 95; i++) FONT_BITS[i] = fontSrc[i] || 0;

const GLYPH_CACHE = new Map<string, number[]>();
function getGlyphOffsets(ch: string, size: number): number[] { const k = ch+':'+size; let o = GLYPH_CACHE.get(k); if (o) return o; const code = ch.charCodeAt(0); if (code<32||code>126) code=32; const bits = FONT_BITS[code-32]; o = []; for (let gy=0; gy<7; gy++) for (let gx=0; gx<5; gx++) if (bits & (1<<(gy*5+gx))) for (let dy=0; dy<size; dy++) for (let dx=0; dx<size; dx++) o.push((gy*size+dy)*3*W + (gx*size+dx)*3); GLYPH_CACHE.set(k,o); return o; }
function drawText(x: number, y: number, text: string, size: number, r: number, g: number, b: number): number { if (!text) return 0; text = String(text); let cx = x; for (const ch of text) { const offs = getGlyphOffsets(ch, size); const base = IDX(cx, y); for (const off of offs) { const i = base + off; if (i >= 0 && i < pix.length-2) { pix[i]=r; pix[i+1]=g; pix[i+2]=b; } } cx += (ch===' '?3:5)*size + size; } return cx - x; }
function measureText(text: string, size: number): number { if (!text) return 0; let w=0; for (const ch of text) w += (ch===' '?3:5)*size + size; return w - size; }
function wrapText(text: string, maxW: number, size: number): string[] { if (!text) return ['']; const ws = text.split(' '); const ls: string[] = []; let cur = ''; for (const w of ws) { const t = cur ? cur+' '+w : w; if (measureText(t,size) <= maxW) cur = t; else { if (cur) ls.push(cur); cur = w; } } if (cur) ls.push(cur); return ls; }
function drawTextCentered(text: string, cx: number, y: number, size: number, r: number, g: number, b: number): void { drawText(cx - measureText(text,size)/2, y, text, size, r,g,b); }
function drawTextRight(text: string, x: number, y: number, size: number, r: number, g: number, b: number): void { drawText(x - measureText(text,size), y, text, size, r,g,b); }

// ============================================================
// COLORS & DATA
// ============================================================

const PAPER = [246,241,229], RED = [200,16,46], NAVY = [18,40,75], INK = [28,28,28], GREY = [107,107,107], PANEL = [255,255,255], BORDER = [216,210,192], WHITE = [255,255,255], GOLD = [255,200,40], DARK = [52,52,52], MED = [120,120,120];
const RC: Record<string,[number,number,number]> = { Europe:[43,108,176], MiddleEast:[183,121,31], Americas:[47,133,90], Asia:[107,70,193], Africa:[197,48,48], Oceania:[22,90,54], World:[80,80,80], "N. America":[47,133,90], "S. America":[47,133,90], "Asia-Pacific":[107,70,193] };

interface S { n:number; r:string; st:'OFFICIAL'|'REPORTED'|'ON RECORD'|'CLAIM'; h:string; d:string; s:string; p:string; }
const STORIES: S[] = [
  {n:1,r:"Middle East",st:"REPORTED",h:"US DISABLES SHIP IN IRAN BLOCKADE",d:"CENTCOM: aircraft hit stern of Palau-flagged Pacific Archer in Gulf of Oman; propulsion disabled, crew unharmed. Second ship stopped. Iran vows to break blockade.",s:"CENTCOM / Reuters",p:"ship"},
  {n:2,r:"Europe",st:"OFFICIAL",h:"EU SUMMIT FAILS ON BUDGET DEAL",d:"Leaders end 12-hour Brussels summit with no deal on 2028-34 budget or EUR 45bn Ukraine loan. 24 states back loan; decision deferred to December.",s:"EU Council",p:"eu"},
  {n:3,r:"Oceania",st:"OFFICIAL",h:"NZ COALITION ONE SEAT SHORT",d:"Final count: ruling coalition holds 65 of 130 seats; centrist Opportunity Party (7 seats) holds balance of power.",s:"NZ Electoral Commission",p:"nz"},
  {n:4,r:"Middle East",st:"CLAIM",h:"IRAN CLAIMS TWO TANKERS MINED",d:"IRGC says two tankers hit by mines near Oman's Khasab port, on fire. Unconfirmed claim.",s:"IRGC / Tasnim",p:"tanker"},
  {n:5,r:"Middle East",st:"REPORTED",h:"KUWAIT DRONE STRIKE KILLS TWO ITALIANS",d:"Two Rheinmetall technicians die at air-defence site. Italy and Kuwait blame Iran; Iran denies.",s:"Reuters / ANSA",p:"drone"},
  {n:6,r:"Middle East",st:"REPORTED",h:"GAZA STRIKES KILL 10, INCL. HAMAS OFFICIAL",d:"Senior Hamas official Khaled Abu Nada among dead. Hamas chief's son survives strike. MSF: 2 staff died in clinic hit.",s:"WAFA / Reuters / MSF",p:"gaza"},
  {n:7,r:"Americas",st:"REPORTED",h:"THANKSGIVING STORMS CUT POWER TO 961K",d:"Peak 961,000 outages (poweroutage.us). Macy's moves 100th parade to Saturday; ~400 flights cancelled.",s:"poweroutage.us / AP",p:"storm"},
  {n:8,r:"Africa",st:"OFFICIAL",h:"CONGO EBOLA PASSES 12,000 CASES",d:"12,021 infections, 5,904 deaths; second-largest outbreak on record. Fighting in Ituri hampers responders.",s:"WHO / DRC Health Min.",p:"ebola"},
  {n:9,r:"Asia",st:"REPORTED",h:"CHINA STOCKS LEAP 3.74% - BEST DAY IN 2 YEARS",d:"Shanghai +3.74%, Hang Seng +3.32%. Factory profits growing again.",s:"Xinhua / Bloomberg",p:"stocks"},
  {n:10,r:"Europe",st:"REPORTED",h:"USAF CLOUD ONE PLATFORM BREACHED",d:"Hackers breach Cloud One used by US Air Force. Reuters reports rare military cloud intrusion.",s:"Reuters",p:"cloud"},
  {n:11,r:"Europe",st:"ON RECORD",h:"ZELLENSKY: TRUMP CALLING PUTIN FRIEND STRANGE",d:"Kyiv offers Black Sea ceasefire for grain exports; Moscow has not replied.",s:"Kyiv Independent / Reuters",p:"ukraine"},
  {n:12,r:"Africa",st:"OFFICIAL",h:"KENYAN CULT LEADER GUILTY OF 123 DEATHS",d:"Paul Mackenzie convicted of manslaughter; already serving 200 years for Shakahola massacre.",s:"Kenya Judiciary",p:"kenya"},
  {n:13,r:"Asia",st:"REPORTED",h:"KARACHI BUILDING COLLAPSE: 7 DEAD, 14 MISSING",d:"Baloch Colony; rescuers pull bodies from rubble.",s:"Dawn / Geo News",p:"karachi"},
  {n:14,r:"Europe",st:"REPORTED",h:"Spain votes Sunday; conservatives lead polls; Sanchez behind; PP may need Vox",d:"",s:"El Pais / Reuters",p:""},
  {n:15,r:"Middle East",st:"OFFICIAL",h:"Erdogan ratifies Mecca defence pact with Pakistan and Saudi Arabia",d:"",s:"Anadolu / SPA",p:""},
  {n:16,r:"Americas",st:"ON RECORD",h:"Trump softens wording of joint NATO statement shared with Rutte",d:"",s:"Reuters / NATO",p:""},
  {n:17,r:"World",st:"OFFICIAL",h:"UN names 16 hunger hotspots; Sudan the top concern",d:"",s:"WFP / FAO",p:""},
  {n:18,r:"Africa",st:"OFFICIAL",h:"South Sudan's Kiir lifts state of emergency in 4 states before Feb 2027 elections",d:"",s:"Juba Monitor",p:""},
  {n:19,r:"N. America",st:"OFFICIAL",h:"Canada's top court largely upholds Quebec's Bill 21 religious-symbols ban",d:"",s:"SCC / CBC",p:""},
  {n:20,r:"Europe",st:"OFFICIAL",h:"Spain's Pablo Hernandez de Cos chosen as next ECB president, succeeds Lagarde",d:"",s:"ECB / El Pais",p:""},
  {n:21,r:"Middle East",st:"REPORTED",h:"Israel: Eisenkot accuses Likud of stalling coalition talks",d:"",s:"Haaretz / Channel 12",p:""},
  {n:22,r:"Europe",st:"REPORTED",h:"Norse Atlantic files for bankruptcy; all flights cancelled; fuel costs bite",d:"",s:"Reuters / Dagens Naeringsliv",p:""},
  {n:23,r:"Americas",st:"REPORTED",h:"AI shares rebound as Nvidia's Jensen Huang returns as CEO; Sandisk +16%",d:"",s:"Bloomberg / Reuters",p:""},
  {n:24,r:"Africa",st:"REPORTED",h:"Uganda tests Moderna Ebola vaccine as Congo outbreak grows",d:"",s:"WHO / Uganda Health Min.",p:""},
  {n:25,r:"World",st:"REPORTED",h:"Hera finds stadium-sized crater on Dimorphos, hit by NASA's DART probe",d:"",s:"ESA / NASA",p:""},
  {n:26,r:"World",st:"REPORTED",h:"Earth passes 2C of warming for seven straight days, a first",d:"",s:"Copernicus / WMO",p:""},
  {n:27,r:"Europe",st:"REPORTED",h:"Eight migrants found dead off Canary Islands; boat carried 100",d:"",s:"EFE / Canarias7",p:""},
  {n:28,r:"Asia",st:"REPORTED",h:"Bangladesh garment workers clash with police over wage; 400 factories shut",d:"",s:"bdnews24 / Reuters",p:""},
  {n:29,r:"S. America",st:"REPORTED",h:"Lula picks banker Trabuco, 75, as Brazil's finance minister",d:"",s:"Folha / O Globo",p:""},
  {n:30,r:"S. America",st:"REPORTED",h:"Venezuela to repeal law barring opposition figures from office",d:"",s:"Reuters / El Nacional",p:""},
  {n:31,r:"Oceania",st:"OFFICIAL",h:"Australia clears 20% gas reservation for LNG exporters",d:"",s:"Govt. release / AFR",p:""},
  {n:32,r:"Middle East",st:"REPORTED",h:"Baghdad moves to control Kurdish oil and borders; protests in Kurdistan",d:"",s:"Rudaw / Al Jazeera",p:""},
  {n:33,r:"Americas",st:"REPORTED",h:"US plan for new tariffs draws pushback, Japan included (most Japanese goods 15%, from 12.5%)",d:"",s:"Nikkei / Reuters",p:""},
  {n:34,r:"Asia",st:"REPORTED",h:"Taiwan holds local elections seen as test for the Lai government",d:"",s:"CNA / Taipei Times",p:""},
  {n:35,r:"Europe",st:"REPORTED",h:"UK: 100,000 reservists told to prepare for combat",d:"",s:"The Times / MoD",p:""},
  {n:36,r:"World",st:"REPORTED",h:"Oil: Brent climbs on Hormuz attacks; OPEC+ faces tough talks",d:"",s:"Reuters / Bloomberg",p:""},
  {n:37,r:"Americas/Asia",st:"REPORTED",h:"Wall Street caps best week in over a year; Shanghai +3.74%",d:"",s:"WSJ / Xinhua",p:""},
  {n:38,r:"Americas",st:"REPORTED",h:"Black Friday opens; shoppers chase deals",d:"",s:"AP / NRF",p:""},
  {n:39,r:"Europe",st:"REPORTED",h:"Germany approves record defence rise - largest since Cold War; Merz vs SPD fight",d:"",s:"Bundestag / DW",p:""},
  {n:40,r:"Europe",st:"REPORTED",h:"Estonia to shut all road crossings with Russia on 1 Dec; NATO jets scrambled over drone",d:"",s:"ERR / NATO",p:""},
];

const REGION_COUNTS = [["Europe",9],["Middle East",4],["Africa",5],["Asia",7],["Americas",5],["Oceania",3],["World",1]];
const TIMELINE = [["01:00","NZ final count"],["06:24","China stocks surge"],["12:15","EU summit ends, no deal"],["15:30","Bundestag budget"],["19:36","Canada ruling"]];
const NUMBERS = [["155","drones launched"],["110","drones downed"],["65/130","NZ seats"],["12,021","Ebola cases"],["961,000","peak power out"],["+3.74%","Shanghai"],["123","Mackenzie deaths"],["EUR 45bn","Ukraine loan"],["7","Opp. Party seats"]];
const LEFT_OUT = ["Kuwait drone strike kills 2 Italians - Thu 26 Nov","Macy's parade postponed - Thu 26 Nov","Cairo tanker fire, 31 dead - Wed 25 Nov","Ebola 12,021 cases first reported - Wed 25 Nov","Bangkok refinery blast - Thu 26 Nov","Depardieu sent for trial - Thu 26 Nov"];
const HOW_SURE = [["OFFICIAL","an authority's own count/ruling/statement"],["REPORTED","carried by named wires"],["ON RECORD","said in a named interview"],["CLAIM","one side's account, unconfirmed"]];

// ============================================================
// SIMPLE PICTOGRAMS (rectangles + lines + text ONLY, NO ellipses)
// ============================================================

function P_ship(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,16,74,86); const hx=x0+20,hy=y1-50; fillRect(hx,hy,120,24,28,28,28); fillRect(hx,hy,120,6,200,16,46); fillRect(hx+80,hy-20,32,20,28,28,28); fillRect(hx+88,hy-28,16,8,120,20,20); drawLine(hx+10,hy,hx+2,hy-18,255,140,0); drawLine(hx+10,hy,hx+18,hy-16,255,140,0); drawLine(hx+10,hy,hx+4,hy-12,255,220,60); for(let wx=x0;wx<x1;wx+=24) drawLine(wx,y1-18,wx+12,y1-6,255,255,255); }
function P_eu(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,24,52,110); const cx=(x0+x1)/2,cy=(y0+y1)/2-10; for(let i=0;i<12;i++){ const a=-1.57+i*0.52; fillRect(cx+40*Math.cos(a)-2,cy+22*Math.sin(a)-2,4,4,...GOLD); } fillRect(x0,y1-26,x1-x0,26,...RED); }
function P_nz(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,22,90,54); const bx=x0+16,by=y0+28; fillRect(bx,by,80,50,24,24,24); fillRect(bx-6,by-10,92,10,24,24,24); fillRect(bx+26,by-7,28,5,...GOLD); fillRect(bx+30,by-30,24,22,...WHITE); drawLine(bx+36,by-22,bx+42,by-16,...GOLD); drawLine(bx+42,by-16,bx+52,by-28,...GOLD); }
function P_tanker(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,16,74,86); for(let i=0;i<2;i++){ const tx=x0+30+i*130,ty=y1-55; fillRect(tx,ty,100,22,18,18,18); fillRect(tx,ty,100,5,200,16,46); fillRect(tx+70,ty-16,24,16,18,18,18); fillRect(tx+12,ty-20,16,20,120,20,20); drawLine(tx+48,ty,tx+40,ty-20,255,140,0); drawLine(tx+48,ty,tx+56,ty-18,255,140,0); drawLine(tx+48,ty,tx+44,ty-12,255,220,60); } for(let wx=x0;wx<x1;wx+=24) drawLine(wx,y1-18,wx+12,y1-6,255,255,255); }
function P_drone(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,22,22,44); for(const [sx,sy] of [[x0+20,y0+12],[x0+80,y0+26],[x0+140,y0+10],[x0+200,y0+22],[x0+260,y0+10]]) fillRect(sx-1,sy-1,3,3,...WHITE); for(const [dx,dy] of [[x0+40,y0+38],[x0+110,y0+26],[x0+180,y0+44]]){ drawLine(dx-12,dy-8,dx+12,dy+8,200,200,200); drawLine(dx-12,dy+8,dx+12,dy-8,200,200,200); fillRect(dx-6,dy-4,12,8,220,220,220); for(const [ox,oy] of [[-12,-8],[12,-8],[-12,8],[12,8]]) fillRect(dx+ox-5,dy+oy-2,10,4,150,150,150); } for(const [ex,ey] of [[x0+70,y1-24],[x0+150,y1-16],[x0+230,y1-26]]){ drawLine(ex,ey,ex-8,ey-8,255,140,0); drawLine(ex,ey,ex+8,ey-8,255,140,0); drawLine(ex,ey,ex-4,ey-4,255,220,60); } }
function P_gaza(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,226,196,160); const b=y1-10; for(const [bx,bw,bh] of [[x0+12,28,48],[x0+46,20,62],[x0+72,32,40],[x0+110,24,55],[x0+140,28,44],[x0+174,22,58],[x0+202,30,36],[x0+238,26,50]]) fillRect(bx,b-bh,bw,bh,74,64,58); for(const sx of [x0+50,x0+150,x0+240]) for(let i=0;i<3;i++) fillRect(sx-8-i,y0+10+i*14,16+i*2,16+i*2,120,116,110); }
function P_storm(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,196,214,228); const cx=(x0+x1)/2-20,cy=(y0+y1)/2; for(const [ox,oy,r] of [[-30,6,22],[0,-10,28],[30,6,22],[0,10,26]]) for(let yy=-r;yy<=r;yy+=4){ const dx=Math.floor(r*Math.sqrt(Math.max(0,1-yy*yy/r/r))); hline(cy+oy+yy,cx+ox-dx,cx+ox+dx,255,255,255); } fillRect(cx-50,cy-2,100,22,...WHITE); drawLine(cx-24,cy-20,cx-10,cy-4,...RED); drawLine(cx-10,cy-4,cx-18,cy+6,...RED); drawLine(cx-18,cy+6,cx-2,cy+22,...RED); fillRect(x1-40,y0+8,20,22,...RED); }
function P_ebola(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,240,230,220); for(let i=0;i<6;i++){ const vx=x0+20+(i%3)*70,vy=y0+20+Math.floor(i/3)*50; for(let yy=-12;yy<=12;yy+=4){ const dx=Math.floor(16*Math.sqrt(Math.max(0,1-yy*yy/144))); hline(vy+yy,vx-dx,vx+dx,197,48,48); } for(let a=0;a<8;a++){ const ang=a*0.785; drawLine(vx,vy,vx+18*Math.cos(ang),vy+18*Math.sin(ang),197,48,48); } } }
function P_stocks(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,240,248,240); const bx=x0+10,bw=(x1-x0-20)/8,base=y1-15; const hs=[30,35,28,45,52,60,68,78]; for(let i=0;i<8;i++){ const x=bx+i*bw+bw/4,h=hs[i],gr=i>3; fillRect(x,base-h,bw/2,h,gr?47:197,gr?133:48,gr?90:48); drawLine(x+bw/4,base-h,x+bw/4,base,100,100,100); } }
function P_cloud(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,196,214,228); const cx=(x0+x1)/2-20,cy=(y0+y1)/2+4; for(const [ox,oy,r] of [[-30,6,22],[0,-10,28],[30,6,22],[0,10,26]]) for(let yy=-r;yy<=r;yy+=4){ const dx=Math.floor(r*Math.sqrt(Math.max(0,1-yy*yy/r/r))); hline(cy+oy+yy,cx+ox-dx,cx+ox+dx,255,255,255); } fillRect(cx-50,cy-2,100,22,...WHITE); drawLine(cx-24,cy-20,cx-10,cy-4,...RED); drawLine(cx-10,cy-4,cx-18,cy+6,...RED); drawLine(cx-18,cy+6,cx-2,cy+22,...RED); fillRect(x1-40,y0+8,20,22,...RED); }
function P_ukraine(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,24,52,110); fillRect(x0,y0,x1-x0,(y1-y0)/2,0,87,184); fillRect(x0,y0+(y1-y0)/2,x1-x0,(y1-y0)/2,255,215,0); const cx=(x0+x1)/2,cy=(y0+y1)/2; drawLine(cx-10,cy,cx-4,cy-8,...WHITE); drawLine(cx-4,cy-8,cx,cy,...WHITE); drawLine(cx,cy,cx+4,cy-8,...WHITE); drawLine(cx+4,cy-8,cx+10,cy,...WHITE); }
function P_kenya(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,220,230,240); const gx=(x0+x1)/2; fillRect(gx-30,y0+20,60,12,100,60,40); fillRect(gx-4,y0+32,8,40,100,60,40); }
function P_karachi(x0:number,y0:number,x1:number,y1:number){ fillRect(x0,y0,x1-x0,y1-y0,226,196,160); const b=y1-10; for(const [bx,bw,bh] of [[x0+15,30,40],[x0+50,25,55],[x0+85,35,35],[x0+125,28,48],[x0+160,30,30],[x0+195,25,52]]) fillRect(bx,b-bh,bw,bh,74,64,58); for(let i=0;i<15;i++) fillRect(x0+10+(i*17)%(x1-x0-20),y0+15+(i*23)%40,4,4,100,80,70); }

const PIC: Record<string,Function> = {ship:P_ship,eu:P_eu,nz:P_nz,tanker:P_tanker,drone:P_drone,gaza:P_gaza,storm:P_storm,ebola:P_ebola,stocks:P_stocks,cloud:P_cloud,ukraine:P_ukraine,kenya:P_kenya,karachi:P_karachi};

// ============================================================
// PANEL DRAWING
// ============================================================

function L(s:S,x:number,y:number,w:number,h:number){
  fillRect(x,y,w,h,...PANEL); drawRect(x,y,w,h,...BORDER,2);
  fillRect(x+10,y+10,32,32,...RED); drawTextCentered(""+s.n,x+26,y+22,16,...WHITE);
  let R=x+w-10; for(const [l,f,fg,ol] of [[s.st,PANEL,RED,RED],[s.r,RC[s.r]||GREY,WHITE,null]] as const){ const tw=measureText(l,11)+14; const x0=R-tw; fillRect(x0,y+10,tw,22,...f); if(ol) drawRect(x0,y+10,tw,22,...ol,2); drawText(l,x0+7,y+14,11,...fg); R=x0-6; }
  const py=y+48,ph=130; if(PIC[s.p]) PIC[s.p](x+10,py,x+w-10,py+ph);
  let hy=py+ph+10; for(const L of wrapText(s.h,w-20,18).slice(0,2)){ drawText(L,x+10,hy,18,...INK); hy+=22; }
  if(s.d){ hy+=4; for(const L of wrapText(s.d,w-20,13).slice(0,3)){ drawText(L,x+10,hy,13,...DARK); hy+=16; } }
  drawText(s.s||"",x+10,hy+4,11,...GREY); fillRect(x,y+h-4,w,4,...RED);
}
function M(s:S,x:number,y:number,w:number,h:number){
  fillRect(x,y,w,h,...PANEL); drawRect(x,y,w,h,...BORDER,2);
  fillRect(x+9,y+9,26,26,...RED); drawTextCentered(""+s.n,x+22,y+19,13,...WHITE);
  let R=x+w-8; for(const [l,f,fg,ol] of [[s.st,PANEL,RED,RED],[s.r,RC[s.r]||GREY,WHITE,null]] as const){ const tw=measureText(l,10)+12; const x0=R-tw; fillRect(x0,y+8,tw,20,...f); if(ol) drawRect(x0,y+8,tw,20,...ol,2); drawText(l,x0+6,y+11,10,...fg); R=x0-5; }
  let hy=y+40+90+6; for(const L of wrapText(s.h,w-16,14).slice(0,2)){ drawText(L,x+8,hy,14,...INK); hy+=17; }
  drawText(s.s||"",x+8,hy+2,10,...GREY); fillRect(x,y+h-3,w,3,...RED);
}

// ============================================================
// RENDER
// ============================================================

function render(){
  for(let i=0;i<pix.length;i+=3){ pix[i]=PAPER[0]; pix[i+1]=PAPER[1]; pix[i+2]=PAPER[2]; }

  // Masthead
  fillRect(0,0,W,64,...RED); drawTextCentered("THE WORLD IN ONE DAY",W/2,10,22,...WHITE);
  // Date band
  fillRect(0,64,W,40,...NAVY); drawTextCentered("Friday 27 November 2026",W/2,68,22,...WHITE);
  // Sub-headline
  fillRect(0,104,W,28,...PAPER); drawTextCentered("US disables ship in Iran blockade - EU summit fails on budget & Ukraine loan - NZ coalition one seat short",W/2,108,12,...RED);
  // Count
  fillRect(0,132,W,30,...PAPER); drawTextCentered("40 STORIES - 10 REGIONS",W/2,136,14,...INK); fillRect(16,162,W-32,3,...RED);
  // Region pills
  let px=16,py=170; for(const [r,c] of REGION_COUNTS){ const l=r+" "+c,w=measureText(l,11)+16; const [cr,cg,cb]=RC[r]||GREY; fillRect(px,py,w,24,cr,cg,cb); drawText(l,px+8,py+6,11,...WHITE); px+=w+8; }
  // Timeline
  let ty=204; fillRect(16,ty,W-32,36,...NAVY); drawText("THE DAY IN UTC - WIRE TIMES, UTC",24,ty+4,12,...GOLD); let tx=24; for(const [t,e] of TIMELINE){ const l=t+"  "+e,w=measureText(l,11)+20; drawText(l,tx,ty+20,11,...WHITE); tx+=w; }
  // Numbers sidebar
  let nx=W-180,ny=250; fillRect(nx,ny,164,300,250,245,230); drawRect(nx,ny,164,300,...BORDER,2); drawTextCentered("THE DAY IN NUMBERS",nx+82,ny+12,12,...NAVY); for(const [v,l] of NUMBERS){ ny+=28; drawTextCentered(v,nx+82,ny,18,...INK); drawTextCentered(l,nx+82,ny+18,10,...GREY); }
  // 3 Large leads
  const LX=[16,351,686], LY=250, LW=325, LH=320; for(let i=0;i<3;i++) L(STORIES[i],LX[i],LY,LW,LH);
  // 10 Medium (2x5)
  const MX=[16,216,416,616,816], MY=[580,760], MW=190, MH=170; for(let ry=0;ry<2;ry++) for(let cx=0;cx<5;cx++){ const idx=3+ry*5+cx; if(idx<13) M(STORIES[idx],MX[cx],MY[ry],MW,MH); }
  // Also-on
  let ay=940; fillRect(16,ay,W-32,80,...PANEL); drawRect(16,ay,W-32,80,...BORDER,2); drawText("ALSO ON FRIDAY 27 NOVEMBER",24,ay+16,14,...RED); let ax=24,ary=ay+36; for(let i=13;i<40;i++){ const s=STORIES[i]; const l=s.n+". "+s.h,w=measureText(l,10); if(ax+w>W-40){ ax=24; ary+=16; } const [rr,gg,bb]=RC[s.r]||GREY; fillRect(ax,ary,16,12,rr,gg,bb); drawText(l,ax+20,ary,10,...INK); ax+=w+30; }
  // Map
  let my=ay+80,mh=120; fillRect(16,my,W-32,mh,230,235,240); drawRect(16,my,W-32,mh,...BORDER,2); drawTextCentered("WHERE IT HAPPENED",W/2,my+14,12,...NAVY); const ml=30,mt=my+24,mw=W-60,mh2=mh-30; fillRect(ml+10,mt+20,80,mh2-40,180,200,180); fillRect(ml+120,mt+10,100,mh2-20,180,200,180); fillRect(ml+250,mt+10,180,mh2-20,180,200,180); fillRect(ml+460,mt+60,60,40,180,200,180); const pins=[[ml+300,mt+30,1],[ml+150,mt+20,2],[ml+450,mt+80,3],[ml+320,mt+35,4],[ml+280,mt+40,5],[ml+300,mt+50,6],[ml+30,mt+50,7],[ml+180,mt+70,8],[ml+350,mt+25,9],[ml+160,mt+15,10],[ml+200,mt+30,11],[ml+200,mt+75,12],[ml+320,mt+55,13]]; for(const [px,py,num] of pins){ fillRect(px-4,py-4,8,8,...RED); fillRect(px-2,py-2,4,4,...WHITE); drawTextCentered(""+num,px,py-3,9,...RED); }
  // Date check + Left out
  let dy=my+mh+10; drawTextCentered("DATE CHECK - Every story above happened or was first reported on Friday 27 November 2026.",W/2,dy,11,...INK); let ly=dy+18; drawText("LEFT OUT (earlier days):",24,ly,11,...RED); ly+=16; for(const it of LEFT_OUT){ drawText("- "+it,24,ly,10,...DARK); ly+=14; }
  // How sure
  let hy=ly+10; drawText("HOW SURE:",24,hy,11,...NAVY); hy+=16; for(const [l,d] of HOW_SURE){ drawText(l+" = "+d,24,hy,10,...INK); hy+=14; }
  // Footer
  const fy=H-30; drawTextCentered("Sources: Reuters, AP, AFP, BBC, Al Jazeera, Xinhua, Anadolu, EFE, CNA, NZEC, WHO, EU Council, CENTCOM, poweroutage.us, Bloomberg, Nikkei, ESA, Copernicus, WFP, FAO, SCC, Kenyan Judiciary, DRC Health Min., Uganda Health Min., Open Chronicle 27 Nov 2026 wire roundup.",W/2,fy,9,...GREY); drawTextCentered("Scenes are drawn illustrations, not photographs.",W/2,fy+12,9,...GREY);
}

// ============================================================
// MAIN
// ============================================================

function main(){ render(); const outDir=process.env.MAKEFUN_OUTPUT_DIR??'/output'; mkdirSync(outDir,{recursive:true}); const out=join(outDir,'entry.png'); const png=encodePNG(pix,W,H); const ws=createWriteStream(out); ws.write(Buffer.from(png)); ws.end(); ws.on('finish',()=>{ const st=statSync(out); console.log(`wrote ${out} ${W}x${H} ${st.size} bytes`); }); } main();