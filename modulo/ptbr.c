/* Refuge PT-BR: swaps the text the client shows for its translation, in memory.
 *
 * Four places see all of it, and each is hooked after the client did its work:
 *   GET_PACKET    every complete server packet (NPC dialogue, menus, notices)
 *   LOAD_BUFFER   every Lua table inside the GRFs (skills, buffs, options)
 *   LOAD_FILE     every Lua table in System (items, achievements, maps)
 *   LOAD_TABLE    msgstringtable.txt (windows, buttons, errors)
 * The dictionary is keyed on the English text, so a patch that brings new
 * files keeps working: what is new or reworded shows in English until it is
 * translated. Nothing sent to the server is touched, and the one game file that
 * is rewritten (achievements, see below) keeps its original beside the dictionary.
 *
 * Mss32.dll loads every *.asi of the game folder, so installing is dropping
 * the file and removing is deleting it.
 */
#include <windows.h>

#define BUF_MAX 0xF000
#define PACKET_MAX 0x5000   /* the client receives into one global buffer; its next variable is 0x6040 bytes later */
#define NAME_MAX 64         /* longest "Name" looked for before " : " */
#define GROUP 24            /* most source lines one translation may join */
#define VAR 1               /* marks a variable part; in Portuguese it is followed by '1'..'9' */
#define NUM 2               /* any number, in the keys of the client texts; they return in the same order */
#define NUMS 400

typedef struct { unsigned rva; unsigned char sig[16]; unsigned cut; } Spot;   /* cut = whole instructions, at least 5 bytes; 0xcc in sig = any */
static const Spot GET_PACKET  = {0x4996a0, {0x55,0x8b,0xec,0x83,0xec,0x18,0x8d,0x45,0xfc,0x56,0x57,0x8d,0x79,0x3c,0x50,0x6a}, 6};
static const Spot LOAD_BUFFER = {0x06d2f0, {0x55,0x8b,0xec,0x83,0xec,0x08,0x8b,0x45,0x0c,0xff,0x75,0x14,0x89,0x45,0xf8,0x8b}, 6};
static const Spot LOAD_FILE   = {0x06d320, {0x55,0x8b,0xec,0x81,0xec,0x14,0x02,0x00,0x00,0xa1,0xcc,0xcc,0xcc,0xcc,0x33,0xc5}, 9};
static const Spot LOAD_TABLE  = {0x0c4050, {0x55,0x8b,0xec,0x6a,0xff,0x68,0xcc,0xcc,0xcc,0xcc,0x64,0xa1,0x00,0x00,0x00,0x00}, 5};

typedef struct { unsigned h; const char *en, *pt; } Entry;
static Entry *table; static unsigned mask;
static const char **tmpl; static unsigned ntmpl;   /* pairs en, pt */
static const char *seal[64]; static unsigned nseal;  /* the same, for the seal notes kept inside binkw32.dll */
static char *dict; static unsigned dict_hash; static HANDLE logf = INVALID_HANDLE_VALUE;
static char tmp[BUF_MAX + 16];

void *memcpy(void *d, const void *s, size_t n) { char *a = d; const char *b = s; while (n--) *a++ = *b++; return d; }
void *memset(void *d, int c, size_t n) { char *a = d; while (n--) *a++ = (char)c; return d; }
static unsigned len(const char *s) { unsigned n = 0; while (s[n]) n++; return n; }
static int same(const char *a, const char *b, unsigned n) { while (n--) if (*a++ != *b++) return 0; return 1; }
static unsigned hash(const char *s, unsigned n) { unsigned h = 2166136261u; while (n--) h = (h ^ (unsigned char)*s++) * 16777619u; return h ? h : 1; }

static const char *exact(const char *s, unsigned n) {
    if (!table) return 0;
    unsigned h = hash(s, n), i = h & mask;
    for (; table[i].h; i = (i + 1) & mask)
        if (table[i].h == h && len(table[i].en) == n && same(table[i].en, s, n)) return table[i].pt;
    return 0;
}

