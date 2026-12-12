# PDF de prueba: 8 hojas A4 con rayas cada 50 pt y el numero de hoja grande.
import sys
objs=[]; pages=[]
def add(s): objs.append(s); return len(objs)
font=add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
kids=[]
for n in range(1,9):
    c=["0.6 G 1 w"]
    for y in range(40,842,50): c.append(f"30 {y} m 565 {y} l S")
    c.append("0 g BT /F1 200 Tf 200 380 Td (%d) Tj ET"%n)
    for i,y in enumerate(range(80,842,100)): c.append(f"BT /F1 14 Tf 40 {y} Td (hoja {n} linea {i}) Tj ET")
    s="\n".join(c)
    st=add(f"<< /Length {len(s)} >>\nstream\n{s}\nendstream")
    kids.append(add(f"<< /Type /Page /Parent PARENT /MediaBox [0 0 595 842] /Resources << /Font << /F1 {font} 0 R >> >> /Contents {st} 0 R >>"))
parent=add("<< /Type /Pages /Kids [%s] /Count %d >>"%(" ".join(f"{k} 0 R" for k in kids),len(kids)))
cat=add(f"<< /Type /Catalog /Pages {parent} 0 R >>")
out=b"%PDF-1.4\n"; offs=[]
for i,o in enumerate(objs,1):
    o=o.replace("PARENT",f"{parent} 0 R"); offs.append(len(out)); out+=f"{i} 0 obj\n{o}\nendobj\n".encode()
x=len(out); out+=f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode()
for o in offs: out+=f"{o:010d} 00000 n \n".encode()
out+=f"trailer\n<< /Size {len(objs)+1} /Root {cat} 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
open(sys.argv[1],"wb").write(out)
