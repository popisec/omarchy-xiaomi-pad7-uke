// FindFrameParser.java — localiza funciones que referencian strings del parser
// de frames THP y vuelca su decompilado + el de sus llamantes/llamados directos.
// Uso: -postScript FindFrameParser.java <outdir>
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.address.*;
import java.io.*;
import java.util.*;

public class FindFrameParser extends GhidraScript {
    String[] targets = {
        "frame head checksum",
        "frame body checksum",
        "raw_finger_bits",
        "point_cnt",
        "copy_frame_data_from_mmap",
        "hal_get_frame_data",
        "vendor_get_frame_data",
        "process_finger",
        "match_finger",
        "updateFingerStatus",
        "frame_data_buf_size",
        "head_count",
        "frame_data_type",
        "super_resolution_factor",
        "newX",
    };

    DecompInterface di;
    File od;
    Set<String> done = new HashSet<String>();
    PrintWriter idx;

    void dumpFunc(Function f, String tag) throws Exception {
        if (f == null || f.isExternal() || f.isThunk()) return;
        String name = f.getName() + "@" + f.getEntryPoint();
        String key = tag + ":" + name;
        if (done.contains(key)) return;
        done.add(key);
        try {
            DecompileResults r = di.decompileFunction(f, 120, monitor);
            if (r != null && r.decompileCompleted() && r.getDecompiledFunction() != null) {
                String safe = (tag + "_" + f.getName() + "_" + f.getEntryPoint()).replaceAll("[^A-Za-z0-9_.-]", "_");
                try (PrintWriter pw = new PrintWriter(new File(od, safe + ".c"))) {
                    pw.print("/* " + f.getEntryPoint() + " name=" + f.getName() + " bytes=" + f.getBody().getNumAddresses() + " tag=" + tag + " */\n");
                    pw.print(r.getDecompiledFunction().getC());
                }
                idx.println(safe + "  " + f.getEntryPoint() + "  " + f.getName() + "  tag=" + tag);
            } else {
                idx.println("FAILED " + f.getEntryPoint() + " " + f.getName() + " tag=" + tag);
            }
        } catch (Exception e) {
            idx.println("EXC " + f.getEntryPoint() + " " + f.getName() + " " + e);
        }
    }

    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        String outDir = a.length > 0 ? a[0] : "/tmp/opencode/touchreport";
        od = new File(outDir);
        od.mkdirs();
        idx = new PrintWriter(new File(od, "_XREF.txt"));

        di = new DecompInterface();
        di.setOptions(new DecompileOptions());
        di.toggleCCode(true);
        di.toggleSyntaxTree(true);
        di.setSimplificationStyle("decompile");
        if (!di.openProgram(currentProgram)) { println("ERROR openProgram"); return; }

        Memory mem = currentProgram.getMemory();
        for (String t : targets) {
            MemoryBlock[] blocks = null;
            // buscar bytes del string en memoria
            byte[] pat = t.getBytes("UTF-8");
            AddressSetView all = currentProgram.getMemory();
            for (MemoryBlock b : mem.getBlocks()) {
                if (!b.isInitialized()) continue;
                Address start = b.getStart(), end = b.getEnd();
                Address found = start;
                while (found != null && mem.contains(found)) {
                    found = mem.findBytes(found, end, pat, null, true, monitor);
                    if (found != null) {
                        idx.println("STR '" + t + "' @ " + found);
                        println("STR '" + t + "' @ " + found);
                        for (Reference ref : currentProgram.getReferenceManager().getReferencesTo(found)) {
                            Address from = ref.getFromAddress();
                            Function f = currentProgram.getFunctionManager().getFunctionContaining(from);
                            idx.println("  ref from " + from + " func=" + (f == null ? "?" : f.getName() + "@" + f.getEntryPoint()));
                            if (f != null && !f.isExternal()) {
                                dumpFunc(f, "hits_" + t.replaceAll("\\W", ""));
                                // un nivel de llamantes y llamados
                                for (Function c : f.getCallingFunctions(null)) dumpFunc(c, "caller");
                                for (Function c : f.getCalledFunctions(null)) {
                                    if (!c.isExternal()) dumpFunc(c, "callee");
                                }
                            }
                        }
                        found = found.add(1);
                    }
                }
            }
        }
        idx.close();
        di.dispose();
        println("LISTO done=" + done.size());
    }
}
