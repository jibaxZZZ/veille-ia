# usage: mkfile.py <chemin> ; fichier UTF-16LE avec BOM, texte "AB CD\n" puis 1 octet en trop (0x45) -> taille impaire
import sys
open(sys.argv[1], "wb").write(b"\xff\xfe" + "AB CD\n".encode("utf-16-le") + b"\x45")