/* "Oh,\1 !" against a real line; the variable parts are carried over */
static int match(const char *en, const char *s, unsigned n, const char **cap, unsigned *capn, int k) {
    const char *end = s + n;
    while (*en && *en != VAR) { if (s >= end || *s != *en) return 0; s++; en++; }
    if (!*en) return s == end;
    en++;
    if (k >= 9) return 0;
    cap[k] = s;
    for (;; s++) {
        capn[k] = (unsigned)(s - cap[k]);
        if ((!*en && s == end) || (*en && match(en, s, (unsigned)(end - s), cap, capn, k + 1))) return 1;
        if (s >= end) return 0;
    }
}

/* what a script put in a variable may be a sentence of its own ("... - MOVE!"), or one of the listed words (V in the dictionary) */
static const char *value(const char *s, unsigned n) {
    char k[40]; const char *t; if (n < 2) return 0;
    if (n < sizeof k) { k[0] = 'V'; memcpy(k + 1, s, n); if ((t = exact(k, n + 1))) return t; }
    if (n < 16) return 0;
    for (unsigned i = 0; i < n; i++) if (s[i] == ' ') return exact(s, n);
    return 0;
}

/* writes the translation of s[0..n) to out; returns its length or -1 when unknown */
static int translate(const char *s, unsigned n, char *out, unsigned room) {
    const char *pt = exact(s, n);
    if (pt) { unsigned m = len(pt); if (m > room) return -1; memcpy(out, pt, m); return (int)m; }
    const char *cap[10]; unsigned capn[10];
    for (unsigned i = 0; i < ntmpl; i++) {
        memset(capn, 0, sizeof capn);
        if (!match(tmpl[2 * i], s, n, cap, capn, 0)) continue;
        unsigned o = 0;
        for (pt = tmpl[2 * i + 1]; *pt; pt++) {
            if (*pt == VAR && pt[1] >= '1' && pt[1] <= '9') {
                int k = *++pt - '1';
                const char *v = value(cap[k], capn[k]); unsigned vn = v ? len(v) : capn[k];
                if (o + vn > room) return -1;
                memcpy(out + o, v ? v : cap[k], vn); o += vn;
            } else { if (o >= room) return -1; out[o++] = *pt; }
        }
        return (int)o;
    }
    return -1;
}

