from __future__ import annotations

import argparse
import json
import logging
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    make_scorer,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import cross_val_predict, cross_validate, train_test_split, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
log = logging.getLogger("churn")

URL_IBM = (
    "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/"
    "master/data/Telco-Customer-Churn.csv"
)
CAMINHO_PADRAO = str(Path(__file__).resolve().parent / "data/Telco-Customer-Churn.csv")
SEMENTE = 42

COLUNA_ID = "customerID"
COLUNA_ALVO = "Churn"

SERVICOS_YES_NO = [
    "PhoneService", "MultipleLines", "OnlineSecurity", "OnlineBackup",
    "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies",
]


def baixar_base(destino: str = CAMINHO_PADRAO, url: str = URL_IBM) -> Path:
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    log.info("Baixando base de %s", url)
    urllib.request.urlretrieve(url, destino)
    log.info("Base salva em %s (acesso em %s)", destino, date.today().isoformat())
    return destino


def carregar_dados(caminho: str = CAMINHO_PADRAO, baixar_se_ausente: bool = False) -> pd.DataFrame:
    caminho = Path(caminho)
    if not caminho.exists():
        if not baixar_se_ausente:
            raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")
        baixar_base(str(caminho))
    df = pd.read_csv(caminho, dtype={COLUNA_ID: str})
    log.info("Base lida: %d linhas x %d colunas", *df.shape)
    return df


def inspecionar_dados(df: pd.DataFrame) -> dict:
    em_branco = {
        c: int(df[c].astype(str).str.strip().eq("").sum())
        for c in df.select_dtypes(exclude="number").columns
    }
    return {
        "linhas": int(df.shape[0]),
        "colunas": int(df.shape[1]),
        "tipos": {c: str(t) for c, t in df.dtypes.items()},
        "nulos": {c: int(n) for c, n in df.isna().sum().items() if n > 0},
        "textos_em_branco": {c: n for c, n in em_branco.items() if n > 0},
        "customerID_duplicados": int(df[COLUNA_ID].duplicated().sum()) if COLUNA_ID in df else None,
    }


