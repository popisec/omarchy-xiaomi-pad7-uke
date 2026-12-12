// test-keepfb: comprueba en el PC la lógica de aq-keepfb.so con un búfer dumb (sin ser master, sin commit).
// Uso: UKE_AQ_KEEPFB_COMM=test-keepfb LD_PRELOAD=./aq-keepfb-x86_64.so ./test-keepfb /dev/dri/cardN   (espera "diferido")
//      ./test-keepfb /dev/dri/cardN                                                                    (espera "cerrado")
#include <fcntl.h>
#include <stdio.h>
#include <stdint.h>
#include <unistd.h>
#include <xf86drm.h>
#include <xf86drmMode.h>
#include <drm_fourcc.h>
static int alive(int fd, uint32_t h) { int pf = -1; int r = drmPrimeHandleToFD(fd, h, DRM_CLOEXEC, &pf); if (pf >= 0) close(pf); return r == 0; }
int main(int argc, char **argv) {
    int fd = open(argc > 1 ? argv[1] : "/dev/dri/card0", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("open"); return 2; }
    struct drm_mode_create_dumb c = {.width = 64, .height = 64, .bpp = 32};
    if (drmIoctl(fd, DRM_IOCTL_MODE_CREATE_DUMB, &c)) { perror("dumb"); return 2; }
    int pf; if (drmPrimeHandleToFD(fd, c.handle, DRM_CLOEXEC, &pf)) { perror("export"); return 2; }
    uint32_t h; if (drmPrimeFDToHandle(fd, pf, &h)) { perror("import"); return 2; }
    uint32_t hs[4] = {h}, pitches[4] = {c.pitch}, offs[4] = {0}, id = 0, id2 = 0;
    if (drmModeAddFB2(fd, 64, 64, DRM_FORMAT_XRGB8888, hs, pitches, offs, &id, 0)) { perror("addfb2"); return 2; }
    if (drmModeAddFB2(fd, 64, 64, DRM_FORMAT_XRGB8888, hs, pitches, offs, &id2, 0)) { perror("addfb2 b"); return 2; }
    drmCloseBufferHandle(fd, h);                 // como CDRMFB::import() tras AddFB
    printf("tras cerrar el handle: %s\n", alive(fd, h) ? "diferido (vivo)" : "cerrado");
    drmModeCloseFB(fd, id);
    printf("tras quitar 1 de 2 FB: %s\n", alive(fd, h) ? "vivo" : "cerrado");
    drmModeCloseFB(fd, id2);
    printf("tras quitar el ultimo FB: %s\n", alive(fd, h) ? "vivo (MAL)" : "cerrado");
    close(pf); return 0;
}