/* ---- keys of the client texts: every number is written NUM, so a patch that only changes values stays translated ---- */
typedef struct { const char *s; unsigned n; } Num;
static int digit(char c) { return c >= '0' && c <= '9'; }
static int hex(char c) { return digit(c) || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F'); }
/* appends s[0..n) to key at k; returns the new length, or 0 when it does not fit */
static unsigned keyed(char *key, unsigned k, unsigned room, const char *s, unsigned n, Num *nums, unsigned *count) {
    for (unsigned i = 0; i < n;) {
        if (k + 8 > room) return 0;
        if (s[i] == '^' && i + 6 < n) {
            unsigned j = 1; while (j < 7 && hex(s[i + j])) j++;
            if (j == 7) { memcpy(key + k, s + i, 7); k += 7; i += 7; continue; }
        }
        if (digit(s[i])) {
            unsigned a = i; while (i < n && digit(s[i])) i++;
            while (i + 1 < n && (s[i] == '.' || s[i] == ',') && digit(s[i + 1])) { i++; while (i < n && digit(s[i])) i++; }
            if (*count >= NUMS) return 0;
            nums[*count].s = s + a; nums[(*count)++].n = i - a; key[k++] = NUM; continue;
        }
        key[k++] = s[i++];
    }
    return k;
}

static void note(const char *s, unsigned n) {
    DWORD w; if (logf == INVALID_HANDLE_VALUE || !n) return;
    WriteFile(logf, s, n, &w, 0); WriteFile(logf, "\r\n", 2, &w, 0);
}

static void packet(unsigned char *p, unsigned short *size) {
    unsigned id = *(unsigned short *)p, at, total = *(unsigned short *)(p + 2);
    switch (id) {
        case 0x0b4: case 0x0b7: case 0x08d: at = 8; break;   /* dialogue, menu, NPC speech */
        case 0x08e: case 0x09a: case 0x17f: at = 4; break;   /* own chat window, broadcast, guild line */
        case 0x8b3: at = 8; break;                           /* text over a head */
        case 0x2c1: at = 12; break;                          /* coloured line */
        case 0x1c3: at = 16; break;                          /* coloured broadcast */
        default: return;
    }
    if (total <= at || total > BUF_MAX) return;
    const char *s = (const char *)p + at; unsigned n = 0, o = 0; int hit = 0;
    while (n < total - at && s[n]) n++;
    if (id == 0x0b7) {
        for (unsigned i = 0; i <= n;) {
            unsigned j = i; while (j < n && s[j] != ':') j++;
            int m = translate(s + i, j - i, tmp + o, 4000 - (o < 4000 ? o : 4000));
            if (m >= 0) hit = 1; else { note(s + i, j - i); m = (int)(j - i); if (o + m > BUF_MAX - 4096) return; memcpy(tmp + o, s + i, m); }
            o += m; if (j < n) tmp[o++] = ':';
            i = j + 1;
        }
    } else {
        int m = translate(s, n, tmp, 8000);
        if (m < 0 && id == 0x09a && n > 4 && (same(s, "blue", 4) || same(s, "ssss", 4))) {   /* the colour of a broadcast */
            m = translate(s + 4, n - 4, tmp + 4, 7000); if (m >= 0) { memcpy(tmp, s, 4); m += 4; }
        }
        if (m < 0 && id != 0x0b4 && id != 0x09a)              /* "Name : line" */
            for (unsigned i = 0; i + 3 < n && i < NAME_MAX; i++) if (s[i] == ' ' && s[i+1] == ':' && s[i+2] == ' ') {
                m = translate(s + i + 3, n - i - 3, tmp + i + 3, 7000);
                if (m >= 0) { memcpy(tmp, s, i + 3); m += (int)i + 3; }
                break;
            }
        if (m >= 0) { hit = 1; o = (unsigned)m; } else note(s, n);
    }
    if (!hit || (o > n && at + o + 1 > PACKET_MAX)) return;      /* it would not fit: stay in English */
    memcpy(p + at, tmp, o); p[at + o] = 0;
    *(unsigned short *)(p + 2) = (unsigned short)(at + o + 1);
    if (size) *size = (unsigned short)(at + o + 1);
}

typedef unsigned char (__fastcall *GetPacket)(void *self, void *edx, unsigned char *out, unsigned short *size);
static GetPacket original;
static unsigned char __fastcall hooked(void *self, void *edx, unsigned char *out, unsigned short *size) {
    unsigned char ok = original(self, edx, out, size);
    if (ok) packet(out, size);
    return ok;
}

static int load(const char *path) {
    HANDLE f = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING, 0, 0);
    if (f == INVALID_HANDLE_VALUE) return 0;
    DWORD size = GetFileSize(f, 0), got = 0; HANDLE heap = GetProcessHeap();
    dict = HeapAlloc(heap, HEAP_ZERO_MEMORY, size + 2);
    int ok = dict && ReadFile(f, dict, size, &got, 0) && got == size && size > 8 && same(dict, "PTBR2\n", 6);
    CloseHandle(f); if (!ok) return 0;
    dict_hash = hash(dict, size);
    for (unsigned i = 6; i < size; i++) dict[i] ^= 0xa5;          /* the game has secrets: nobody should read them by opening the file */
    unsigned count = 0, vars = 0; char *p, *end = dict + size;
    for (p = dict + 6; p < end;) { char *en = p; p += len(p) + 1; p += len(p) + 1; count++; for (; *en; en++) if (*en == VAR) { vars++; break; } }
    for (mask = 1024; mask < count * 2; mask <<= 1); 
    table = HeapAlloc(heap, HEAP_ZERO_MEMORY, mask * sizeof(Entry)); tmpl = HeapAlloc(heap, HEAP_ZERO_MEMORY, (vars + 1) * 2 * sizeof(char *));
    if (!table || !tmpl) return 0;
    mask--;
    for (p = dict + 6; p < end;) {
        char *en = p; p += len(p) + 1; char *pt = p; p += len(p) + 1;
        if (*en == 3) { if (nseal < 31) { seal[2 * nseal] = en + 1; seal[2 * nseal++ + 1] = pt; } continue; }
        int v = 0; for (char *c = en; *c; c++) if (*c == VAR) { v = 1; break; }
        if (v) { tmpl[2 * ntmpl] = en; tmpl[2 * ntmpl + 1] = pt; ntmpl++; continue; }
        unsigned h = hash(en, len(en)), i = h & mask; while (table[i].h) i = (i + 1) & mask;
        table[i].h = h; table[i].en = en; table[i].pt = pt;
    }
    return 1;
}

