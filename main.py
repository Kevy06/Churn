"""Executa a preparação do ambiente, o pipeline, os testes e o painel."""
from pathlib import Path
import argparse
import importlib.util
import os
import subprocess
import sys
import webbrowser


RAIZ = Path(__file__).resolve().parent


def executar(comando):
    subprocess.run(comando, cwd=RAIZ, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sem-abrir", action="store_true", help="não abre o navegador")
    args = parser.parse_args()
    ambiente = RAIZ / ".venv"
    python = ambiente / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if Path(sys.prefix).resolve() != ambiente.resolve():
        if not python.exists():
            print("Criando ambiente virtual...", flush=True)
            executar([sys.executable, "-m", "venv", str(ambiente)])
        executar([str(python), str(Path(__file__).resolve()), *sys.argv[1:]])
        return

    dependencias = ("pandas", "numpy", "sklearn", "matplotlib", "joblib", "pytest")
    if any(importlib.util.find_spec(nome) is None for nome in dependencias):
        print("Instalando dependências (requer internet na primeira execução)...", flush=True)
        executar([sys.executable, "-m", "pip", "install", "-r", "requirements-lock.txt"])

    print("Executando pipeline completo...", flush=True)
    executar([sys.executable, "churn.py", "--data-referencia", "2026-12-02"])
    print("Executando testes...", flush=True)
    executar([sys.executable, "-m", "pytest", "-q"])
    painel = RAIZ / "resultados" / "dashboard.html"
    print(f"Concluído. Dashboard: {painel}", flush=True)
    if not args.sem_abrir:
        if not webbrowser.open(painel.as_uri()):
            print("Abra o arquivo acima manualmente no navegador.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as erro:
        print("Execução interrompida: uma etapa falhou. Confira a mensagem acima.", file=sys.stderr)
        sys.exit(erro.returncode)