def limpar_dados(df_bruto: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    obrigatorias = {COLUNA_ID, "tenure", "MonthlyCharges", "TotalCharges", "Contract", "InternetService", *SERVICOS_YES_NO}
    faltantes = obrigatorias - set(df_bruto.columns)
    if faltantes:
        raise ValueError(f"Colunas obrigatórias ausentes: {sorted(faltantes)}")
    if df_bruto.empty:
        raise ValueError("Base vazia")
    rel: dict = {"linhas_inicio": int(len(df_bruto))}
    df = df_bruto.copy()

    for col in df.select_dtypes(exclude="number").columns:
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA).astype(object)
    df = df.where(df.notna(), np.nan)

    if "TotalCharges" in df.columns:
        conversao = pd.to_numeric(df["TotalCharges"], errors="coerce")
        if (df["TotalCharges"].notna() & conversao.isna()).any():
            raise ValueError("Valores inválidos em TotalCharges")
        df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
        vazios = df["TotalCharges"].isna()
        rel["totalcharges_vazios"] = int(vazios.sum())
        if "tenure" in df.columns:
            tenure_zero = vazios & (pd.to_numeric(df["tenure"], errors="coerce") == 0)
            df.loc[tenure_zero, "TotalCharges"] = 0.0
            rel["totalcharges_zerados_tenure0"] = int(tenure_zero.sum())
            inconsistentes = df["TotalCharges"].isna()
            rel["totalcharges_removidos_inconsistentes"] = int(inconsistentes.sum())
            df = df.loc[~inconsistentes]

    for col in ("tenure", "MonthlyCharges", "TotalCharges"):
        valores = pd.to_numeric(df[col], errors="coerce")
        invalidos = df[col].notna() & (valores.isna() | ~np.isfinite(valores) | (valores < 0))
        if invalidos.any():
            raise ValueError(f"Valores inválidos em {col}")
        df[col] = valores
    if df["tenure"].isna().any() or (df["tenure"] % 1 != 0).any():
        raise ValueError("tenure deve conter meses inteiros não negativos")
    if COLUNA_ID in df.columns:
        sem_id = df[COLUNA_ID].isna()
        rel["ids_ausentes_removidos"] = int(sem_id.sum())
        df = df.loc[~sem_id]
        dup = df[COLUNA_ID].duplicated(keep="first")
        rel["duplicados_removidos"] = int(dup.sum())
        df = df.loc[~dup]

    if COLUNA_ALVO in df.columns:
        df[COLUNA_ALVO] = df[COLUNA_ALVO].astype("string").str.strip().str.capitalize()
        invalido = ~df[COLUNA_ALVO].isin(["Yes", "No"])
        rel["churn_invalido_removidos"] = int(invalido.sum())
        df = df.loc[~invalido]
        df[COLUNA_ALVO] = df[COLUNA_ALVO].astype(object)

    for col in ("tenure", "MonthlyCharges"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if df.empty:
        raise ValueError("Base vazia após limpeza")
    rel["linhas_fim"] = int(len(df))
    rel["outliers_iqr"] = detectar_outliers(df)
    df = df.reset_index(drop=True)
    log.info("Limpeza: %d -> %d linhas", rel["linhas_inicio"], rel["linhas_fim"])
    return df, rel


def detectar_outliers(df: pd.DataFrame, colunas=("tenure", "MonthlyCharges", "TotalCharges")) -> dict:
    saida = {}
    for col in colunas:
        if col not in df.columns:
            continue
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        mask = (df[col] < q1 - 1.5 * iqr) | (df[col] > q3 + 1.5 * iqr)
        saida[col] = {"qtd": int(mask.sum()), "min": float(df[col].min()), "max": float(df[col].max())}
    return saida


def _alvo_binario(df: pd.DataFrame) -> pd.Series:
    return (df[COLUNA_ALVO] == "Yes").astype(int)


def taxa_churn_geral(df: pd.DataFrame) -> float:
    return float(_alvo_binario(df).mean() * 100)


def churn_por_categoria(df: pd.DataFrame, coluna: str) -> pd.DataFrame:
    tmp = df.assign(_y=_alvo_binario(df))
    tab = tmp.groupby(coluna, dropna=False)["_y"].agg(clientes="count", churn="sum")
    tab["taxa_churn_pct"] = (tab["churn"] / tab["clientes"] * 100).round(2)
    return tab.reset_index().sort_values("taxa_churn_pct", ascending=False)


def _churn_por_faixa(df: pd.DataFrame, faixas: pd.Series, nome: str) -> pd.DataFrame:
    tmp = pd.DataFrame({nome: faixas, "_y": _alvo_binario(df)})
    tab = tmp.groupby(nome, observed=True)["_y"].agg(clientes="count", churn="sum")
    tab["taxa_churn_pct"] = (tab["churn"] / tab["clientes"] * 100).round(2)
    tab = tab.reset_index()
    tab[nome] = tab[nome].astype(str)
    return tab


def churn_por_faixa_tenure(df: pd.DataFrame, limites=(0, 6, 12, 24, 48, 72)) -> pd.DataFrame:
    faixas = pd.cut(df["tenure"], bins=list(limites), include_lowest=True)
    return _churn_por_faixa(df, faixas, "faixa_tenure")


def churn_por_faixa_cobranca(df: pd.DataFrame, n_faixas: int = 4) -> pd.DataFrame:
    faixas = pd.qcut(df["MonthlyCharges"], q=n_faixas, duplicates="drop")
    return _churn_por_faixa(df, faixas, "faixa_mensalidade")


def estimar_data_adesao(df: pd.DataFrame, data_referencia: str | date) -> pd.Series:
    ref = pd.Timestamp(data_referencia)
    total = ref.year * 12 + (ref.month - 1) - df["tenure"].astype(int)
    return pd.to_datetime(
        {"year": total // 12, "month": total % 12 + 1, "day": 1}
    )


def taxa_churn_por_periodo(df: pd.DataFrame, coluna_data: str, granularidade: str = "M") -> pd.DataFrame:
    g = granularidade.upper()
    if g not in {"M", "S", "A"}:
        raise ValueError("granularidade deve ser 'M' (mês), 'S' (semestre) ou 'A' (ano)")
    datas = pd.to_datetime(df[coluna_data], errors="coerce")
    if g == "M":
        periodo = datas.dt.strftime("%Y-%m")
    elif g == "S":
        periodo = datas.dt.year.astype("Int64").astype(str) + "-S" + ((datas.dt.month - 1) // 6 + 1).astype("Int64").astype(str)
    else:
        periodo = datas.dt.year.astype("Int64").astype(str)
    tmp = pd.DataFrame({"periodo": periodo, "_y": _alvo_binario(df)}).dropna(subset=["periodo"])
    tmp = tmp[~tmp["periodo"].str.contains("NA|<NA>", regex=True)]
    tab = tmp.groupby("periodo")["_y"].agg(clientes="count", churn="sum")
    tab["taxa_churn_pct"] = (tab["churn"] / tab["clientes"] * 100).round(2)
    return tab.reset_index().sort_values("periodo")


def sugerir_limite_cliente_recente(df: pd.DataFrame) -> int:
    arvore = DecisionTreeClassifier(max_depth=1, random_state=SEMENTE)
    arvore.fit(df[["tenure"]], _alvo_binario(df))
    return int(np.floor(arvore.tree_.threshold[0]))


def criar_features(df: pd.DataFrame, limite_recente: int | None = None) -> pd.DataFrame:
    out = df.copy()

    tenure_pos = out["tenure"] > 0
    out["gasto_medio_observado"] = np.where(tenure_pos, out["TotalCharges"] / out["tenure"].where(tenure_pos), np.nan)

    ativos = pd.Series(0, index=out.index)
    for col in SERVICOS_YES_NO:
        if col in out.columns:
            ativos += (out[col] == "Yes").astype(int)
    if "InternetService" in out.columns:
        ativos += out["InternetService"].isin(["DSL", "Fiber optic"]).astype(int)
    out["qtd_servicos_ativos"] = ativos

    out["contrato_mensal"] = (out["Contract"] == "Month-to-month").astype(int)

    if limite_recente is None:
        raise ValueError("Informe limite aprendido exclusivamente no treino")
    out["cliente_recente"] = (out["tenure"] <= limite_recente).astype(int)
    out.attrs["limite_cliente_recente"] = int(limite_recente)
    return out


def preparar_xy(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    y = _alvo_binario(df)
    X = df.drop(columns=[c for c in (COLUNA_ID, COLUNA_ALVO, "cliente_recente", "gasto_medio_observado", "qtd_servicos_ativos", "contrato_mensal") if c in df.columns])
    return X, y


def dividir_treino_teste(X: pd.DataFrame, y: pd.Series, tamanho_teste: float = 0.2):
    return train_test_split(X, y, test_size=tamanho_teste, stratify=y, random_state=SEMENTE)


class FeaturesTelco(TransformerMixin, BaseEstimator):
    def __init__(self, derivadas=True):
        self.derivadas = derivadas

    def fit(self, X, y):
        arvore = DecisionTreeClassifier(max_depth=1, random_state=SEMENTE)
        arvore.fit(X[["tenure"]], y)
        self.limite_ = max(0, int(np.floor(arvore.tree_.threshold[0])))
        self.colunas_ = list(X.columns)
        return self

    def transform(self, X):
        X = X[self.colunas_].copy()
        if self.derivadas:
            X = criar_features(X, self.limite_).drop(columns="contrato_mensal")
        return X


def montar_preprocessador(X=None):
    return ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median", keep_empty_features=True)),
                          ("esc", StandardScaler())]), make_column_selector(dtype_include=np.number)),
        ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
                          ("onehot", OneHotEncoder(handle_unknown="ignore"))]),
         make_column_selector(dtype_exclude=np.number)),
    ])


