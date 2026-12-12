// aq-keepfb.so — LD_PRELOAD para Hyprland/Aquamarine en la uke (6-dic-2026, informe
// docs/informes/pantalla-gpu/TIRONES-PAGER-20261206.md).
//
// Problema: con msm.separate_gpu_kms=1 la GPU (renderD128) y la DPU (card1) son dos dispositivos
// DRM. Aquamarine (CDRMFB::import, DRM.cpp) importa cada búfer en card1 con drmPrimeFDToHandle,
// crea el FB con drmModeAddFB2[WithModifiers] y CIERRA el handle GEM en el acto (closeHandles()).
// En msm (7.2) el mapeo IOMMU de un búfer de escaneo en la VM de KMS solo se conserva mientras
// vma_ref > 0 (handle abierto o dma-buf exportado; msm_gem.h). Sin handle, cada
// cleanup_fb del commit anterior lo desmapea entero (27 MB, ~6700 páginas, TLBI por página en un
// kworker) y el prepare_fb del siguiente lo vuelve a mapear (en el ioctl de Hyprland, con el
// ww_mutex del objeto/VM cogido por el kworker): ~4 ms por fotograma a 120 Hz.
//
// Arreglo: diferir el cierre del handle hasta que se borre el último FB que lo usa
// (drmModeCloseFB/drmModeRmFB). Así vma_ref queda en 1 mientras el FB vive y msm reutiliza el
// mapeo (lo mismo que pasa con un único dispositivo DRM). Solo actúa en el proceso «Hyprland»;
// en cualquier otro es transparente. UKE_AQ_KEEPFB=0 lo desactiva.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef int (*close_fn)(int, uint32_t);
typedef int (*addfb2_fn)(int, uint32_t, uint32_t, uint32_t, const uint32_t[4], const uint32_t[4],
                         const uint32_t[4], uint32_t *, uint32_t);
typedef int (*addfb2m_fn)(int, uint32_t, uint32_t, uint32_t, const uint32_t[4], const uint32_t[4],
                          const uint32_t[4], const uint64_t[4], uint32_t *, uint32_t);
typedef int (*rmfb_fn)(int, uint32_t);

#define MAXH 512
#define MAXFB 512
struct hent { int fd; uint32_t h; int refs; int closereq; };
struct fent { int fd; uint32_t fb; uint32_t h[4]; };
static struct hent H[MAXH];
static struct fent F[MAXFB];
static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static int active = -1;
static int dbg;
static unsigned long n_deferred, n_closed_late;
// libdrm implementa drmModeAddFB2 llamando a drmModeAddFB2WithModifiers por la PLT: solo cuenta la llamada exterior.
static __thread int depth;

static void init(void) {
    if (active >= 0) return;
    char comm[32] = {0};
    FILE *f = fopen("/proc/self/comm", "r");
    if (f) { if (fgets(comm, sizeof comm, f)) comm[strcspn(comm, "\n")] = 0; fclose(f); }
    const char *e = getenv("UKE_AQ_KEEPFB");
    const char *want = getenv("UKE_AQ_KEEPFB_COMM");
    active = !(e && strcmp(e, "0") == 0) && strcmp(comm, want ? want : "Hyprland") == 0;
    dbg = getenv("UKE_AQ_KEEPFB_DEBUG") != NULL;
    if (active && dbg) fprintf(stderr, "aq-keepfb: activo en %s\n", comm);
}
// En Hyprland se quita LD_PRELOAD del entorno para que las apps que lance no lo hereden
// (start-hyprland, que lo relanza si cae, conserva el suyo).
__attribute__((constructor)) static void ctor(void) {
    init();
    if (active && !getenv("UKE_AQ_KEEPFB_KEEPENV")) unsetenv("LD_PRELOAD");
}

static void *real(const char *name) {
    void *p = dlsym(RTLD_NEXT, name);
    if (!p) { fprintf(stderr, "aq-keepfb: falta %s\n", name); abort(); }
    return p;
}

static struct hent *hfind(int fd, uint32_t h) {
    for (int i = 0; i < MAXH; i++) if (H[i].refs > 0 && H[i].fd == fd && H[i].h == h) return &H[i];
    return NULL;
}

