// DumpOne.java — decompila UNA funcion por direccion y la vuelca a <outdir>/<addr>.c
// Uso: -postScript DumpOne.java <outdir> <addrHex> [callerDepth]
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;
import java.io.*;
import java.util.*;

public class DumpOne extends GhidraScript {
    DecompInterface di;
    File od;
    Set<String> done = new HashSet<String>();

    void dumpFunc(Function f, String tag) throws Exception {
        if (f == null || f.isExternal() || f.isThunk()) return;
        String key = f.getEntryPoint().toString();
        if (done.contains(key)) return;
        done.add(key);
        try {
            DecompileResults r = di.decompileFunction(f, 180, monitor);
            String safe = tag + "_" + f.getEntryPoint().toString().replaceAll("[^A-Za-z0-9]", "");
            if (r != null && r.decompileCompleted() && r.getDecompiledFunction() != null) {
                try (PrintWriter pw = new PrintWriter(new File(od, safe + ".c"))) {
                    pw.print("/* " + f.getEntryPoint() + " name=" + f.getName() + " bytes=" + f.getBody().getNumAddresses() + " tag=" + tag + " */\n");
                    pw.print(r.getDecompiledFunction().getC());
                }
                println("wrote " + safe);
            } else println("FAILED " + key);
        } catch (Exception e) { println("EXC " + key + " " + e); }
    }

    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        String outDir = a.length > 0 ? a[0] : "/tmp/opencode/one";
        String addrS = a.length > 1 ? a[1] : "98f60";
        int depth = a.length > 2 ? Integer.parseInt(a[2]) : 0;
        od = new File(outDir);
        od.mkdirs();
        di = new DecompInterface();
        di.setOptions(new DecompileOptions());
        di.toggleCCode(true);
        di.toggleSyntaxTree(true);
        di.setSimplificationStyle("decompile");
        if (!di.openProgram(currentProgram)) { println("ERROR openProgram"); return; }
        Address addr = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(
            Long.parseLong(addrS.replaceFirst("^0x",""), 16) + 0x100000L);
        Function f = currentProgram.getFunctionManager().getFunctionContaining(addr);
        println("addr " + addr + " func=" + (f == null ? "NONE" : f.getName() + "@" + f.getEntryPoint()));
        dumpFunc(f, "target");
        if (depth > 0 && f != null) {
            for (Function c : f.getCalledFunctions(null)) if (!c.isExternal()) dumpFunc(c, "callee");
        }
        di.dispose();
    }
}