def criar_modelos(X=None, derivadas=True):
    estimadores = {
        "Regressao Logistica": LogisticRegression(max_iter=1000, class_weight="balanced", random_state=SEMENTE),
        "Arvore de Decisao": DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, class_weight="balanced", random_state=SEMENTE),
        "Random Forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight="balanced", n_jobs=-1, random_state=SEMENTE),
    }
    return {nome: Pipeline([("features", FeaturesTelco(derivadas)), ("pre", montar_preprocessador()),
                             ("modelo", est)]) for nome, est in estimadores.items()}


SCORING = {"acuracia": "accuracy", "precisao": make_scorer(precision_score, zero_division=0), "recall": "recall", "f1": "f1", "roc_auc": "roc_auc"}


def comparar_cv(X, y, derivadas=True):
    if y.nunique() != 2 or y.value_counts().min() < 5:
        raise ValueError("Treino exige duas classes e pelo menos 5 registros por classe")
    linhas = []
    cv = StratifiedKFold(5, shuffle=True, random_state=SEMENTE)
    for nome, modelo in criar_modelos(derivadas=derivadas).items():
        resultado = cross_validate(modelo, X, y, cv=cv, scoring=SCORING, return_train_score=True, return_estimator=True, error_score="raise")
        linha = {"modelo": nome}
        for metrica in SCORING:
            for origem in ("train", "test"):
                valores = resultado[f"{origem}_{metrica}"]
                prefixo = "treino" if origem == "train" else "validacao"
                linha[f"{prefixo}_{metrica}_media"] = float(valores.mean())
                linha[f"{prefixo}_{metrica}_dp"] = float(valores.std())
        matriz = np.zeros((2, 2), dtype=int)
        for (_, validacao), estimador in zip(cv.split(X, y), resultado["estimator"]):
            matriz += confusion_matrix(y.iloc[validacao], estimador.predict(X.iloc[validacao]), labels=[0, 1])
        linha.update(dict(zip(["cv_vn", "cv_fp", "cv_fn", "cv_vp"], map(int, matriz.ravel()))))
        linhas.append(linha)
    return pd.DataFrame(linhas).sort_values(
        ["validacao_recall_media", "validacao_f1_media", "validacao_roc_auc_media", "modelo"],
        ascending=[False, False, False, True]).reset_index(drop=True)


