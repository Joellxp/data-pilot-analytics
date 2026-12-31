from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from src import llm, metrics  # noqa: E402

st.set_page_config(page_title="Data Pilot", layout="wide")


@st.cache_data
def get_sales_data() -> pd.DataFrame:
    return metrics.load_clean_sales()


def render_painel(df: pd.DataFrame, categoria_selecionada: str, categoria_param: str | None) -> None:
    resumo = metrics.resumo_metricas(df, categoria=categoria_param)

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Receita total", f"R$ {resumo['receita_total']:,.2f}")
    col2.metric("Pedidos concluídos", resumo["pedidos_concluidos"])
    col3.metric("Ticket médio", f"R$ {resumo['ticket_medio']:,.2f}")
    col4.metric("Clientes únicos", resumo["clientes_unicos"])
    col5.metric("Taxa de cancelamento", f"{resumo['taxa_cancelamento_pct']:.1f}%")

    mensal = metrics.receita_por_mes(df, categoria=categoria_param)
    if mensal:
        df_mensal = pd.DataFrame(mensal)
        fig = px.bar(
            df_mensal,
            x="ano_mes",
            y="receita",
            title=f"Receita mensal (concluídos) — {categoria_selecionada}",
            labels={"ano_mes": "Mês", "receita": "Receita (R$)"},
        )
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Sem pedidos concluídos para o filtro selecionado.")


def render_chat(df: pd.DataFrame) -> None:
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []

    for msg in st.session_state["chat_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("tools_used"):
                with st.expander("Ferramentas chamadas"):
                    st.json(msg["tools_used"])

    pergunta = st.chat_input("Pergunte sobre receita, ticket médio, cancelamentos ou meses...")
    if not pergunta:
        return

    st.session_state["chat_messages"].append({"role": "user", "content": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)

    historico_api = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state["chat_messages"][:-1]
    ]

    with st.chat_message("assistant"):
        with st.spinner("Consultando métricas e IA..."):
            resposta, tools_used = llm.chat_with_tools(pergunta, df, historico=historico_api)
        st.markdown(resposta)
        if tools_used:
            with st.expander("Ferramentas chamadas"):
                st.json(tools_used)

    st.session_state["chat_messages"].append(
        {"role": "assistant", "content": resposta, "tools_used": tools_used}
    )


def main() -> None:
    st.title("Data Pilot")
    st.caption("Painel de vendas em Python — métricas calculadas de forma determinística.")

    df = get_sales_data()
    categorias = ["Todas"] + sorted(df["categoria"].dropna().unique().tolist())

    categoria_selecionada = st.sidebar.selectbox("Categoria", categorias)
    categoria_param = None if categoria_selecionada == "Todas" else categoria_selecionada

    aba_painel, aba_chat = st.tabs(["Painel", "Chat com os dados"])

    with aba_painel:
        render_painel(df, categoria_selecionada, categoria_param)

    with aba_chat:
        render_chat(df)


if __name__ == "__main__":
    main()