/* ---- Lua sources and the message table ---- */

static char kind;           /* which table is being read; first byte of its keys */
static const struct { const char *mark; char kind; } KINDS[] = {
    {"SKILL_DESCRIPT", 'S'}, {"COLOR_TITLE_BUFF", 'B'}, {"NameTable_VAR", 'O'}, {"achievement_tbl", 'A'}, {"mapTbl", 'P'},
    {"QuestInfoList", 'Q'}, {"SetupMSG", 'C'}, {"identifiedDescriptionName", 'I'}, {"title_tbl", 'T'}, {"SignBoardList", 'G'}, {"HelpMsgStr", 'H'}, {0, 0}};

static int has(const char *s, unsigned n, const char *w) {
    unsigned k = len(w); if (n < k) return 0;
    for (unsigned i = 0; i + k <= n; i++) if (s[i] == *w && same(s + i, w, k)) return 1;
    return 0;
}
static char kind_of(const char *s, unsigned n) {
    if (n > 1400) n = 1400;
    for (int i = 0; KINDS[i].mark; i++) if (has(s, n, KINDS[i].mark)) return KINDS[i].kind;
    return 0;
}

/* next string literal at or after i: sets a..b to its inside, returns the index after it, 0 at the end */
static unsigned literal(const char *s, unsigned n, unsigned i, unsigned *a, unsigned *b) {
    while (i < n) {
        char c = s[i];
        if (c == '-' && i + 1 < n && s[i+1] == '-') { while (i < n && s[i] != '\n') i++; continue; }
        if (c == '"' || c == '\'') {
            unsigned j = i + 1; while (j < n && s[j] != c) { if (s[j] == '\n') break; j += s[j] == '\\' ? 2 : 1; }
            if (j < n && s[j] == c) { *a = i + 1; *b = j; return j + 1; }
        }
        i++;
    }
    return 0;
}
static int only_space(const char *s, unsigned i, unsigned j) {
    for (; i < j; i++) if (s[i] != ',' && s[i] != ' ' && s[i] != '\t' && s[i] != '\r' && s[i] != '\n') return 0;
    return 1;
}

