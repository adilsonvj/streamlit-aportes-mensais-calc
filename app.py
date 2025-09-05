# app.py
import math
import numpy as np
import pandas as pd
import altair as alt
import streamlit as st

# ----------------------------
# Config & helpers
# ----------------------------
st.set_page_config(page_title="Projeção de Aportes e Juros", page_icon="📈", layout="wide")

def brl(x: float) -> str:
    # Formata no estilo BR com separadores adequados
    # (mantém compatível sem precisar de locale)
    s = f"{x:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")

# ----------------------------
# Sidebar - Parâmetros
# ----------------------------
with st.sidebar:
    st.header("Parâmetros")
    montante_inicial = st.number_input(
        "Montante atual (R$)",
        min_value=0.0, value=10000.0, step=100.0, format="%.2f",
        help="Valor que você já tem investido hoje."
    )
    aporte_mensal = st.number_input(
        "Aporte mensal (R$)",
        min_value=0.0, value=1000.0, step=50.0, format="%.2f",
        help="Quanto você pretende investir todo mês."
    )
    rendimento_mensal_pct = st.number_input(
        "Rendimento mensal (%)",
        min_value=-100.0, value=0.8, step=0.1, format="%.2f",
        help="Taxa de retorno ao mês (por exemplo, 0,8% = 0.8)."
    )
    meses = st.slider("Horizonte (meses)", min_value=12, max_value=120, value=120, step=12)
    mostrar_tabela = st.checkbox("Mostrar tabela detalhada", value=False)
    st.caption("Dica: valores negativos de rendimento simulam cenários de queda.")

# ----------------------------
# Cálculo da projeção
# ----------------------------
r = rendimento_mensal_pct / 100.0
mes = np.arange(0, meses + 1, 1)

# Vetores de cálculo
saldo = np.zeros_like(mes, dtype=float)
aporte_no_mes = np.zeros_like(mes, dtype=float)
aporte_acumulado = np.zeros_like(mes, dtype=float)
juros_acumulados = np.zeros_like(mes, dtype=float)

saldo[0] = montante_inicial
aporte_no_mes[0] = 0.0
aporte_acumulado[0] = 0.0
juros_acumulados[0] = 0.0

for t in range(1, len(mes)):
    # juros sobre saldo anterior
    saldo_pos_juros = saldo[t-1] * (1 + r)
    # adiciona aporte do mês
    saldo[t] = saldo_pos_juros + aporte_mensal
    aporte_no_mes[t] = aporte_mensal
    aporte_acumulado[t] = aporte_acumulado[t-1] + aporte_no_mes[t]
    # juros acumulados = saldo total - (montante inicial + todos aportes até o mês)
    juros_acumulados[t] = saldo[t] - (montante_inicial + aporte_acumulado[t])

df = pd.DataFrame({
    "Mês": mes,
    "Saldo": saldo,
    "Aporte do mês": aporte_no_mes,
    "Aporte acumulado": aporte_acumulado,
    "Juros acumulados": juros_acumulados
})

# ----------------------------
# Cabeçalho
# ----------------------------
st.title("📈 Projeção de Aportes e Juros (120 meses)")
st.write("Ajuste os parâmetros na barra lateral para ver a projeção dinâmica.")

# ----------------------------
# KPIs
# ----------------------------
saldo_final = float(df.loc[df["Mês"] == meses, "Saldo"].iloc[0])
total_aportado = float(df.loc[df["Mês"] == meses, "Aporte acumulado"].iloc[0])  # só aportes mensais
total_investido = montante_inicial + total_aportado
total_juros = float(df.loc[df["Mês"] == meses, "Juros acumulados"].iloc[0])
participacao_juros = (total_juros / saldo_final * 100.0) if saldo_final > 0 else 0.0

col1, col2, col3, col4 = st.columns(4)
col1.metric("💼 Saldo final", brl(saldo_final))
col2.metric("💸 Total aportado (12–120m)", brl(total_aportado))
col3.metric("📊 Juros/Retorno", brl(total_juros))
col4.metric("🔁 Retorno / Saldo (%)", f"{participacao_juros:,.2f}%")

st.caption(
    f"**Base:** {brl(montante_inicial)} de montante inicial + {brl(total_aportado)} de aportes = {brl(total_investido)} investidos ao todo."
)

# ----------------------------
# Gráfico interativo (Altair)
# ----------------------------
source_area = df.melt(id_vars=["Mês"], value_vars=["Aporte acumulado", "Juros acumulados"], var_name="Componente", value_name="Valor")
line = alt.Chart(df).mark_line(point=True).encode(
    x=alt.X("Mês:Q"),
    y=alt.Y("Saldo:Q", title="Saldo (R$)"),
    tooltip=[
        alt.Tooltip("Mês:Q", format="d"),
        alt.Tooltip("Saldo:Q", title="Saldo", format=",.2f"),
        alt.Tooltip("Aporte acumulado:Q", title="Aporte acum.", format=",.2f"),
        alt.Tooltip("Juros acumulados:Q", title="Juros acum.", format=",.2f"),
    ]
).properties(height=420)

area = alt.Chart(source_area).mark_area(opacity=0.3).encode(
    x="Mês:Q",
    y="Valor:Q",
    color=alt.Color("Componente:N", legend=alt.Legend(title="Composição")),
    tooltip=[
        alt.Tooltip("Mês:Q", format="d"),
        alt.Tooltip("Componente:N"),
        alt.Tooltip("Valor:Q", format=",.2f"),
    ]
).properties(height=200)

st.subheader("Evolução do saldo e composição")
st.altair_chart(line, use_container_width=True)
st.caption("Linha: saldo total ao longo do tempo.")

st.altair_chart(area, use_container_width=True)
st.caption("Área: decomposição em **aportes** e **juros/retorno** acumulados.")

# ----------------------------
# Tabela e download
# ----------------------------
if mostrar_tabela:
    st.subheader("Tabela detalhada")
    st.dataframe(
        df.style.format({
            "Saldo": "R$ {:,.2f}".format,
            "Aporte do mês": "R$ {:,.2f}".format,
            "Aporte acumulado": "R$ {:,.2f}".format,
            "Juros acumulados": "R$ {:,.2f}".format,
        }),
        use_container_width=True,
        hide_index=True,
    )

csv = df.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    "⬇️ Baixar CSV da projeção",
    data=csv,
    file_name="projecao_aportes_juros.csv",
    mime="text/csv"
)

# ----------------------------
# Notas extras
# ----------------------------
with st.expander("⚙️ Notas e metodologia"):
    st.markdown(
        """
- A projeção aplica **juros compostos mensais**: `saldo(t) = saldo(t-1) * (1 + r) + aporte_mensal`.
- **Total aportado** considera apenas a soma dos aportes mensais no período (exclui o montante inicial).
- **Juros acumulados** = `saldo - montante_inicial - total_aportado`.
- Permite rendimento mensal negativo para simular cenários adversos.
        """
    )
