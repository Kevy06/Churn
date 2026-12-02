"""Geração integrada, offline e sem dependências de CDN."""
import argparse
import json
from pathlib import Path
import pandas as pd


def gerar_dashboard(saida, resumo=None, historico=None, contratos=None):
    saida = Path(saida)
    if resumo is None:
        resumo = json.loads((saida / "relatorio.json").read_text(encoding="utf-8"))
        historico = pd.read_csv(saida / "score_risco_clientes.csv")
        contratos = pd.read_csv(saida / "churn_por_Contract.csv")
    dados = {"resumo": resumo, "clientes": json.loads(historico.sort_values("score_risco", ascending=False).to_json(orient="records")),
             "contratos": contratos.to_dict("records")}
    payload = json.dumps(dados, ensure_ascii=False, allow_nan=False)
    (saida / "dashboard_data.json").write_text(payload, encoding="utf-8")
    template = Path(__file__).with_name("dashboard_template.html").read_text(encoding="utf-8")
    (saida / "dashboard.html").write_text(template.replace("__DADOS__", payload.replace("<", "\\u003c")), encoding="utf-8")
    return dados


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--saida", default="resultados")
    gerar_dashboard(p.parse_args().saida)