/* Returns a translated copy of a Lua source, or 0 when nothing in it is known. */
static char *lua_source(const char *s, unsigned n, unsigned *outn) {
    if (!table || n < 40 || (unsigned char)*s == 0x1b || !(kind = kind_of(s, n))) return 0;
    char *out = HeapAlloc(GetProcessHeap(), 0, n + n / 2 + 65536); static char key[8192]; static Num nums[NUMS]; if (!out) return 0;
    unsigned room = n + n / 2 + 60000, o = 0, copied = 0, i = 0, hits = 0, a[GROUP], b[GROUP], e[GROUP];
    for (;;) {
        unsigned next = literal(s, n, i, &a[0], &b[0]); if (!next) break;
        e[0] = next;
        /* K<kind><first line> holds how many lines the longest group starting here has */
        const char *pt = 0; unsigned best = 0, m = b[0] - a[0], count = 0, extra = 0;
        if (m && m < 3000) {
            key[0] = 'K'; key[1] = kind;
            unsigned k = keyed(key, 2, sizeof key, s + a[0], m, nums, &count);
            const char *most = k ? exact(key, k) : 0;
            if (most) {
                unsigned want = (unsigned char)*most - ' ', got = 1;
                if (want > GROUP) want = GROUP;
                const char *t = exact(key + 1, k - 1); if (t) { pt = t; best = 1; }
                while (got < want) {
                    unsigned nx = literal(s, n, e[got-1], &a[got], &b[got]);
                    if (!nx || !only_space(s, e[got-1], a[got] - 1) || k + 1 >= sizeof key) break;
                    key[k++] = '\n'; k = keyed(key, k, sizeof key, s + a[got], b[got] - a[got], nums, &count); if (!k) break;
                    e[got++] = nx;
                    if ((t = exact(key + 1, k - 1))) { pt = t; best = got; }
                }
            }
        }
        if (!pt) { i = next; continue; }
        for (unsigned j = 0; j < count; j++) extra += nums[j].n;
        unsigned upto = a[0]; if (o + (upto - copied) + len(pt) * 3 + extra + 64 > room) break;
        memcpy(out + o, s + copied, upto - copied); o += upto - copied;
        for (unsigned v = 0; *pt; pt++)
            if (*pt == '\n') { memcpy(out + o, "\",\"", 3); o += 3; }
            else if (*pt == NUM) { if (v < count) { memcpy(out + o, nums[v].s, nums[v].n); o += nums[v++].n; } }
            else out[o++] = *pt;
        copied = b[best-1]; i = e[best-1]; hits++;
    }
    if (!hits || o + (n - copied) > room + 5000) { HeapFree(GetProcessHeap(), 0, out); return 0; }
    memcpy(out + o, s + copied, n - copied); o += n - copied; *outn = o; return out;
}

static char *slurp(const char *path, unsigned *n) {
    HANDLE f = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING, 0, 0); if (f == INVALID_HANDLE_VALUE) return 0;
    DWORD size = GetFileSize(f, 0), got = 0; char *s = size && size < 80000000 ? HeapAlloc(GetProcessHeap(), 0, size + 1) : 0;
    if (s && (!ReadFile(f, s, size, &got, 0) || got != size)) { HeapFree(GetProcessHeap(), 0, s); s = 0; }
    CloseHandle(f); if (s) { s[size] = 0; *n = size; } return s;
}
static int spill(const char *path, const char *s, unsigned n) {
    HANDLE f = CreateFileA(path, GENERIC_WRITE, 0, 0, CREATE_ALWAYS, 0, 0); if (f == INVALID_HANDLE_VALUE) return 0;
    DWORD w = 0; int ok = WriteFile(f, s, n, &w, 0) && w == n; CloseHandle(f); return ok;
}

/* The client reads the achievements before it loads this module, so that one file is translated on disk.
 * The original waits in PTBR\. A patch that brings a new file is noticed here and shows from the next start on.
 * game ends in a backslash. Returns 1 when the file on disk is the translated one. */
static const char MARK[] = "\n--PTBR ";
static int achievements(const char *game) {
    char real[MAX_PATH + 64], kept[MAX_PATH + 64]; unsigned g = len(game), n = 0, m = 0, at, stamp = 0; int ok = 0; if (g > MAX_PATH || !table) return 0;
    memcpy(real, game, g); memcpy(real + g, "System\\achievement_list_EN.lub", 31);
    memcpy(kept, game, g); memcpy(kept + g, "PTBR\\achievement_list_EN.lub", 29);
    char end[24]; memcpy(end, MARK, 8); for (unsigned i = 0; i < 8; i++) { stamp = dict_hash >> (28 - 4 * i) & 15; end[8 + i] = "0123456789abcdef"[stamp]; } end[16] = '\n';
    char *s = slurp(real, &n), *t = 0; if (!s) return 0;
    at = n > 17 ? n - 17 : 0;
    if (n > 17 && same(s + at, MARK, 8)) {
        if (same(s + at, end, 17)) { HeapFree(GetProcessHeap(), 0, s); return 1; }
        HeapFree(GetProcessHeap(), 0, s); if (!(s = slurp(kept, &n))) return 0;      /* an older dictionary wrote it: start again from the original */
    } else if (!spill(kept, s, n)) { HeapFree(GetProcessHeap(), 0, s); return 0; }
    if ((t = lua_source(s, n, &m))) { memcpy(t + m, end, 17); ok = spill(real, t, m + 17); if (!ok) spill(real, s, n); HeapFree(GetProcessHeap(), 0, t); }
    HeapFree(GetProcessHeap(), 0, s); return ok;
}

