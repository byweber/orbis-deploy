import os
import time
import pandas as pd
from pathlib import Path
from config import PASTA_RELATORIOS


def obter_dados_tendencia() -> pd.DataFrame:
    """
    Varre a pasta de relatórios e consolida os CSVs de resumo em um
    DataFrame de tendências históricas, pronto para uso em gráficos.

    Extraído de app.py (era definido inline dentro do bloco `with aba_historico:`
    e redefinido a cada rerun do Streamlit).

    Returns:
        pd.DataFrame: Colunas — Data/Hora, Tipo, Total, Online, Offline,
                      Erros, Disponibilidade (%), timestamp (para ordenação).
                      Retorna DataFrame vazio se não houver dados.
    """
    dados = []

    if not os.path.exists(PASTA_RELATORIOS):
        return pd.DataFrame()

    for f in os.listdir(PASTA_RELATORIOS):
        if not (f.endswith(".csv") and "_resumo_" in f):
            continue

        caminho = PASTA_RELATORIOS / f
        try:
            # Extrai data e hora do nome do arquivo (ex: limpeza_resumo_20240622_143000.csv)
            partes = f.split("_")
            data_str = ""
            hora_str = ""
            for p in partes:
                p_clean = p.replace(".csv", "")
                if len(p_clean) == 8 and p_clean.isdigit():
                    data_str = p_clean
                elif len(p_clean) == 6 and p_clean.isdigit() and data_str:
                    hora_str = p_clean

            if data_str:
                ano, mes, dia = data_str[:4], data_str[4:6], data_str[6:]
                label_tempo = f"{dia}/{mes}/{ano[2:]}"
                if hora_str:
                    label_tempo += f" {hora_str[:2]}:{hora_str[2:4]}"
            else:
                mtime = os.path.getmtime(caminho)
                label_tempo = time.strftime("%d/%m/%y %H:%M", time.localtime(mtime))

            df = pd.read_csv(caminho, delimiter=";", encoding="utf-8-sig")
            if "Status" not in df.columns:
                continue

            total = len(df)
            online = sum(1 for s in df["Status"] if str(s).upper() in ["OK", "ONLINE"])
            offline = sum(1 for s in df["Status"] if str(s).upper() in ["OFFLINE", "INATIVO"])
            erros = total - online - offline
            taxa_disponibilidade = (online / total * 100) if total > 0 else 0.0

            tipo = "Outro"
            if "atalhos" in f:
                tipo = "Atalhos"
            elif "limpeza" in f:
                tipo = "Limpeza"
            elif "inventario" in f:
                tipo = "Inventário"
            elif "temp" in f:
                tipo = "Temp"

            dados.append({
                "Data/Hora": label_tempo,
                "Tipo": tipo,
                "Total": total,
                "Online": online,
                "Offline": offline,
                "Erros": erros,
                "Disponibilidade (%)": round(taxa_disponibilidade, 1),
                "timestamp": os.path.getmtime(caminho),
            })
        except Exception:
            continue

    if not dados:
        return pd.DataFrame()

    df_tend = pd.DataFrame(dados)
    return df_tend.sort_values(by="timestamp").reset_index(drop=True)