def avaliar_modelo(modelo: Pipeline, X_teste: pd.DataFrame, y_teste: pd.Series) -> dict:
    prob = modelo.predict_proba(X_teste)[:, 1]
    pred = (prob >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_teste, pred, labels=[0, 1]).ravel()
    return {
        "acuracia": round(accuracy_score(y_teste, pred), 4),
        "precisao": round(precision_score(y_teste, pred, zero_division=0), 4),
        "recall": round(recall_score(y_teste, pred), 4),
        "f1": round(f1_score(y_teste, pred), 4),
        "roc_auc": round(roc_auc_score(y_teste, prob), 4),
        "vp": int(tp), "fp": int(fp), "fn": int(fn), "vn": int(tn),
    }


def treinar_e_avaliar(X_treino, X_teste, y_treino, y_teste):
    tabela = comparar_cv(X_treino, y_treino)
    modelos = criar_modelos()
    for modelo in modelos.values():
        modelo.fit(X_treino, y_treino)
    return modelos, tabela


def importancia_variaveis(modelo: Pipeline, top: int = 15) -> pd.DataFrame:
    nomes = modelo.named_steps["pre"].get_feature_names_out()
    est = modelo.named_steps["modelo"]
    if hasattr(est, "feature_importances_"):
        valores = est.feature_importances_
    else:
        valores = np.abs(est.coef_[0])
    return (pd.DataFrame({"variavel": nomes, "importancia": valores})
            .sort_values("importancia", ascending=False).head(top).reset_index(drop=True))


def faixas_risco(scores):
    scores = np.asarray(scores, dtype=float)
    if not np.isfinite(scores).all() or ((scores < 0) | (scores > 1)).any():
        raise ValueError("Scores devem estar entre 0 e 1")
    return np.where(scores < .4, "Baixo", np.where(scores < .7, "Medio", "Alto"))


def gerar_score_risco(df_features, nome_modelo="Regressao Logistica"):
    X, y = preparar_xy(df_features)
    prob = cross_val_predict(criar_modelos()[nome_modelo], X, y,
        cv=StratifiedKFold(5, shuffle=True, random_state=SEMENTE), method="predict_proba")[:, 1]
    return pd.DataFrame({COLUNA_ID: df_features[COLUNA_ID].values, "score_risco": prob,
                         "faixa_risco": faixas_risco(prob), "churn_real": y.values})


def prever_novos(caminho_csv, caminho_modelo, pasta_saida):
    import joblib
    df, _ = limpar_dados(carregar_dados(caminho_csv))
    if COLUNA_ALVO in df:
        raise ValueError("Inferência requer CSV sem Churn")
    modelo = joblib.load(caminho_modelo)
    faltantes = set(modelo.named_steps["features"].colunas_) - set(df)
    if faltantes:
        raise ValueError(f"Colunas exigidas pelo modelo ausentes: {sorted(faltantes)}")
    scores = modelo.predict_proba(df)[:, 1]
    resultado = pd.DataFrame({COLUNA_ID: df[COLUNA_ID], "score_risco": scores, "faixa_risco": faixas_risco(scores)})
    Path(pasta_saida).mkdir(parents=True, exist_ok=True)
    resultado.to_csv(Path(pasta_saida) / "predicoes_novos.csv", index=False)
    return resultado