typedef int (__cdecl *LoadBuffer)(void *L, const char *s, unsigned n, const char *name);
typedef int (__cdecl *LoadFile)(void *L, const char *name);
typedef unsigned char (__fastcall *LoadTable)(void *self, void *edx, const char ***list, const char *name, int mode);
static LoadBuffer load_buffer; static LoadFile load_file; static LoadTable load_table;

static int __cdecl on_buffer(void *L, const char *s, unsigned n, const char *name) {
    unsigned m; char *t = s ? lua_source(s, n, &m) : 0;
    if (!t) return load_buffer(L, s, n, name);
    int r = load_buffer(L, t, m, name);
    HeapFree(GetProcessHeap(), 0, t); return r ? load_buffer(L, s, n, name) : 0;   /* never leave the client without its table */
}
static int __cdecl on_file(void *L, const char *name) {
    if (name) note(name, len(name));
    HANDLE f = name ? CreateFileA(name, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING, 0, 0) : INVALID_HANDLE_VALUE;
    if (f == INVALID_HANDLE_VALUE) return load_file(L, name);
    DWORD n = GetFileSize(f, 0), got = 0; char *s = n && n < 80000000 ? HeapAlloc(GetProcessHeap(), 0, n + 1) : 0, *t = 0; unsigned m = 0;
    if (s && ReadFile(f, s, n, &got, 0) && got == n) t = lua_source(s, n, &m);
    CloseHandle(f);
    int r; if (t) { r = load_buffer(L, t, m, name); HeapFree(GetProcessHeap(), 0, t); if (r) r = load_file(L, name); } else r = load_file(L, name);
    if (s) HeapFree(GetProcessHeap(), 0, s);
    return r;
}
static unsigned char __fastcall on_table(void *self, void *edx, const char ***list, const char *name, int mode) {
    unsigned char ok = load_table(self, edx, list, name, mode);
    if (ok && name && (*name == 'm' || *name == 'M') && has(name, len(name), "tringTable"))
        for (const char **p = list[0]; p < list[1]; p++) {
            static char key[4096]; static Num nums[NUMS]; unsigned n = *p ? len(*p) : 0, count = 0, extra = 0, v = 0; if (!n || n > 3000) continue;
            key[0] = 'M'; unsigned k = keyed(key, 1, sizeof key, *p, n, nums, &count); const char *pt = k ? exact(key, k) : 0, *c; if (!pt) continue;
            if (!count) { *p = pt; continue; }
            for (unsigned i = 0; i < count; i++) extra += nums[i].n;
            char *t = HeapAlloc(GetProcessHeap(), 0, len(pt) + extra + 1), *w = t; if (!t) continue;      /* lives as long as the client */
            for (c = pt; *c; c++) if (*c == NUM) { if (v < count) { memcpy(w, nums[v].s, nums[v].n); w += nums[v++].n; } } else *w++ = *c;
            *w = 0; *p = t;
        }
    return ok;
}

static void *detour(unsigned char *base, const Spot *spot, void *to) {
    unsigned char *fn = base + spot->rva, *t; DWORD old;
    for (unsigned i = 0; i < sizeof spot->sig; i++) if (spot->sig[i] != 0xcc && spot->sig[i] != fn[i]) return 0;   /* another executable: stay in English */
    t = VirtualAlloc(0, 32, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE); if (!t) return 0;
    memcpy(t, fn, spot->cut); t[spot->cut] = 0xe9; *(int *)(t + spot->cut + 1) = (int)(fn - t - 5);
    if (!VirtualProtect(fn, 8, PAGE_EXECUTE_READWRITE, &old)) return 0;
    fn[0] = 0xe9; *(int *)(fn + 1) = (int)((unsigned char *)to - (fn + 5));
    VirtualProtect(fn, 8, old, &old); FlushInstructionCache(GetCurrentProcess(), fn, 8);
    return t;
}