static void track(int fd, uint32_t fb, const uint32_t hs[4]) {
    struct fent *slot = NULL;
    for (int i = 0; i < MAXFB; i++) if (F[i].fb == 0) { slot = &F[i]; break; }
    if (!slot) return;                         // tabla llena: comportamiento original
    uint32_t u[4] = {0, 0, 0, 0};
    int n = 0;
    for (int i = 0; i < 4; i++) {
        if (!hs[i]) continue;
        int dup = 0;
        for (int j = 0; j < n; j++) if (u[j] == hs[i]) dup = 1;
        if (!dup) u[n++] = hs[i];
    }
    for (int i = 0; i < n; i++) {
        struct hent *e = hfind(fd, u[i]);
        if (!e) {
            for (int k = 0; k < MAXH; k++) if (H[k].refs == 0) { e = &H[k]; break; }
            if (!e) { u[i] = 0; continue; }    // sin sitio: ese handle se cierra cuando lo pidan
            e->fd = fd; e->h = u[i]; e->refs = 0; e->closereq = 0;
        }
        e->refs++;
    }
    slot->fd = fd; slot->fb = fb;
    memcpy(slot->h, u, sizeof u);
}

int drmModeAddFB2WithModifiers(int fd, uint32_t w, uint32_t h, uint32_t fmt, const uint32_t bo[4],
                               const uint32_t pitches[4], const uint32_t offsets[4],
                               const uint64_t mods[4], uint32_t *id, uint32_t flags) {
    static addfb2m_fn r; if (!r) r = (addfb2m_fn)real("drmModeAddFB2WithModifiers");
    depth++;
    int ret = r(fd, w, h, fmt, bo, pitches, offsets, mods, id, flags);
    depth--;
    init();
    if (ret == 0 && active && depth == 0) { pthread_mutex_lock(&mu); track(fd, *id, bo); pthread_mutex_unlock(&mu); }
    return ret;
}

int drmModeAddFB2(int fd, uint32_t w, uint32_t h, uint32_t fmt, const uint32_t bo[4],
                  const uint32_t pitches[4], const uint32_t offsets[4], uint32_t *id, uint32_t flags) {
    static addfb2_fn r; if (!r) r = (addfb2_fn)real("drmModeAddFB2");
    depth++;
    int ret = r(fd, w, h, fmt, bo, pitches, offsets, id, flags);
    depth--;
    init();
    if (ret == 0 && active && depth == 0) { pthread_mutex_lock(&mu); track(fd, *id, bo); pthread_mutex_unlock(&mu); }
    return ret;
}

int drmCloseBufferHandle(int fd, uint32_t h) {
    static close_fn r; if (!r) r = (close_fn)real("drmCloseBufferHandle");
    init();
    if (active) {
        pthread_mutex_lock(&mu);
        struct hent *e = hfind(fd, h);
        if (e) { e->closereq = 1; n_deferred++; pthread_mutex_unlock(&mu); return 0; }
        pthread_mutex_unlock(&mu);
    }
    return r(fd, h);
}

static void untrack(int fd, uint32_t fb) {
    static close_fn rc; if (!rc) rc = (close_fn)real("drmCloseBufferHandle");
    pthread_mutex_lock(&mu);
    for (int i = 0; i < MAXFB; i++) {
        if (F[i].fb != fb || F[i].fd != fd) continue;
        for (int k = 0; k < 4; k++) {
            if (!F[i].h[k]) continue;
            struct hent *e = hfind(fd, F[i].h[k]);
            if (!e) continue;
            if (--e->refs == 0 && e->closereq) { rc(fd, e->h); n_closed_late++; }
            if (e->refs == 0) { e->fd = 0; e->h = 0; e->closereq = 0; }
        }
        F[i].fb = 0; F[i].fd = 0;
        break;
    }
    if (dbg) fprintf(stderr, "aq-keepfb: fb %u fuera (diferidos %lu, cerrados tarde %lu)\n", fb, n_deferred, n_closed_late);
    pthread_mutex_unlock(&mu);
}

int drmModeCloseFB(int fd, uint32_t id) {
    static rmfb_fn r; if (!r) r = (rmfb_fn)real("drmModeCloseFB");
    int ret = r(fd, id);
    init();
    if (active && ret != -22 /* -EINVAL: Aquamarine reintenta con RmFB */) untrack(fd, id);
    return ret;
}

int drmModeRmFB(int fd, uint32_t id) {
    static rmfb_fn r; if (!r) r = (rmfb_fn)real("drmModeRmFB");
    int ret = r(fd, id);
    init();
    if (active) untrack(fd, id);
    return ret;
}