def _grafico_churn_barras(tabela: pd.DataFrame, coluna: str, titulo: str, caminho: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(tabela[coluna].astype(str), tabela["taxa_churn_pct"], color="#c0392b")
    ax.set_title(titulo)
    ax.set_ylabel("Taxa de churn (%)")
    ax.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    fig.savefig(caminho, dpi=130)
    plt.close(fig)


def _grafico_roc(modelos: dict, X_teste, y_teste, caminho: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6, 5))
    for nome, pipe in modelos.items():
        fpr, tpr, _ = roc_curve(y_teste, pipe.predict_proba(X_teste)[:, 1])
        ax.plot(fpr, tpr, label=nome)
    ax.plot([0, 1], [0, 1], "--", color="gray")
    ax.set_xlabel("Falsos positivos")
    ax.set_ylabel("Verdadeiros positivos")
    ax.set_title("Curva ROC - comparação de modelos")
    ax.legend()
    fig.tight_layout()
    fig.savefig(caminho, dpi=130)
    plt.close(fig)


def executar_pipeline(caminho_csv=CAMINHO_PADRAO, pasta_saida="resultados", coluna_data=None,
                      data_referencia=None, gerar_graficos=True):
    import hashlib
    import joblib
    from datetime import datetime, timezone
    from gerar_dashboard import gerar_dashboard
    bruto = carregar_dados(caminho_csv)
    if COLUNA_ALVO not in bruto:
        raise ValueError("Treinamento requer coluna Churn")
    if coluna_data and coluna_data not in bruto:
        raise ValueError(f"Coluna de data ausente: {coluna_data}")
    if coluna_data and pd.to_datetime(bruto[coluna_data], errors="coerce").isna().any():
        raise ValueError("Coluna de data contém valores ausentes ou inválidos")
    limpo, limpeza = limpar_dados(bruto)
    X, y = preparar_xy(limpo)
    # Somente campos do esquema Telco; datas e campos extras não entram nos modelos.
    X = X.drop(columns=[coluna_data], errors="ignore") if coluna_data else X
    permitidas = {"gender", "SeniorCitizen", "Partner", "Dependents", "tenure", "InternetService",
                  "Contract", "PaperlessBilling", "PaymentMethod", "MonthlyCharges", "TotalCharges", *SERVICOS_YES_NO}
    X = X[[c for c in X if c in permitidas]]
    if y.nunique() != 2 or y.value_counts().min() < 8:
        raise ValueError("Base exige duas classes e pelo menos 8 registros por classe")
    X_tr, X_te, y_tr, y_te = dividir_treino_teste(X, y)
    cv = comparar_cv(X_tr, y_tr)
    ab = comparar_cv(X_tr, y_tr, derivadas=False)
    melhor = cv.iloc[0]["modelo"]
    modelo = criar_modelos()[melhor].fit(X_tr, y_tr)
    final = avaliar_modelo(modelo, X_te, y_te)
    # Histórico: treino fora da dobra; teste com modelo congelado do treino.
    scores = pd.Series(index=X.index, dtype=float)
    scores.loc[X_tr.index] = cross_val_predict(criar_modelos()[melhor], X_tr, y_tr,
        cv=StratifiedKFold(5, shuffle=True, random_state=SEMENTE), method="predict_proba")[:, 1]
    scores.loc[X_te.index] = modelo.predict_proba(X_te)[:, 1]
    historico = limpo.copy()
    historico["score_risco"] = scores
    historico["faixa_risco"] = faixas_risco(scores)
    historico["origem_score"] = np.where(historico.index.isin(X_tr.index), "treino_fora_da_dobra", "teste_reservado")
    ativos = historico[historico.Churn == "No"]
    alto = ativos[ativos.faixa_risco == "Alto"]
    saida = Path(pasta_saida)
    saida.mkdir(parents=True, exist_ok=True)
    limpo.to_csv(saida / "dados_limpos.csv", index=False)
    modelo.named_steps["features"].transform(X).to_csv(saida / "dados_com_features.csv", index=False)
    cv.to_csv(saida / "metricas_modelos.csv", index=False)
    ab.to_csv(saida / "ablacao_sem_derivadas.csv", index=False)
    derivadas_treino = modelo.named_steps["features"].transform(X_tr)
    derivadas_treino.select_dtypes(include="number").corr().to_csv(saida / "correlacoes_treino.csv")
    pd.DataFrame({"customerID": limpo.customerID, "particao": np.where(limpo.index.isin(X_tr.index), "treino", "teste")}).to_csv(saida / "particoes.csv", index=False)
    pd.DataFrame([{ "modelo": melhor, **final}]).to_csv(saida / "metricas_teste.csv", index=False)
    historico.to_csv(saida / "score_risco_clientes.csv", index=False)
    importancia_variaveis(modelo).to_csv(saida / "importancia_global.csv", index=False)
    joblib.dump(modelo, saida / "modelo.joblib")
    eda = {c: churn_por_categoria(limpo, c) for c in ("Contract", "InternetService")}
    eda["tenure"] = churn_por_faixa_tenure(limpo)
    eda["cobranca"] = churn_por_faixa_cobranca(limpo)
    for c in SERVICOS_YES_NO:
        eda[c] = churn_por_categoria(limpo, c)
    for nome, tabela in eda.items():
        tabela.to_csv(saida / f"churn_por_{nome}.csv", index=False)
    ref = data_referencia or "2026-12-02"
    tempo = limpo if coluna_data else limpo.assign(adesao_estimada=estimar_data_adesao(limpo, ref))
    for sigla, nome in (("M", "mensal"), ("S", "semestral"), ("A", "anual")):
        taxa_churn_por_periodo(tempo, coluna_data or "adesao_estimada", sigla).to_csv(saida / f"coortes_{nome}.csv", index=False)
    resumo = {
        "execucao_utc": datetime.now(timezone.utc).isoformat(), "fonte": str(Path(caminho_csv).resolve()),
        "sha256_csv": hashlib.sha256(Path(caminho_csv).read_bytes()).hexdigest(),
        "diagnostico_inicial": inspecionar_dados(bruto), "limpeza": limpeza,
        "taxa_churn_geral_pct": round(taxa_churn_geral(limpo), 2), "modelo_selecionado": melhor,
        "criterio": "CV estratificada de 5 dobras somente no treino: recall, desempate F1, ROC-AUC e nome",
        "tamanho_treino": len(X_tr), "tamanho_teste": len(X_te), "semente": SEMENTE,
        "limiar_classificacao": .5, "validacao_cruzada": cv.to_dict("records"), "teste_reservado": final,
        "limite_cliente_recente_meses": modelo.named_steps["features"].limite_,
        "origem_periodos": f"Agrupamentos por {coluna_data}" if coluna_data else f"Coortes de adesão estimada: {ref} menos tenure",
        "historico_registros": len(limpo), "nao_cancelados_no_recorte": len(ativos),
        "alto_risco_nao_cancelados": len(alto),
        "soma_mensalidades_alto_risco_um": float(alto.MonthlyCharges.sum()),
        "soma_mensalidades_ponderada_score_um": float((ativos.MonthlyCharges * ativos.score_risco).sum()),
        "unidade": "UM (unidade monetária da base, sem conversão para reais)",
        "score": "Score estimado de risco; sem validação de calibração. Histórico OOF do treino não é avaliação independente da seleção.",
    }
    (saida / "relatorio.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    if gerar_graficos:
        _grafico_churn_barras(eda["Contract"], "Contract", "Associação histórica por contrato", saida / "grafico_contrato.png")
        _grafico_churn_barras(eda["tenure"], "faixa_tenure", "Associação histórica por vínculo", saida / "grafico_tenure.png")
        _grafico_roc({melhor: modelo}, X_te, y_te, saida / "grafico_roc.png")
    gerar_dashboard(saida, resumo, historico, eda["Contract"])
    log.info("Modelo: %s; teste reservado: %s", melhor, final)
    return resumo


def main(argv=None):
    p = argparse.ArgumentParser(description="Protótipo acadêmico de churn")
    p.add_argument("--csv", default=CAMINHO_PADRAO)
    p.add_argument("--saida", default="resultados")
    p.add_argument("--coluna-data")
    p.add_argument("--data-referencia")
    p.add_argument("--sem-graficos", action="store_true")
    p.add_argument("--modelo", help="Modelo salvo: ativa inferência sem Churn")
    a = p.parse_args(argv)
    if a.modelo:
        prever_novos(a.csv, a.modelo, a.saida)
    else:
        executar_pipeline(a.csv, a.saida, a.coluna_data, a.data_referencia, not a.sem_graficos)


if __name__ == "__main__":
    from churn import main as executar_cli
    executar_cli()