/* The notes of the Eight Seals are one long text inside binkw32.dll. Each phrase is written over in place and
 * filled with spaces, so nothing moves. */
static void seals(void) {
    static const char HEAD[] = "OS OITO SELOS"; unsigned char *base = (unsigned char *)GetModuleHandleA("binkw32.dll"); if (!base || !nseal) return;
    IMAGE_NT_HEADERS *nt = (void *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew); IMAGE_SECTION_HEADER *sec = IMAGE_FIRST_SECTION(nt); DWORD old;
    for (unsigned n = 0; n < nt->FileHeader.NumberOfSections; n++) {
        char *s = (char *)base + sec[n].VirtualAddress; unsigned size = sec[n].Misc.VirtualSize; if (sec[n].Characteristics & IMAGE_SCN_MEM_EXECUTE) continue;
        for (unsigned i = 0; i + sizeof HEAD < size; i++) {
            if (s[i] != 'O' || !same(s + i, HEAD, sizeof HEAD - 1)) continue;
            unsigned end = i; while (end < size && s[end]) end++;
            if (!VirtualProtect(s + i, end - i, PAGE_READWRITE, &old)) return;
            for (unsigned k = 0; k < nseal; k++) {
                const char *en = seal[2 * k], *pt = seal[2 * k + 1]; unsigned a = len(en), b = len(pt); if (b > a) continue;
                for (unsigned j = i; j + a <= end; j++) if (s[j] == *en && same(s + j, en, a)) { memcpy(s + j, pt, b); memset(s + j + b, ' ', a - b); j += a - 1; }
            }
            VirtualProtect(s + i, end - i, old, &old); i = end;
        }
    }
}

static void install(void) {
    unsigned char *base = (unsigned char *)GetModuleHandleA(0);
    IMAGE_NT_HEADERS *nt = (void *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew);
    if (GET_PACKET.rva + 64 > nt->OptionalHeader.SizeOfImage) return;
    char path[MAX_PATH]; unsigned n = GetModuleFileNameA(0, path, MAX_PATH - 24);
    while (n && path[n - 1] != '\\') n--;
    memcpy(path + n, "PTBR\\textos.dat", 16); if (!load(path)) return;
    memcpy(path + n, "PTBR\\faltando.on", 17);
    if (GetFileAttributesA(path) != INVALID_FILE_ATTRIBUTES) {
        memcpy(path + n, "PTBR\\faltando.txt", 18); logf = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, 0, CREATE_ALWAYS, 0, 0);
    }
    original = detour(base, &GET_PACKET, hooked);
    if ((load_buffer = detour(base, &LOAD_BUFFER, on_buffer))) load_file = detour(base, &LOAD_FILE, on_file);
    load_table = detour(base, &LOAD_TABLE, on_table);
    path[n] = 0; achievements(path); if (original) seals();
}

BOOL WINAPI DllMain(HINSTANCE self, DWORD why, LPVOID x) {
    if (why == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(self); install();
        if (original) { HMODULE pin; GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_PIN | GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, (LPCSTR)self, &pin); }
    }
    return TRUE;
}

#ifdef TESTE
/* test entry: load a dictionary and run one packet through the same code */
__declspec(dllexport) char *__cdecl t_lua(const char *s, unsigned n, unsigned *m) { return lua_source(s, n, m); }
__declspec(dllexport) int __cdecl t_load(const char *path) { return load(path); }
__declspec(dllexport) int __cdecl t_packet(unsigned char *p) { unsigned short s = *(unsigned short *)(p + 2); packet(p, &s); return s; }
#endif
