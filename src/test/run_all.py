"""Run every project test script from the repository root."""

import os
import subprocess
import sys
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent
SRC_DIR = TEST_DIR.parent
ROOT_DIR = SRC_DIR.parent
ENV = os.environ.copy()
ENV["PYTHONPATH"] = str(SRC_DIR) + os.pathsep + ENV.get("PYTHONPATH", "")

archivos = sorted(
    archivo
    for archivo in TEST_DIR.glob("test_*.py")
    if archivo.is_file()
)

fallidos = []
for archivo in archivos:
    print(f"\n===== {archivo.name} =====", flush=True)
    resultado = subprocess.run(
        [sys.executable, str(archivo)],
        cwd=ROOT_DIR,
        env=ENV,
        check=False,
    )
    if resultado.returncode != 0:
        fallidos.append(archivo.name)

print(f"\nResultado: {len(archivos) - len(fallidos)}/{len(archivos)} scripts correctos")
if fallidos:
    print("Fallaron:", ", ".join(fallidos))
    raise SystemExit(1)
