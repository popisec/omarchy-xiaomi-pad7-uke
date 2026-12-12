// SPDX-License-Identifier: GPL-2.0
/*
 * uke_icc_sync — completa icc_sync_state() en la uke (26-oct-2026, sesión suspensión profunda).
 *
 * El DT de Xiaomi declara 14 nodos con #interconnect-cells; icc_init() los cuenta todos
 * (providers_count = 14), pero qnoc-cliffs-usb no tiene driver para pcie_anoc@16C0000 ni
 * nsp_noc@320C0000. Solo 12 proveedores llaman a icc_sync_state(), así que el contador
 * nunca llega a 14 y los nodos conservan init_avg/init_peak = INT_MAX, que
 * qcom_icc_aggregate() suma a los TRES buckets (AMC, WAKE y SLEEP): la DDR y los BCM
 * quedan al máximo también en reposo y el SoC no llega a ddr/cxsd.
 *
 * icc_sync_state() no usa su argumento: basta con llamarla las veces que faltan. Si el
 * contador ya llegó, una llamada de más solo vuelve a agregar (inocuo). No se puede
 * deshacer en caliente: un reinicio lo devuelve todo.
 */
#include <linux/interconnect-provider.h>
#include <linux/module.h>

static unsigned int faltan = 2;
module_param(faltan, uint, 0444);
MODULE_PARM_DESC(faltan, "llamadas que faltan a icc_sync_state (14 en el DT - 12 con driver)");

static int __init uke_icc_sync_init(void)
{
	unsigned int i;

	for (i = 0; i < faltan; i++)
		icc_sync_state(NULL);
	pr_info("uke_icc_sync: %u llamadas a icc_sync_state hechas\n", faltan);
	return 0;
}
module_init(uke_icc_sync_init);

static void __exit uke_icc_sync_exit(void) { }
module_exit(uke_icc_sync_exit);

MODULE_DESCRIPTION("uke: completa icc_sync_state (proveedores sin driver en el DT)");
MODULE_LICENSE("GPL");
