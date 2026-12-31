from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "sales.csv"
PROCESSED_PATH = BASE_DIR / "data_processed" / "sales_clean.csv"


def preprocess_sales(input_path: Path = RAW_PATH, output_path: Path = PROCESSED_PATH) -> pd.DataFrame:
    df = pd.read_csv(input_path)

    # Normaliza textos principais
    text_cols = ["produto", "categoria", "cliente_id", "cidade", "canal", "status"]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # Padroniza status (ex.: CONCLUIDO / Concluido -> concluido)
    df["status"] = df["status"].str.lower()

    # Converte data e campos numéricos
    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")
    df["preco_unitario"] = pd.to_numeric(df["preco_unitario"], errors="coerce")

    # Remove linhas inválidas e duplicados exatos
    df = df.dropna(subset=["data", "quantidade", "preco_unitario"]).drop_duplicates()

    # Cria colunas derivadas
    df["receita"] = df["quantidade"] * df["preco_unitario"]
    df["ano_mes"] = df["data"].dt.to_period("M").astype(str)

    # Garante a pasta de saída e salva no formato pedido (; e ,)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, sep=";", decimal=",", index=False)

    return df


if __name__ == "__main__":
    df_clean = preprocess_sales()
    print(f"Salvo em: {PROCESSED_PATH} | linhas: {len(df_clean)}")