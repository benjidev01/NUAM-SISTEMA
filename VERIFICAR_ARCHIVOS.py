from pathlib import Path
import hashlib
root=Path(__file__).resolve().parent
failed=[]
for line in (root/'MANIFIESTO_SHA256.txt').read_text(encoding='utf8').splitlines():
 digest,name=line.split('  ',1)
 path=root/name
 if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:failed.append(name)
if failed:
 print('Archivos faltantes o modificados:',*failed,sep='\n')
 raise SystemExit(1)
print('Todos los archivos del paquete coinciden con el manifiesto. Esto no reemplaza las pruebas de la aplicación.')
