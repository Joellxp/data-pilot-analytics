from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_PATH = BASE_DIR / "data_processed" / "sales_clean.csv"


def load_clean_sales(path: Path = PROCESSED_PATH) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";", decimal=",")
    df["status"] = df["status"].astype(str).str.strip().str.lower()
    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    for col in ("quantidade", "preco_unitario", "receita"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _filter_df(df: pd.DataFrame, categoria: str | None = None) -> pd.DataFrame:
    if categoria:
        cat_clean = str(categoria).strip().lower()
        if cat_clean not in ("", "none", "null", "todas", "all", "todos"):
            return df[df["categoria"].astype(str).str.strip().str.lower() == cat_clean]
    return df


def _completed_df(df: pd.DataFrame, categoria: str | None = None) -> pd.DataFrame:
    filtered = _filter_df(df, categoria)
    return filtered[filtered["status"] == "concluido"]


def receita_total(df: pd.DataFrame, categoria: str | None = None) -> float:
    completed = _completed_df(df, categoria)
    return round(float(completed["receita"].sum()), 2)


def total_pedidos_concluidos(df: pd.DataFrame, categoria: str | None = None) -> int:
    completed = _completed_df(df, categoria)
    return int(len(completed))


def ticket_medio(df: pd.DataFrame, categoria: str | None = None) -> float:
    completed = _completed_df(df, categoria)
    qtd = len(completed)
    if qtd == 0:
        return 0.0
    return round(float(completed["receita"].sum() / qtd), 2)


def clientes_unicos(df: pd.DataFrame, categoria: str | None = None) -> int:
    completed = _completed_df(df, categoria)
    return int(completed["cliente_id"].nunique())


def taxa_cancelamento(df: pd.DataFrame, categoria: str | None = None) -> float:
    filtered = _filter_df(df, categoria)
    total = len(filtered)
    if total == 0:
        return 0.0
    cancelados = int((filtered["status"] == "cancelado").sum())
    return round((cancelados / total) * 100, 2)


def receita_por_mes(df: pd.DataFrame, categoria: str | None = None) -> list[dict]:
    completed = _completed_df(df, categoria)
    if completed.empty:
        return []
    grouped = (
        completed.groupby("ano_mes", as_index=False)["receita"]
        .sum()
        .sort_values("ano_mes")
    )
    return [
        {"ano_mes": str(row["ano_mes"]), "receita": round(float(row["receita"]), 2)}
        for _, row in grouped.iterrows()
    ]


def resumo_metricas(df: pd.DataFrame, categoria: str | None = None) -> dict:
    return {
        "categoria": categoria or "Todas",
        "receita_total": receita_total(df, categoria),
        "pedidos_concluidos": total_pedidos_concluidos(df, categoria),
        "ticket_medio": ticket_medio(df, categoria),
        "clientes_unicos": clientes_unicos(df, categoria),
        "taxa_cancelamento_pct": taxa_cancelamento(df, categoria),
    }