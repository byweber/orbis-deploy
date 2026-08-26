import os
import sys
import time
import socket
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import pandas as pd
import streamlit as st

# Configura o layout e título da página (Tema Premium)
st.set_page_config(
    page_title="Orbis Deploy - Painel de Controle",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Adiciona estilos customizados para visual institucional de alto contraste da Prefeitura de Joinville / HMSJ
st.markdown("""
<style>
    /* Injeção de Fontes Externas */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;600;800;900&display=swap');

    /* Cores Institucionais de Alto Contraste */
    :root {
        --bg-page: #F1F5F9; /* Fundo cinza claro ultra limpo */
        --bg-card: #FFFFFF; /* Cards brancos */
        --bg-sidebar: #002447; /* Azul escuro oficial no sidebar */
        --brand-primary: #003865; /* Pantone 2955 C */
        --brand-hover: #00508F;
        --brand-accent: #003865;
        --text-main: #0F172A; /* Texto escuro na área principal */
    }

    /* Estilização Geral do Streamlit */
    .stApp {
        background-color: var(--bg-page);
        color: var(--text-main);
        font-family: 'Inter', sans-serif;
    }

    /* Área Principal */
    .main {
        background-color: var(--bg-page) !important;
    }

    /* Títulos e Tipografia */
    .main-title {
        font-family: 'Outfit', sans-serif;
        font-weight: 900;
        color: var(--brand-primary) !important;
        margin-bottom: 2px;
        letter-spacing: -0.02em;
    }
    .subtitle {
        font-family: 'Inter', sans-serif;
        color: #475569;
        font-size: 1.05rem;
        margin-bottom: 30px;
    }

    /* Sidebar Customizada (Azul Escuro de Alto Contraste) */
    [data-testid="stSidebar"] {
        background-color: var(--bg-sidebar) !important;
        border-right: 1px solid rgba(0, 0, 0, 0.1);
    }
    /* Alinhamento, margens e padding do logo */
    [data-testid="stSidebar"] img {
        display: block !important;
        margin: 0 auto !important;
        max-width: 60% !important;
    }
    [data-testid="stSidebar"] [data-testid="stImage"] {
        padding-top: 15px !important;
        padding-bottom: 25px !important;
    }
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span {
        color: #FFFFFF !important;
        font-weight: 500;
    }
    /* Estilização específica dos títulos H3 e H4 no Sidebar (para ter a linha vertical branca) */
    [data-testid="stSidebar"] h3, [data-testid="stSidebar"] h4 {
        color: #FFFFFF !important;
        font-family: 'Outfit', sans-serif;
        font-weight: 600;
        border-left: 3px solid #FFFFFF !important;
        padding-left: 10px !important;
        margin-top: 15px !important;
        margin-bottom: 15px !important;
    }
    [data-testid="stSidebar"] input, [data-testid="stSidebar"] select, [data-testid="stSidebar"] div[data-baseweb="select"] {
        background-color: #00152B !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        border-radius: 8px !important;
    }
    [data-testid="stSidebar"] input:focus {
        border-color: #38B6FF !important;
        box-shadow: 0 0 8px rgba(56, 182, 255, 0.3) !important;
    }
    /* Rodapé customizado do menu lateral */
    .sidebar-footer {
        font-size: 0.8rem;
        color: #94A3B8 !important;
        text-align: center;
        margin-top: 10px;
        line-height: 1.4;
    }

    /* Abas do Menu Streamlit */
    button[data-baseweb="tab"] {
        font-family: 'Outfit', sans-serif;
        font-weight: 600;
        color: #64748B !important;
        background-color: transparent !important;
        transition: all 0.3s ease;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: var(--brand-primary) !important;
        border-bottom-color: var(--brand-primary) !important;
    }
    button[data-baseweb="tab"]:hover {
        color: var(--brand-hover) !important;
    }

    /* Cards e Blocos Informativos */
    .stAlert, div[data-testid="stNotification"] {
        background-color: var(--bg-card) !important;
        border: 1px solid #E2E8F0 !important;
        color: var(--text-main) !important;
        border-radius: 12px;
        box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05), 0 2px 4px -1px rgba(0,0,0,0.03);
    }
    
    /* Inputs da Área Principal */
    .main input, .main textarea, .main select, .main div[data-baseweb="select"] {
        background-color: #FFFFFF !important;
        color: var(--text-main) !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 8px !important;
    }
    .main input:focus, .main textarea:focus {
        border-color: var(--brand-primary) !important;
        box-shadow: 0 0 10px rgba(0, 56, 101, 0.1) !important;
    }
    .main label, .main p, .main span {
        color: var(--text-main) !important;
    }

    /* Botões Primários Estilo Joinville */
    button[kind="primary"] {
        background: var(--brand-primary) !important;
        color: #FFFFFF !important;
        font-family: 'Outfit', sans-serif;
        font-weight: 800 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        border: none !important;
        border-radius: 8px !important;
        box-shadow: 0 4px 15px rgba(0, 56, 101, 0.2) !important;
        transition: all 0.3s ease !important;
    }
    button[kind="primary"]:hover {
        background: var(--brand-hover) !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(0, 56, 101, 0.3) !important;
    }

    /* Caixa de Código e Logs */
    code, pre {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 6px;
    }

    /* Métricas Clínicas / Técnicas */
    div[data-testid="stMetricValue"] {
        font-family: 'Outfit', sans-serif;
        font-weight: 800;
        color: var(--brand-primary) !important;
    }
    div[data-testid="stMetricLabel"] {
        font-family: 'Inter', sans-serif;
        color: #475569 !important;
    }

    /* Customização dos Headers do Markdown */
    h3, h4 {
        font-family: 'Outfit', sans-serif;
        font-weight: 600;
        color: var(--brand-primary) !important;
        border-left: 3px solid var(--brand-primary);
        padding-left: 10px;
    }
    /* KPI Cards Estilizados */
    .kpi-container {
        display: flex;
        gap: 15px;
        margin-bottom: 25px;
        flex-wrap: wrap;
    }
    .kpi-card {
        flex: 1;
        min-width: 200px;
        background-color: var(--bg-card);
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }
    .kpi-value {
        font-family: 'Outfit', sans-serif;
        font-size: 1.8rem;
        font-weight: 800;
        color: var(--brand-primary);
        line-height: 1.2;
    }
    .kpi-label {
        font-size: 0.85rem;
        color: #64748B;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 4px;
    }
    
    /* Grid de Conectividade (NOC Grid) */
    .noc-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
        gap: 10px;
        margin-top: 15px;
    }
    .noc-item {
        padding: 10px;
        border-radius: 8px;
        text-align: center;
        font-weight: bold;
        font-size: 0.85rem;
        box-shadow: 0 1px 2px rgba(0,0,0,0.05);
        transition: all 0.2s ease;
    }
    .noc-online {
        background-color: #D1FAE5 !important;
        color: #065F46 !important;
        border: 1px solid #10B981 !important;
    }
    .noc-offline {
        background-color: #FEE2E2 !important;
        color: #991B1B !important;
        border: 1px solid #EF4444 !important;
    }
</style>
""", unsafe_allow_html=True)

# Importações dos módulos do projeto
from config import (
    PROJETO,
    VERSAO,
    DOMINIO,
    MAX_THREADS,
    PASTA_ATALHOS,
    PASTA_RELATORIOS,
    PASTA_LOGS,
    EXTENSOES_ATALHOS,
    ARQUIVO_COMPUTADORES,
    SERVIDOR_APLICATIVOS,
    carregar_computadores,
    carregar_itens_limpeza
)
from lib.rede import ping, escanear_rede
from lib.smb import validar_credenciais_smb, copiar_arquivo
from lib.credenciais import obter_credenciais
from lib.auditoria import Auditoria, registrar_auditoria_painel
from lib.tradutor import traduzir_erro
from lib.analytics import obter_dados_tendencia
from lib.winrm import criar_client_winrm

# Importação direta das funções de processamento
from deploy_atalhos import deploy_para_computador
from limpeza import limpar_computador
from limpar_temp import limpar_computador_temp
from inventario import coletar_inventario
from lib.relatorio import gerar_relatorio_csv

import base64
import os

# --- SESSION KEY AND ENCRYPTION HELPERS ---
if "session_key" not in st.session_state:
    st.session_state.session_key = os.urandom(32)

def encrypt_pass(password: str) -> str:
    if not password:
        return ""
    key = st.session_state.session_key
    enc = bytes([b ^ key[i % len(key)] for i, b in enumerate(password.encode("utf-8"))])
    return base64.b64encode(enc).decode("utf-8")

def decrypt_pass(enc_password: str) -> str:
    if not enc_password:
        return ""
    key = st.session_state.session_key
    dec = base64.b64decode(enc_password.encode("utf-8"))
    orig = bytes([b ^ key[i % len(key)] for i, b in enumerate(dec)])
    return orig.decode("utf-8")

# --- INITIALIZE STATE ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
    st.session_state.ad_user = ""
    st.session_state.ad_pass_enc = ""
    st.session_state.ad_domain = DOMINIO
    st.session_state.uploader_key = 0
    st.session_state.noc_status = None        # #11 NOC Grid persistente
    st.session_state.confirm_lote_key = 0    # #9  Contador para limpar o campo de confirmação

# --- AUTO-TIMEOUT CHECK ---
TIMEOUT_INATIVIDADE = 900  # 15 minutos em segundos
excedeu_timeout = False

if st.session_state.autenticado:
    import time
    agora = time.time()
    if "ultimo_acesso" in st.session_state:
        tempo_inativo = agora - st.session_state.ultimo_acesso
        if tempo_inativo > TIMEOUT_INATIVIDADE:
            registrar_auditoria_painel(st.session_state.ad_user, "Timeout", "Sessão encerrada por inatividade.")
            st.session_state.autenticado = False
            st.session_state.ad_user = ""
            st.session_state.ad_pass_enc = ""
            excedeu_timeout = True
    if not excedeu_timeout:
        st.session_state.ultimo_acesso = agora

if not st.session_state.autenticado:
    # Renderizar tela de login centralizada e bonita
    col_login_l, col_login_c, col_login_r = st.columns([1, 2, 1])
    with col_login_c:
        if excedeu_timeout:
            st.warning("⚠️ Sua sessão expirou por inatividade de 15 minutos. Por favor, faça login novamente.")
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="background-color: #FFFFFF; padding: 40px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08); border-top: 5px solid #003865; text-align: center;">
            <img src="https://www.joinville.sc.gov.br/wp-content/uploads/2021/09/Logotipo_Prefeitura_SaoJose_vertical_negativo.png" style="max-width: 180px; margin-bottom: 20px; filter: brightness(0) saturate(100%) invert(14%) sepia(50%) saturate(2377%) hue-rotate(188deg) brightness(97%) contrast(105%);">
            <h2 style="font-family: 'Outfit', sans-serif; color: #003865; margin-bottom: 5px;">Portal Orbis Deploy</h2>
            <p style="font-family: 'Inter', sans-serif; color: #64748B; font-size: 0.95rem; margin-bottom: 25px;">Autentique-se com suas credenciais do domínio PMJ</p>
        </div>
        """, unsafe_allow_html=True)
        
        login_form = st.form(key="login_form")
        with login_form:
            log_user = st.text_input("Usuário do Domínio", placeholder="ex: a12345")
            log_pass = st.text_input("Senha", type="password")
            log_domain = st.text_input("Domínio AD", value=DOMINIO)
            
            lista_pcs = carregar_computadores()
            log_target = st.selectbox(
                "Estação para Validação de Acesso",
                options=["-- Selecionar da Lista --"] + lista_pcs + ["-- Digitar Host/IP --"],
                help="Selecione um computador ativo na rede para testar e autenticar suas credenciais AD contra o domínio."
            )
            
            log_target_manual = ""
            if log_target == "-- Digitar Host/IP --":
                log_target_manual = st.text_input("Digite o Hostname ou IP da Estação de Validação")
            
            submit_login = st.form_submit_button("🔑 Autenticar e Entrar", use_container_width=True)
            
            if submit_login:
                if not log_user or not log_pass or not log_domain:
                    st.error("Por favor, preencha todos os campos do formulário.")
                else:
                    target_pc = ""
                    if log_target == "-- Selecionar da Lista --":
                        with st.spinner("Localizando uma estação ativa na rede para validação..."):
                            for pc in lista_pcs:
                                if ping(pc):
                                    target_pc = pc
                                    break
                        if not target_pc:
                            st.error("❌ Nenhuma estação da lista está online no momento para realizar a validação do logon.")
                    elif log_target == "-- Digitar Host/IP --":
                        target_pc = log_target_manual
                    else:
                        target_pc = log_target
                        
                    if target_pc:
                        with st.spinner(f"Verificando credenciais em {target_pc}..."):
                            if not ping(target_pc):
                                st.error(f"❌ A estação de validação {target_pc} está offline ou inalcançável.")
                            else:
                                try:
                                    if validar_credenciais_smb(target_pc, log_user, log_pass, log_domain):
                                        user_clean = log_user.strip()
                                        if not user_clean.lower().startswith('a'):
                                            st.error("❌ Acesso Negado: Apenas contas de operadores administradores (iniciadas com 'a') possuem permissão para utilizar esta ferramenta.")
                                        else:
                                            st.session_state.autenticado = True
                                            st.session_state.ad_user = log_user
                                            st.session_state.ad_pass_enc = encrypt_pass(log_pass)
                                            st.session_state.ad_domain = log_domain
                                            st.success("✅ Autenticado com sucesso! Carregando console...")
                                            registrar_auditoria_painel(log_user, "Autenticação", "Logon efetuado com sucesso na console web.")
                                            st.rerun()
                                    else:
                                        st.error("❌ Acesso negado: Usuário ou senha incorretos para o domínio informado.")
                                except Exception as e:
                                    st.error(f"❌ Erro ao validar credenciais na estação {target_pc}: {traduzir_erro(e)}")
    st.stop()

# --- SIDEBAR: Credenciais e Parâmetros ---
with st.sidebar:
    st.image("https://www.joinville.sc.gov.br/wp-content/uploads/2021/09/Logotipo_Prefeitura_SaoJose_vertical_negativo.png", width="stretch")
    
    usuario = st.session_state.ad_user
    dominio = st.session_state.ad_domain
    senha = decrypt_pass(st.session_state.ad_pass_enc)

    st.markdown(f"""
    <div style='background-color: rgba(255,255,255,0.06); border-left: 4px solid #38B6FF;
                padding: 10px 14px; border-radius: 8px; margin: 8px 0 16px 0;'>
        <p style='margin:0; color:#FFFFFF; font-size:0.85rem; opacity:0.7;'>SESSÃO ATIVA</p>
        <p style='margin:4px 0 0 0; color:#FFFFFF; font-size:1rem; font-weight:700;'>👤 {usuario}</p>
        <p style='margin:2px 0 0 0; color:#94A3B8; font-size:0.82rem;'>🌐 {dominio}</p>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("✏️ Trocar credenciais"):
        usuario_edit = st.text_input("Usuário", value=st.session_state.ad_user, key="sb_edit_user")
        senha_edit = st.text_input("Senha", type="password", value=senha, key="sb_edit_pass")
        dominio_edit = st.text_input("Domínio AD", value=st.session_state.ad_domain, key="sb_edit_domain")
        
        if usuario_edit != st.session_state.ad_user or dominio_edit != st.session_state.ad_domain or (senha_edit and senha_edit != senha):
            st.session_state.ad_user = usuario_edit
            st.session_state.ad_domain = dominio_edit
            if senha_edit:
                st.session_state.ad_pass_enc = encrypt_pass(senha_edit)
            st.rerun()

    st.markdown("---")
    st.markdown("<p style='color:#94A3B8; font-size:0.78rem; text-transform:uppercase; letter-spacing:.06em; margin-bottom:6px;'>Desempenho</p>", unsafe_allow_html=True)
    threads = st.number_input("Threads simultâneas", min_value=1, max_value=100, value=MAX_THREADS, help="Quanto mais alto, mais rápido — mas exige mais recursos de rede.")
    timeout_ping = st.number_input("Timeout de ping (s)", min_value=1, max_value=5, value=1, help="1s é ideal para redes locais.")

    st.markdown("---")
    if st.button("🚪 Sair", key="btn_logout", use_container_width=True):
        registrar_auditoria_painel(st.session_state.ad_user, "Logout", "Sessão encerrada voluntariamente pelo operador.")
        st.session_state.autenticado = False
        st.session_state.ad_user = ""
        st.session_state.ad_pass_enc = ""
        st.rerun()

    st.markdown(
        f"<div style='margin-top:20px; font-size:0.8rem; color:#64748B; line-height:1.4;'>"
        f"<b>{PROJETO} v{VERSAO}</b><br><br>"
        f"<b>Produto criado por:</b><br>"
        f"Hospital Municipal São José<br>"
        f"Área de Tecnologia da Informação<br>"
        f"Lucas de Souza Weber<br>"
        f"@2026"
        f"</div>",
        unsafe_allow_html=True
    )

# --- CABEÇALHO ---
st.markdown(f"<h1 class='main-title'>{PROJETO}</h1>", unsafe_allow_html=True)
st.markdown("<p class='subtitle'>Console Web de Automação de Infraestrutura e Gestão de Terminais</p>", unsafe_allow_html=True)

# Navegação principal do painel
aba_painel, aba_estacoes, aba_configuracao, aba_suporte, aba_historico = st.tabs([
    "⚡ Operações",
    "🖥️ Estações",
    "⚙️ Configurações",
    "🛠️ Suporte",
    "📊 Histórico"
])

# --- ABA 1: PAINEL DE CONTROLE / EXECUÇÃO ---
with aba_painel:
    st.markdown("### ⚡ Painel de Operações")
    
    # Caixa informativa com estatísticas rápidas e KPI Cards
    total_pcs = len(carregar_computadores())
    import os
    total_shortcuts = len([f for f in os.listdir(PASTA_ATALHOS) if f.lower().endswith(EXTENSOES_ATALHOS)])
    total_cleanups = len(carregar_itens_limpeza())
    
    st.markdown(f"""
    <div class='kpi-container'>
        <div class='kpi-card'>
            <div class='kpi-value'>🖥️ {total_pcs}</div>
            <div class='kpi-label'>Máquinas Cadastradas</div>
        </div>
        <div class='kpi-card'>
            <div class='kpi-value'>🔗 {total_shortcuts}</div>
            <div class='kpi-label'>Atalhos no Repositório</div>
        </div>
        <div class='kpi-card'>
            <div class='kpi-value'>🧹 {total_cleanups}</div>
            <div class='kpi-label'>Itens para Sanitizar</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Expander de Estado de Rede
    with st.expander("📶 Estado de Conectividade da Rede (Ping em Lote)"):
        st.write("Verifique a disponibilidade em tempo real de todas as estações cadastradas.")
        if st.button("🔎 Executar Teste de Conectividade", key="btn_check_connectivity"):
            computadores_lista = carregar_computadores()
            if not computadores_lista:
                st.warning("Não há computadores cadastrados para testar.")
            else:
                progress_bar = st.progress(0.0)
                status_connectivity = []
                
                with ThreadPoolExecutor(max_workers=int(threads)) as executor:
                    futuro_para_pc = {executor.submit(ping, pc): pc for pc in computadores_lista}
                    concluidos = 0
                    for futuro in as_completed(futuro_para_pc):
                        pc = futuro_para_pc[futuro]
                        try:
                            online = futuro.result()
                        except Exception:
                            online = False
                        
                        try:
                            ip = socket.gethostbyname(pc)
                        except Exception:
                            ip = "Desconhecido"
                            
                        status_connectivity.append({
                            "Computador": pc,
                            "IP": ip,
                            "Status": "🟢 ONLINE" if online else "🔴 OFFLINE"
                        })
                        concluidos += 1
                        progress_bar.progress(concluidos / len(computadores_lista))

                # Métricas
                online_count = sum(1 for x in status_connectivity if "ONLINE" in x["Status"])
                offline_count = len(computadores_lista) - online_count
                disponibilidade = (online_count / len(computadores_lista)) * 100 if computadores_lista else 0.0

                # Salva no session_state para persistir entre reruns (#11)
                st.session_state.noc_status = {
                    "dados": status_connectivity,
                    "online": online_count,
                    "offline": offline_count,
                    "disponibilidade": disponibilidade,
                }

        # Renderiza NOC Grid a partir do session_state (persiste sem re-executar o ping)
        noc = st.session_state.get("noc_status")
        if noc:
            m_col1, m_col2, m_col3 = st.columns(3)
            m_col1.metric("Estações Online", f"{noc['online']}")
            m_col2.metric("Estações Offline", f"{noc['offline']}")
            m_col3.metric("Disponibilidade", f"{noc['disponibilidade']:.1f}%")

            st.markdown("#### 📦 Painel de Monitoramento (NOC Grid)")
            busca_noc = st.text_input("🔍 Buscar Estação no Grid", placeholder="Digite o nome ou IP do computador...", key="noc_search_input")

            computadores_filtrados = noc["dados"]
            if busca_noc:
                computadores_filtrados = [x for x in noc["dados"] if busca_noc.lower() in x["Computador"].lower() or busca_noc in x["IP"]]

            col_noc_clear, _ = st.columns([1, 4])
            if col_noc_clear.button("🔄 Limpar Grade", key="btn_clear_noc"):
                st.session_state.noc_status = None
                st.rerun()

            if not computadores_filtrados:
                st.info("Nenhuma estação corresponde à busca.")
            else:
                grid_html = "<div class='noc-grid'>"
                for item in computadores_filtrados:
                    status_class = "noc-online" if "ONLINE" in item["Status"] else "noc-offline"
                    status_label = "ON" if "ONLINE" in item["Status"] else "OFF"
                    grid_html += f"<div class='noc-item {status_class}'>{item['Computador']}<br><span style='font-size:0.7rem; font-weight:normal; opacity:0.85;'>{item['IP']} ({status_label})</span></div>"
                grid_html += "</div>"
                st.markdown(grid_html, unsafe_allow_html=True)
    col_acoes, col_pre_flight = st.columns([2, 1])
    
    with col_acoes:
        rotina = st.selectbox(
            "O que deseja executar?",
            [
                "Deploy de Atalhos → Desktop Público",
                "Limpeza e Sanitação (limpeza.txt)",
                "Limpar pastas temporárias (AppData/Temp)",
                "Coletar Inventário das Estações"
            ]
        )
    
    with col_pre_flight:
        check_confirmacao = st.checkbox(
            "Pular verificação prévia",
            value=False,
            help="Normalmente o sistema testa as credenciais numa estação antes de disparar o lote. Marque para pular este passo."
        )
        check_filtrar_online = st.checkbox(
            "Ignorar estações offline",
            value=True,
            help="Recomendado: faz um ping rápido antes e processa apenas as estações que estão respondendo."
        )

    # Confirmação antes de disparo em lote
    st.markdown("---")
    import re as _re
    _nome_rotina_curta = rotina.split("→")[0].split("(")[0].strip()
    _total_pcs_lote = len(carregar_computadores())

    _lote_habilitado = st.checkbox(
        f"✅ Confirmo: executar **{_nome_rotina_curta}** nas **{_total_pcs_lote} estações** cadastradas",
        value=False,
        key=f"confirm_lote_{st.session_state.confirm_lote_key}",
    )

    # Botão de disparo
    btn_label = f"▶ Iniciar em {_total_pcs_lote} estações" if _total_pcs_lote else "▶ Iniciar"
    if st.button(btn_label, type="primary", disabled=not _lote_habilitado, use_container_width=True):
        if not usuario or not senha:
            st.error("Por favor, preencha as credenciais no painel lateral esquerdo.")
        else:
            computadores = carregar_computadores()
            if not computadores:
                st.error("A lista de computadores está vazia! Adicione hosts na aba correspondente.")
            else:
                # Pre-flight Check customizado para Web UI (não bloqueante)
                validado = False
                erro_autenticacao = False
                erro_detalhado = ""
                
                if not check_confirmacao:
                    with st.spinner("Executando Teste Prévio de Credenciais (Pre-flight Check)..."):
                        for pc in computadores[:5]:  # Testa nos primeiros 5 para agilizar
                            if ping(pc):
                                try:
                                    if validar_credenciais_smb(pc, usuario, senha, dominio):
                                        validado = True
                                        break
                                    else:
                                        erro_autenticacao = True
                                        break
                                except Exception as e:
                                    erro_detalhado = str(e)
                                    continue
                    
                    if erro_autenticacao:
                        st.error("🚨 [ERRO DE AUTENTICAÇÃO CRÍTICO] As credenciais informadas foram RECUSADAS pelo domínio! Execução abortada para prevenir Lockout no AD.")
                        st.stop()
                    elif not validado:
                        st.warning(f"⚠️ Não foi possível validar as credenciais em nenhuma estação ativa teste. Último erro: {erro_detalhado}")
                        st.info("Caso tenha certeza de que as credenciais estão corretas, marque a opção 'Ignorar validação prévia de conexão (Pre-flight)' e tente novamente.")
                        st.stop()
                
                # Mapeia a rotina selecionada
                nome_processo = ""
                if "Deploy de Atalhos" in rotina:
                    nome_processo = "deploy_atalhos"
                    arquivos_deploy = [
                        arq for arq in os.listdir(PASTA_ATALHOS)
                        if arq.lower().endswith(EXTENSOES_ATALHOS)
                    ]
                    if not arquivos_deploy:
                        st.error("Nenhum atalho encontrado na pasta 'atalhos/'. Adicione atalhos na aba Configurações.")
                        st.stop()
                elif "Limpeza e Sanit" in rotina:
                    nome_processo = "limpeza"
                elif "temporár" in rotina.lower():
                    nome_processo = "limpar_temp"
                elif "Invent" in rotina:
                    nome_processo = "inventario"
                
                # Inicializa o Auditor
                auditor = Auditoria(nome_processo=nome_processo)
                st.success(f"Log do processo iniciado em: `{auditor.arquivo_log}`")
                registrar_auditoria_painel(usuario, f"Execução em Lote - {rotina}", f"Iniciou a rotina em {len(computadores)} alvos. Log: {auditor.arquivo_log.name}")
                
                # Executa Ping Sweep se a opção estiver marcada
                computadores_online = []
                computadores_offline = []
                
                if check_filtrar_online:
                    with st.spinner("Realizando varredura rápida de ping (Ping Sweep)..."):
                        with ThreadPoolExecutor(max_workers=threads) as sweep_exec:
                            sweep_map = {sweep_exec.submit(ping, pc): pc for pc in computadores}
                            for fut in as_completed(sweep_map):
                                pc = sweep_map[fut]
                                try:
                                    is_online = fut.result()
                                except Exception:
                                    is_online = False
                                if is_online:
                                    computadores_online.append(pc)
                                else:
                                    computadores_offline.append(pc)
                else:
                    computadores_online = list(computadores)
                
                # Contêineres de progresso em tempo real
                progresso_bar = st.progress(0.0)
                status_txt = st.empty()
                
                col_met1, col_met2, col_met3, col_met4 = st.columns(4)
                m_online = col_met1.metric("Máquinas Online", 0)
                m_offline = col_met2.metric("Máquinas Offline", 0)
                m_sucesso = col_met3.metric("Sucesso Operação", 0)
                m_falhas = col_met4.metric("Falhas / Erros", 0)
                
                # Lista e tabela de resultados atualizada em tempo real
                dados_tabela = []
                dados_inventario_coleta = []
                tabela_placeholder = st.empty()
                
                total = len(computadores)
                prog_atual = 0
                online_cnt = 0
                offline_cnt = 0
                sucesso_cnt = 0
                falhas_cnt = 0
                
                # Registra as offline diretamente no auditor para manter a integridade completa dos relatórios
                for pc in computadores_offline:
                    auditor.registrar_acao(
                        pc,
                        acao="PING",
                        resultado="OFFLINE",
                        mensagem="Estação offline (filtrada pelo Ping Sweep)"
                    )
                    if nome_processo == "deploy_atalhos":
                        for arq in arquivos_deploy:
                            auditor.adicionar_detalhe(pc, objeto=arq, tipo="ATALHO", resultado="OFFLINE")
                    elif nome_processo == "limpeza":
                        for item in carregar_itens_limpeza():
                            auditor.adicionar_detalhe(pc, objeto=item, tipo="LIMPEZA", resultado="OFFLINE")
                    elif nome_processo == "limpar_temp":
                        auditor.adicionar_detalhe(pc, objeto="AppData\\Local\\Temp", tipo="LIMPEZA_TEMP", resultado="OFFLINE")
                    elif nome_processo == "inventario":
                        for prop in ["Hostname", "IP", "Sistema Operacional", "Espaço Livre C:", "Usuário Logado"]:
                            auditor.adicionar_detalhe(pc, objeto=prop, tipo="INVENTARIO", resultado="OFFLINE")
                    
                    auditor.adicionar_resumo(
                        pc,
                        status="OFFLINE",
                        itens_removidos=0,
                        itens_nao_encontrados=0
                    )
                    
                    dados_tabela.append({
                        "Estação": pc,
                        "Status": "OFFLINE",
                        "Resultado/Detalhe": "Estação offline (filtrada pelo Ping Sweep)",
                        "Hora": time.strftime("%H:%M:%S")
                    })
                    offline_cnt += 1
                    
                    if nome_processo == "inventario":
                        dados_inventario_coleta.append({
                            "Computador": pc,
                            "Status": "OFFLINE",
                            "IP": "Inalcançável",
                            "Sistema_Operacional": "N/A",
                            "Espaco_Livre": "N/A",
                            "Usuario_Logado": "N/A",
                            "Data_Coleta": time.strftime("%Y-%m-%d %H:%M:%S")
                        })
                
                # Atualiza progresso e tabela com os offline iniciais
                prog_atual = len(computadores_offline)
                if total > 0:
                    progresso_bar.progress(prog_atual / total)
                m_offline.metric("Máquinas Offline", offline_cnt)
                if dados_tabela:
                    df_init = pd.DataFrame(dados_tabela)
                    tabela_placeholder.dataframe(df_init, use_container_width=True)
                
                st.markdown("#### Progresso das Estações")
                
                # Execução concorrente apenas para os online
                if computadores_online:
                    with ThreadPoolExecutor(max_workers=threads) as executor:
                        tarefas = {}
                        for pc in computadores_online:
                            if nome_processo == "deploy_atalhos":
                                fut = executor.submit(deploy_para_computador, pc, arquivos_deploy, usuario, senha, auditor)
                            elif nome_processo == "limpeza":
                                fut = executor.submit(limpar_computador, pc, usuario, senha, auditor)
                            elif nome_processo == "limpar_temp":
                                fut = executor.submit(limpar_computador_temp, pc, usuario, senha, auditor)
                            elif nome_processo == "inventario":
                                fut = executor.submit(coletar_inventario, pc, usuario, senha, auditor)
                            tarefas[fut] = pc
                        
                        for fut in as_completed(tarefas):
                            pc = tarefas[fut]
                            prog_atual += 1
                            progresso_bar.progress(prog_atual / total)
                            status_txt.text(f"Processando computador {prog_atual} de {total} ({pc})...")
                            
                            try:
                                res = fut.result()
                                if nome_processo == "inventario":
                                    status_operacao = res["status_operacao"]
                                    dados = res["dados"]
                                    status_res = status_operacao["status"]
                                    msg_res = status_operacao["mensagem"]
                                    dados_inventario_coleta.append(dados)
                                else:
                                    status_res = res["status"]
                                    msg_res = res["mensagem"]
                                
                                if status_res == "OFFLINE":
                                    offline_cnt += 1
                                elif status_res == "OK":
                                    online_cnt += 1
                                    sucesso_cnt += 1
                                else:
                                    online_cnt += 1
                                    falhas_cnt += 1
                            except Exception as e:
                                status_res = "ERRO"
                                msg_res = f"Erro na Thread: {e}"
                                online_cnt += 1
                                falhas_cnt += 1
                            
                            # Adiciona linha ao status
                            dados_tabela.append({
                                "Estação": pc,
                                "Status": status_res,
                                "Resultado/Detalhe": msg_res,
                                "Hora": time.strftime("%H:%M:%S")
                            })
                            
                            # Atualiza métricas
                            m_online.metric("Máquinas Online", online_cnt)
                            m_offline.metric("Máquinas Offline", offline_cnt)
                            m_sucesso.metric("Sucesso Operação", sucesso_cnt)
                            m_falhas.metric("Falhas / Erros", falhas_cnt)
                            
                            # Paginação da tabela: exibe somente os últimos 100 (#10)
                            df_atual = pd.DataFrame(dados_tabela[-100:])
                            tabela_placeholder.dataframe(df_atual, use_container_width=True, height=320)
                else:
                    if total > 0:
                        progresso_bar.progress(1.0)
                
                # Salva relatórios após finalização das threads
                arq_resumo, arq_detalhado = auditor.salvar_relatorios()
                
                # Gravação extra para Inventário Consolidado
                arquivo_inventario_extra = None
                if nome_processo == "inventario" and dados_inventario_coleta:
                    timestamp = auditor.timestamp
                    cabecalho_inventario = [
                        "Computador", "Status", "IP", "Sistema_Operacional", 
                        "Espaco_Livre", "Usuario_Logado", "Data_Coleta"
                    ]
                    registros_inventario = [
                        [
                            d["Computador"], d["Status"], d["IP"], d["Sistema_Operacional"],
                            d["Espaco_Livre"], d["Usuario_Logado"], d["Data_Coleta"]
                        ]
                        for d in dados_inventario_coleta
                    ]
                    arquivo_inventario_extra = gerar_relatorio_csv(
                        registros_inventario,
                        "geral",
                        "inventario",
                        timestamp,
                        cabecalho_inventario
                    )
                
                status_txt.text("✅ Processamento em lote finalizado!")
                st.balloons()
                # Limpa campo de confirmação para a próxima execução
                st.session_state.confirm_lote_key += 1
                
                st.markdown("### Relatórios Gerados na Execução")
                st.write(f"📁 **Resumo:** `{arq_resumo.name}`")
                st.write(f"📁 **Detalhado:** `{arq_detalhado.name}`")
                if arquivo_inventario_extra:
                    st.write(f"📁 **Inventário Consolidado:** `{arquivo_inventario_extra.name}`")

    st.markdown("---")
    st.markdown("### 🔧 Diagnóstico e Solução de Problemas (Troubleshooting)")
    st.write("Realize testes individuais rápidos em uma estação específica para validar rede, portas, credenciais e permissão física de escrita.")
    
    col_diag_ip, col_diag_btn = st.columns([3, 1])
    pc_diagnostico = col_diag_ip.text_input("Computador ou IP para Diagnóstico", placeholder="ex: HSJ1008DW ou 192.168.10.15")
    
    col_diag_btn.write("")
    col_diag_btn.write("")
    if col_diag_btn.button("🔍 Rodar Diagnóstico", key="btn_run_diag", type="secondary"):
        if not pc_diagnostico:
            st.error("Por favor, digite o Hostname ou IP do computador.")
        elif not usuario or not senha:
            st.error("Por favor, forneça as credenciais de domínio na barra lateral esquerda.")
        else:
            with st.spinner(f"Executando diagnóstico em {pc_diagnostico}..."):
                # 1. Ping ICMP
                st.markdown(f"**Etapa 1: Ping ICMP (Conectividade Básica)**")
                if ping(pc_diagnostico):
                    st.success("✅ RESPONDENDO - Máquina online na rede.")
                    
                    # 2. Porta SMB 445
                    st.markdown(f"**Etapa 2: Porta SMB TCP/445 (Serviço Windows)**")
                    from lib.rede import testar_porta_smb
                    res_smb = testar_porta_smb(pc_diagnostico, timeout=1.0)
                    if res_smb:
                        st.success(f"✅ ABERTA - Serviço SMB respondendo. Hostname DNS: `{res_smb['hostname']}`")
                        
                        # 3. Autenticação e Acesso ao C$
                        st.markdown(f"**Etapa 3: Autenticação AD e Compartilhamento C$**")
                        try:
                            if validar_credenciais_smb(pc_diagnostico, usuario, senha, dominio):
                                st.success("✅ AUTORIZADO - Credenciais AD válidas e acesso ao compartilhamento administrativo liberado.")
                                
                                # 4. Validação física de Escrita
                                st.markdown(f"**Etapa 4: Validação de Escrita em Users/Public/Desktop**")
                                from lib.smb import conectar_pysmb
                                import tempfile
                                conn = None
                                try:
                                    conn = conectar_pysmb(pc_diagnostico, usuario, senha, dominio)
                                    with tempfile.NamedTemporaryFile(mode="w+", suffix=".txt", delete=False) as temp_f:
                                        temp_f.write("Teste de escrita Orbis Deploy.")
                                        temp_path = Path(temp_f.name)
                                        
                                    with open(temp_path, "rb") as local_f:
                                        conn.storeFile("C$", "Users/Public/Desktop/orbis_write_test.tmp", local_f)
                                        
                                    conn.deleteFiles("C$", "Users/Public/Desktop/orbis_write_test.tmp")
                                    temp_path.unlink()
                                    st.success("✅ ESCRITA OK - Sucesso ao criar e excluir arquivo de teste no Desktop Público remoto.")
                                except Exception as e:
                                    st.error(f"❌ FALHA DE ESCRITA - Não foi possível gravar o arquivo remoto. Detalhe: {e}")
                                finally:
                                    if conn:
                                        conn.close()
                            else:
                                st.error("❌ ACESSO NEGADO - As credenciais foram rejeitadas pelo host remoto ou a conta não possui privilégios de Admin Local.")
                        except Exception as e:
                            st.error(f"❌ ERRO SMB - Falha ao conectar: {e}")
                    else:
                        st.error("❌ BLOQUEADA/FECHADA - Não foi possível conectar na porta 445. Possível bloqueio de Firewall local ou SMB desativado.")
                else:
                    st.error("❌ OFFLINE - O host não respondeu ao ping. Verifique se o equipamento está ligado ou se há restrição de roteamento.")

# --- ABA 2: ESTAÇÕES (Lista + Scanner) ---
with aba_estacoes:
    sub_lista, sub_scanner = st.tabs(["📋 Lista de Estações", "🔍 Descoberta de Rede"])

    with sub_lista:
        st.markdown("### 🖥️ Lista de Estações Cadastradas")
        st.write("Adicione um hostname ou IP por linha. Linhas com `#` e linhas em branco são ignoradas.")

        computadores_txt_path = Path(ARQUIVO_COMPUTADORES)

        if not computadores_txt_path.exists():
            computadores_txt_path.write_text("# Estações\n", encoding="utf-8")

        conteudo_pcs = computadores_txt_path.read_text(encoding="utf-8")

        novo_conteudo_pcs = st.text_area(
            "Lista de estações (computadores.txt)",
            value=conteudo_pcs,
            height=380,
            help="Um hostname ou IP por linha. Linhas com # são comentários."
        )

        if st.button("💾 Salvar lista", key="save_pcs"):
            import re as _re_pcs
            linhas_brutas = novo_conteudo_pcs.splitlines()
            invalidas = []
            for i, linha in enumerate(linhas_brutas, 1):
                linha_limpa = linha.strip()
                if not linha_limpa or linha_limpa.startswith("#"):
                    continue
                if not _re_pcs.match(r'^[\w][\w\-\.]{1,62}$', linha_limpa):
                    invalidas.append(f"Linha {i}: `{linha_limpa}`")

            if invalidas:
                st.error(
                    "**❌ Formato inválido. Corrija antes de salvar:**\n\n"
                    + "\n".join(invalidas)
                    + "\n\n_Ex. válidos: `HSJ1008DW`, `192.168.10.5`_"
                )
            else:
                try:
                    computadores_txt_path.write_text(novo_conteudo_pcs, encoding="utf-8")
                    ativos = len([l for l in linhas_brutas if l.strip() and not l.strip().startswith('#')])
                    st.success(f"✅ Lista salva! {ativos} estações ativas.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao salvar: {e}")

# --- ABA 3: CONFIGURAÇÕES (Limpeza + Atalhos) ---
with aba_configuracao:
    sub_limpeza, sub_atalhos = st.tabs(["🧹 Regras de Limpeza", "🔗 Atalhos de Deploy"])

    with sub_limpeza:
        st.markdown("### 🧹 Itens para Limpeza (`limpeza.txt`)")
        st.write("Liste aqui os arquivos e pastas obsoletas que devem ser removidos das estações. Caminhos relativos ao `C$` — um item por linha.")

        limpeza_txt_path = Path("limpeza.txt")

        if not limpeza_txt_path.exists():
            limpeza_txt_path.write_text("# Arquivos e pastas obsoletos\n", encoding="utf-8")

        conteudo_limpeza = limpeza_txt_path.read_text(encoding="utf-8")

        novo_conteudo_limpeza = st.text_area(
            "Regras de limpeza (limpeza.txt)",
            value=conteudo_limpeza,
            height=380,
            help="Um caminho por linha (relativo ao C$). Ex: Users/Public/Desktop/atalho.lnk"
        )

        if st.button("💾 Salvar regras", key="save_limpeza"):
            try:
                limpeza_txt_path.write_text(novo_conteudo_limpeza, encoding="utf-8")
                st.success("✅ Regras de limpeza salvas!")
            except Exception as e:
                st.error(f"Erro ao salvar: {e}")

    with sub_atalhos:
        st.markdown("### 🔗 Repositório de Atalhos")
        st.write("Faça upload dos atalhos (`.lnk` ou `.url`) que serão copiados para o **Desktop Público** das estações.")
    
    # Upload de atalhos
    uploaded_files = st.file_uploader(
        "Selecione arquivos de atalhos",
        type=["url", "lnk"],
        accept_multiple_files=True,
        key=f"shortcut_uploader_{st.session_state.uploader_key}"
    )
    
    if uploaded_files:
        for uploaded_file in uploaded_files:
            target_path = PASTA_ATALHOS / uploaded_file.name
            with open(target_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
        st.session_state.uploader_key += 1
        st.success("Upload concluído com sucesso!")
        st.rerun()
        
    # Listagem de arquivos existentes para remoção
    st.markdown("---")
    st.markdown("#### Atalhos Armazenados no Servidor")
    
    atalhos_existentes = [
        f for f in os.listdir(PASTA_ATALHOS)
        if f.lower().endswith(EXTENSOES_ATALHOS)
    ]
    
    if not atalhos_existentes:
        st.info("Nenhum atalho carregado no repositório local.")
    else:
        for atalho in atalhos_existentes:
            col_nome, col_lixeira = st.columns([4, 1])
            col_nome.markdown(f"📄 **{atalho}**")
            if col_lixeira.button("🗑️ Deletar", key=f"del_{atalho}"):
                caminho_del = PASTA_ATALHOS / atalho
                caminho_del.unlink()
                st.warning(f"Atalho {atalho} removido.")
                st.rerun()

    with sub_scanner:
        st.markdown("### 🔍 Descoberta Automática de Estações")
        st.write("Varre a rede local em busca de terminais Windows ativos (porta SMB 445) e permite importá-los diretamente para a lista.")

        # Detecta a subrede local automaticamente
        import socket
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                # Tenta conectar à porta SMB do servidor de aplicativos local primeiro
                s.connect((socket.gethostbyname(SERVIDOR_APLICATIVOS), 445))
                ip_local = s.getsockname()[0]
            except Exception:
                # Fallback: obtém IP local via hostname
                ip_local = socket.gethostbyname(socket.gethostname())
            finally:
                s.close()
            octetos = ip_local.split(".")
            default_range = f"{octetos[0]}.{octetos[1]}.{octetos[2]}.1-254"
        except Exception:
            default_range = "192.168.1.1-254"

        faixa_ip = st.text_input(
            "Faixa de IPs ou subrede CIDR",
            value=default_range,
            help="Ex: 192.168.1.0/24 ou 192.168.1.10-50"
        )

        col_t, col_w = st.columns(2)
        timeout_scan = col_t.slider(
            "Timeout por host (s)",
            min_value=0.1,
            max_value=2.0,
            value=0.4,
            step=0.1,
            help="0.3s–0.5s é ideal para redes locais."
        )
        workers_scan = col_w.number_input(
            "Conexões simultâneas",
            min_value=10,
            max_value=200,
            value=100,
            step=10,
            help="Mais conexões = mais rápido."
        )

        if "scanner_resultados" not in st.session_state:
            st.session_state.scanner_resultados = None

        if st.button("🔍 Varrer Rede Agora", key="run_scanner", type="primary", use_container_width=True):
            with st.spinner("Varrendo a subrede... Por favor, aguarde."):
                try:
                    hosts_descobertos = escanear_rede(faixa_ip, timeout=timeout_scan, max_workers=int(workers_scan))
                    st.session_state.scanner_resultados = hosts_descobertos
                except Exception as e:
                    st.error(f"Erro durante a varredura: {e}")
                    st.session_state.scanner_resultados = None

        if st.session_state.scanner_resultados is not None:
            hosts_descobertos = st.session_state.scanner_resultados
            if not hosts_descobertos:
                st.info("Nenhum terminal com porta SMB (445) aberta foi localizado na faixa informada.")
                if st.button("Limpar Resultados"):
                    st.session_state.scanner_resultados = None
                    st.rerun()
            else:
                st.success(f"✅ Varredura concluída! {len(hosts_descobertos)} terminal(is) encontrado(s).")

                df_descobertos = pd.DataFrame(hosts_descobertos)
                st.dataframe(df_descobertos, use_container_width=True)

                opcoes_importar = []
                for h in hosts_descobertos:
                    nome_amigavel = h["hostname"] if h["hostname"] != "Não resolvido" else h["ip"]
                    opcoes_importar.append(nome_amigavel)

                pcs_para_adicionar = st.multiselect(
                    "Selecione as estações para importar:",
                    options=opcoes_importar,
                    default=opcoes_importar
                )

                col_imp, col_limp = st.columns([1, 1])
                if col_imp.button("➕ Importar para a lista", key="import_pcs_btn", type="primary"):
                    computadores_txt_path = Path(ARQUIVO_COMPUTADORES)
                    if not computadores_txt_path.exists():
                        computadores_txt_path.write_text("# Estações\n", encoding="utf-8")

                    linhas_existentes = [l.strip() for l in computadores_txt_path.read_text(encoding="utf-8").splitlines()]
                    ativos_existentes = {l.split("#")[0].strip().upper() for l in linhas_existentes if l.strip() and not l.strip().startswith("#")}

                    adicionados = []
                    with open(computadores_txt_path, "a", encoding="utf-8") as f:
                        if linhas_existentes and linhas_existentes[-1].strip():
                            f.write("\n")
                        for pc in pcs_para_adicionar:
                            if pc.upper() not in ativos_existentes:
                                f.write(f"{pc}\n")
                                adicionados.append(pc)

                    if adicionados:
                        st.success(f"✅ {len(adicionados)} estação(ões) adicionada(s) à lista.")
                        st.toast(f"Importados: {', '.join(adicionados)}")
                        st.session_state.scanner_resultados = None
                        time.sleep(1.5)
                        st.rerun()
                    else:
                        st.info("Todas as estações selecionadas já estavam na lista.")

                if col_limp.button("🗑️ Descartar resultados", key="discard_scan_btn"):
                    st.session_state.scanner_resultados = None
                    st.rerun()

# --- ABA 6: FERRAMENTAS DE SUPORTE ---
with aba_suporte:
    st.markdown("### 🛠️ Ferramentas de Suporte e Manutenção Remota")
    st.write("Execute tarefas administrativas de rotina em estações individuais via WinRM de forma rápida e centralizada.")
    
    lista_pcs = carregar_computadores()
    
    col_suporte_pc, col_suporte_acao = st.columns(2)
    
    computador_selecionado = col_suporte_pc.selectbox(
        "Selecione a Estação Destino",
        options=["-- Digitar Host/IP --"] + lista_pcs,
        key="suporte_pc_select"
    )
    
    if computador_selecionado == "-- Digitar Host/IP --":
        computador_alvo = col_suporte_pc.text_input("Digite o Hostname ou IP do Computador", key="suporte_pc_text")
    else:
        computador_alvo = computador_selecionado
        
    acao_suporte = col_suporte_acao.selectbox(
        "Selecione a Ação de Manutenção",
        options=[
            "Consultar Uptime e Logon Ativo",
            "Reiniciar Spooler de Impressão",
            "Forçar Encerramento de Processo (Taskkill)",
            "Enviar Comando de Reboot (Reiniciar)",
            "Instalar CentBrowser & SoulMV (Remoto)",
            "Esvaziar Cache do CentBrowser (Forçado)"
        ],
        key="suporte_action_select"
    )
    
    # Renderiza campos extras baseado na ação
    campo_executavel = ""
    reboot_confirmado = False
    install_confirmado = False
    cache_confirmado = False
    
    if acao_suporte == "Forçar Encerramento de Processo (Taskkill)":
        campo_executavel = st.text_input(
            "Nome do executável do processo (com ou sem .exe)",
            value="SoulMV.exe",
            help="Ex: SoulMV.exe, chrome.exe, java.exe",
            key="suporte_taskkill_process"
        )
    elif acao_suporte == "Enviar Comando de Reboot (Reiniciar)":
        reboot_confirmado = st.checkbox(
            "⚠️ Confirmo que desejo enviar o comando de reinicialização forçada para este terminal.",
            value=False,
            key="suporte_reboot_confirm"
        )
    elif acao_suporte == "Instalar CentBrowser & SoulMV (Remoto)":
        install_confirmado = st.checkbox(
            "⚠️ Confirmo que desejo iniciar a instalação remota do CentBrowser e SoulMV nesta estação.",
            value=False,
            key="suporte_install_confirm"
        )
        st.info("Nota: O instalador será enviado via SMB para a pasta Temp da estação e executado silenciosamente via WinRM. Esse processo consome recursos do compartilhamento de rede local.")
    elif acao_suporte == "Esvaziar Cache do CentBrowser (Forçado)":
        cache_confirmado = st.checkbox(
            "⚠️ Confirmo que desejo encerrar os processos ativos do CentBrowser/Chrome e esvaziar todo o cache do navegador na máquina remota, ciente de que isso desconectará o usuário logado.",
            value=False,
            key="suporte_cache_confirm"
        )
        st.info("Nota: Esta ação encerrará forçadamente o navegador nas sessões de usuário ativas e removerá todos os diretórios de cache recursivamente.")
        
    if st.button("⚡ Executar Ação Remota", key="btn_run_suporte", type="primary"):
        if not computador_alvo:
            st.error("Por favor, selecione ou digite o computador de destino.")
        elif not usuario or not senha:
            st.error("Por favor, preencha as credenciais do domínio na barra lateral esquerda.")
        elif acao_suporte == "Forçar Encerramento de Processo (Taskkill)" and not campo_executavel:
            st.error("Por favor, digite o nome do processo a ser encerrado.")
        elif acao_suporte == "Enviar Comando de Reboot (Reiniciar)" and not reboot_confirmado:
            st.error("Por favor, marque a caixa de confirmação para reiniciar o computador remoto.")
        elif acao_suporte == "Instalar CentBrowser & SoulMV (Remoto)" and not install_confirmado:
            st.error("Por favor, marque a caixa de confirmação para iniciar a instalação do navegador.")
        elif acao_suporte == "Esvaziar Cache do CentBrowser (Forçado)" and not cache_confirmado:
            st.error("Por favor, marque a caixa de confirmação para forçar o esvaziamento do cache.")
        else:
            with st.spinner(f"Conectando a {computador_alvo} e executando comando remoto..."):
                # 1. Verifica conectividade básica via ping
                if not ping(computador_alvo):
                    st.error(f"❌ OFFLINE: O host {computador_alvo} não respondeu ao ping básico.")
                else:
                    # 2. Prepara o script do PowerShell correspondente
                    ps_script = ""
                    if acao_suporte == "Consultar Uptime e Logon Ativo":
                        ps_script = """
                        $ErrorActionPreference = 'Stop'
                        try {
                            $os = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop
                            $cs = Get-CimInstance Win32_ComputerSystem -ErrorAction Stop
                            $disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'" -ErrorAction Stop
                            
                            $uptime = (Get-Date) - $os.LastBootUpTime
                            $uptime_str = "$($uptime.Days) dias, $($uptime.Hours) horas, $($uptime.Minutes) minutos"
                            $logon = if ($cs.UserName) { $cs.UserName } else { "Nenhum usuário logado no console" }
                            $free_gb = [Math]::Round($disk.FreeSpace / 1GB, 2)
                            
                            [PSCustomObject]@{
                                Uptime = $uptime_str
                                UsuarioLogado = $logon
                                LastBoot = $os.LastBootUpTime.ToString("dd/MM/yyyy HH:mm:ss")
                                EspacoLivreC = $free_gb
                            } | ConvertTo-Json
                        } catch {
                            Write-Error $_.Exception.Message
                        }
                        """
                    elif acao_suporte == "Reiniciar Spooler de Impressão":
                        ps_script = """
                        $ErrorActionPreference = 'Stop'
                        try {
                            Restart-Service -Name "Spooler" -Force -ErrorAction Stop
                            "Serviço Spooler de Impressão reiniciado com sucesso!"
                        } catch {
                            Write-Error $_.Exception.Message
                        }
                        """
                    elif acao_suporte == "Forçar Encerramento de Processo (Taskkill)":
                        proc_clean = campo_executavel.replace(".exe", "").strip()
                        ps_script = f"""
                        $ErrorActionPreference = 'Stop'
                        try {{
                            $procs = Get-Process -Name "{proc_clean}" -ErrorAction SilentlyContinue
                            if ($procs) {{
                                Stop-Process -Name "{proc_clean}" -Force -ErrorAction Stop
                                "Processo(s) '{proc_clean}' encerrado(s) forçadamente com sucesso!"
                            }} else {{
                                "Nenhum processo ativo com o nome '{proc_clean}' foi encontrado na máquina."
                            }}
                        }} catch {{
                            Write-Error $_.Exception.Message
                        }}
                        """
                    elif acao_suporte == "Enviar Comando de Reboot (Reiniciar)":
                        ps_script = """
                        Restart-Computer -Force -Confirm:$false
                        "Comando de reinicialização (Reboot) enviado com sucesso!"
                        """
                    elif acao_suporte == "Esvaziar Cache do CentBrowser (Forçado)":
                        ps_script = """
                        $ErrorActionPreference = 'Stop'
                        try {
                            $procs = Get-Process -Name "chrome", "centbrowser" -ErrorAction SilentlyContinue
                            $killed = $false
                            if ($procs) {
                                Stop-Process -Name "chrome", "centbrowser" -Force -ErrorAction SilentlyContinue
                                Start-Sleep -m 500
                                $killed = $true
                            }
                            $userPaths = Get-ChildItem -Path "C:\\Users" -Directory -ErrorAction SilentlyContinue
                            $cleanedCount = 0
                            foreach ($u in $userPaths) {
                                $centPath = Join-Path $u.FullName "AppData\\Local\\CentBrowser\\User Data"
                                if (Test-Path $centPath) {
                                    $cachePaths = Get-ChildItem -Path $centPath -Recurse -Directory -Filter "*Cache*" -ErrorAction SilentlyContinue
                                    foreach ($cp in $cachePaths) {
                                        if (Test-Path $cp.FullName) {
                                            Remove-Item -Path "$($cp.FullName)\\*" -Recurse -Force -ErrorAction SilentlyContinue
                                            $cleanedCount++
                                        }
                                    }
                                }
                            }
                            $msg = "Esvaziamento do cache concluído com sucesso! $cleanedCount pastas de cache limpas."
                            if ($killed) {
                                $msg = "Processos ativos do navegador encerrados. " + $msg
                            }
                            $msg
                        } catch {
                            Write-Error $_.Exception.Message
                        }
                        """
                    elif acao_suporte == "Instalar CentBrowser & SoulMV (Remoto)":
                        prosseguir = False
                        nome_temp_local = PASTA_LOGS / f"temp_instalar_{computador_alvo}.bat"
                        try:
                            caminho_bat_original = Path("aplicativos/CENTBrowser2_1_7/InstalaCentBrowser.bat")
                            if not caminho_bat_original.exists():
                                raise Exception("Arquivo InstalaCentBrowser.bat original não foi localizado na pasta aplicativos/CENTBrowser2_1_7/.")
                            
                            conteudo = caminho_bat_original.read_text(encoding="utf-8", errors="ignore")

                            # A sessão WinRM já corre como o administrador autenticado —
                            # 'net use' herda o token Kerberos/NTLM da sessão sem expor
                            # credenciais em texto puro no script ou em disco.
                            net_use_cmd = f"net use \\\\{SERVIDOR_APLICATIVOS}\\d$ /persistent:no >nul 2>&1\r\n"
                            
                            if conteudo.startswith("@ECHO OFF"):
                                novo_conteudo = "@ECHO OFF\r\n" + net_use_cmd + conteudo[9:]
                            else:
                                novo_conteudo = net_use_cmd + conteudo
                                
                            with open(nome_temp_local, "w", encoding="utf-8") as f:
                                f.write(novo_conteudo)
                                
                            res_copia = copiar_arquivo(
                                computador_alvo,
                                nome_temp_local,
                                "/Windows/Temp/InstalaCentBrowser.bat",
                                usuario,
                                senha,
                                dominio
                            )
                            if res_copia:
                                prosseguir = True
                            else:
                                raise Exception("Falha ao copiar o script via SMB.")
                        except Exception as e_prep:
                            from lib.tradutor import traduzir_erro
                            st.error(f"❌ Erro ao enviar o script de instalação para a pasta C:\\Windows\\Temp\\ do host: {traduzir_erro(e_prep)}")
                            if os.path.exists(nome_temp_local):
                                try:
                                    os.remove(nome_temp_local)
                                except Exception:
                                    pass
                        
                        if prosseguir:
                            # A sessão WinRM já corre sob a identidade do administrador
                            # de domínio autenticado (negotiate/NTLM). O 'net use' herda
                            # automaticamente o token da sessão — nenhuma credencial
                            # precisa ser injetada em texto puro no script.
                            ps_script = """
                            $ErrorActionPreference = 'Stop'
                            try {
                                if (-not (Test-Path "C:\\Windows\\Temp")) {
                                    New-Item -ItemType Directory -Force -Path "C:\\Windows\\Temp" | Out-Null
                                }
                                $p = Start-Process cmd.exe -ArgumentList "/c C:\\Windows\\Temp\\InstalaCentBrowser.bat" -NoNewWindow -Wait -PassThru
                                $exitCode = $p.ExitCode
                                Remove-Item -Force "C:\\Windows\\Temp\\InstalaCentBrowser.bat" -ErrorAction SilentlyContinue
                                if ($exitCode -eq 0 -or $exitCode -eq 3010) {
                                    "Instalação do CentBrowser e SoulMV concluída com sucesso no host remoto!"
                                } else {
                                    throw "O script de instalação retornou código de erro: $exitCode"
                                }
                            } catch {
                                Write-Error $_.Exception.Message
                            }
                            """
                        
                    # 3. Executa via WinRM usando pypsrp
                    prosseguir_exec = True
                    if acao_suporte == "Instalar CentBrowser & SoulMV (Remoto)":
                        if not ps_script:
                            prosseguir_exec = False
                            
                    if prosseguir_exec:
                        registrar_auditoria_painel(usuario, f"Suporte - {acao_suporte}", f"Computador Alvo: {computador_alvo}")
                        try:
                            client = criar_client_winrm(computador_alvo, usuario, senha, dominio)
                            
                            stdout, streams, had_errors = client.execute_ps(ps_script)
                            
                            if had_errors:
                                msg_erro = " | ".join([str(e) for e in streams.error]) if streams.error else "Erro na execução do script PowerShell"
                                from lib.tradutor import traduzir_erro
                                st.error(f"❌ Erro na execução remota: {traduzir_erro(msg_erro)}")
                            else:
                                st.success("✅ Comando executado com sucesso!")
                                
                                # Formata saída baseado na ação
                                if acao_suporte == "Consultar Uptime e Logon Ativo":
                                    try:
                                        parsed = json.loads(stdout.strip())
                                        st.markdown("#### Detalhes do Host")
                                        
                                        # Alerta de espaço em disco no volume C: (Melhoria D)
                                        free_space = parsed.get("EspacoLivreC", 0)
                                        if free_space < 10.0:
                                            disk_color = "color: #EF4444; font-weight: bold; background-color: #FEE2E2;"
                                            disk_alert = f"⚠️ Espaço Crítico ({free_space} GB livres)"
                                        else:
                                            disk_color = "color: #10B981; font-weight: bold;"
                                            disk_alert = f"🟢 Espaço Saudável ({free_space} GB livres)"
                                            
                                        st.markdown(f"""
                                        <table style="width:100%; border: 1px solid #E2E8F0; border-collapse: collapse;">
                                          <tr style="background-color: #003865; color: white;">
                                            <th style="padding: 8px; text-align: left;">Métrica</th>
                                            <th style="padding: 8px; text-align: left;">Valor</th>
                                          </tr>
                                          <tr>
                                            <td style="padding: 8px; border: 1px solid #E2E8F0; font-weight: bold;">Tempo de Atividade (Uptime)</td>
                                            <td style="padding: 8px; border: 1px solid #E2E8F0;">{parsed.get("Uptime")}</td>
                                          </tr>
                                          <tr>
                                            <td style="padding: 8px; border: 1px solid #E2E8F0; font-weight: bold;">Usuário Logado no Console</td>
                                            <td style="padding: 8px; border: 1px solid #E2E8F0;">{parsed.get("UsuarioLogado")}</td>
                                          </tr>
                                          <tr>
                                            <td style="padding: 8px; border: 1px solid #E2E8F0; font-weight: bold;">Data/Hora do Último Boot</td>
                                            <td style="padding: 8px; border: 1px solid #E2E8F0;">{parsed.get("LastBoot")}</td>
                                          </tr>
                                          <tr>
                                            <td style="padding: 8px; border: 1px solid #E2E8F0; font-weight: bold;">Espaço Livre no Disco C:</td>
                                            <td style="padding: 8px; border: 1px solid #E2E8F0; {disk_color}">{disk_alert}</td>
                                          </tr>
                                        </table>
                                        """, unsafe_allow_html=True)
                                    except Exception:
                                        st.text(stdout.strip())
                                else:
                                    st.info(stdout.strip() if stdout else "Ação concluída sem mensagem de retorno.")
                        except Exception as e:
                            st.error(f"❌ Erro de Conexão WinRM com a máquina {computador_alvo}: {traduzir_erro(e)}")
                            st.info("Nota: Certifique-se de que a porta WinRM (5985) está liberada no Firewall local do host e que a máquina está ativa.")
                        finally:
                            nome_temp_local = PASTA_LOGS / f"temp_instalar_{computador_alvo}.bat"
                            if os.path.exists(nome_temp_local):
                                try:
                                    os.remove(nome_temp_local)
                                except Exception:
                                    pass
                                    
    st.markdown("---")
    with st.expander("📋 Configuração do WinRM nas Estações (GPO / Script PowerShell)"):
        st.markdown("""
        Para utilizar as ferramentas de suporte remoto e a coleta de inventário, o protocolo **WinRM (Windows Remote Management)** precisa estar habilitado nas estações do hospital. 
        Você pode distribuir essa configuração de forma automatizada via Diretiva de Grupo (GPO) do Active Directory ou rodando o script abaixo como Administrador no terminal Windows.
        """)
        
        script_gpo = """# Script de Configuração do WinRM para Estações de Trabalho - HMSJ
# Habilita o protocolo WinRM (HTTP/5985), define inicialização automática e configura regras do Firewall.
#
# MIGRAÇÃO PARA HTTPS (Recomendado para conformidade LGPD):
#   Após rodar este script, execute as etapas em "# [OPCIONAL] TLS/HTTPS" abaixo.
#   No servidor Orbis Deploy, ajuste config.py: WINRM_SSL = True, WINRM_PORT = 5986.

# 1. Habilita o WinRM e cria os listeners locais
Enable-PSRemoting -Force -SkipNetworkProfileCheck

# 2. Garante que o serviço WinRM está rodando e configurado como Automático
Set-Service WinRM -StartupType Automatic
Start-Service WinRM -ErrorAction SilentlyContinue

# 3. Configura a regra do Firewall do Windows para a porta 5985 (HTTP)
$firewallRule = Get-NetFirewallRule -Name "WINRM-HTTP-In-TCP-NoScope" -ErrorAction SilentlyContinue
if ($firewallRule) {
    Enable-NetFirewallRule -Name "WINRM-HTTP-In-TCP-NoScope"
    Set-NetFirewallRule -Name "WINRM-HTTP-In-TCP-NoScope" -RemoteAddress "Any"
} else {
    New-NetFirewallRule -DisplayName "Orbis Deploy - WinRM HTTP" `
                        -Direction Inbound `
                        -Action Allow `
                        -Protocol TCP `
                        -LocalPort 5985 `
                        -RemoteAddress "Any" `
                        -Enabled True
}

Write-Host "WinRM HTTP (5985) configurado e ativo!" -ForegroundColor Green

# [OPCIONAL] TLS/HTTPS — Habilita WinRM na porta 5986 com certificado autoassinado.
# Descomente e execute separadamente para ativar criptografia em trânsito (conformidade LGPD).
# Após aplicar, ajuste em config.py: WINRM_SSL = True, WINRM_PORT = 5986
<#
$cert = New-SelfSignedCertificate -DnsName $env:COMPUTERNAME -CertStoreLocation Cert:\\LocalMachine\\My
New-Item -Path WSMan:\\Localhost\\Listener -Transport HTTPS -Address * -CertificateThumbprint $cert.Thumbprint -Force
New-NetFirewallRule -DisplayName "Orbis Deploy - WinRM HTTPS" `
                    -Direction Inbound -Action Allow -Protocol TCP `
                    -LocalPort 5986 -RemoteAddress "Any" -Enabled True
Write-Host "WinRM HTTPS (5986) ativo! Atualize config.py: WINRM_SSL=True, WINRM_PORT=5986" -ForegroundColor Cyan
#>
"""
        st.code(script_gpo, language="powershell")
        st.download_button(
            label="📥 Baixar Script de Configuração (WinRM_Config.ps1)",
            data=script_gpo,
            file_name="WinRM_Config.ps1",
            mime="text/plain"
        )

# --- ABA 7: HISTÓRICO DE RELATÓRIOS ---
with aba_historico:
    st.markdown("### 📊 Painel Analítico e Histórico")
    st.write("Analise tendências de conectividade da rede hospitalar e gerencie relatórios antigos.")
    
    # Função extraída para lib/analytics.py (#8) — não mais redefinida a cada rerun
    # Renderiza gráficos se houver dados
    df_tendencia = obter_dados_tendencia()
    if not df_tendencia.empty:
        # Métricas Consolidadas
        total_runs = len(df_tendencia)
        ultima_run = df_tendencia.iloc[-1]
        media_disp = df_tendencia["Disponibilidade (%)"].mean()
        
        m_col1, m_col2, m_col3 = st.columns(3)
        m_col1.metric("Total de Execuções", f"{total_runs}")
        m_col2.metric("Última Disponibilidade", f"{ultima_run['Disponibilidade (%)']}%", help=f"Executado em {ultima_run['Data/Hora']}")
        m_col3.metric("Média de Disponibilidade", f"{media_disp:.1f}%")
        
        # Gráficos
        chart_col1, chart_col2 = st.columns(2)
        with chart_col1:
            st.markdown("#### Evolução da Disponibilidade (%)")
            df_chart_disp = df_tendencia.set_index("Data/Hora")[["Disponibilidade (%)"]]
            st.line_chart(df_chart_disp, use_container_width=True)
            
        with chart_col2:
            st.markdown("#### Distribuição de Computadores por Execução")
            df_chart_pcs = df_tendencia.set_index("Data/Hora")[["Online", "Offline", "Erros"]]
            st.bar_chart(df_chart_pcs, use_container_width=True)
    else:
        st.info("Execute rotinas em lote para gerar dados de tendências analíticas no painel.")

    st.markdown("---")
    st.markdown("### 📁 Visualização de Relatórios Salvos")
    st.write("Abra e visualize os arquivos CSV gerados nas execuções de deploys, inventários e limpezas.")
    
    arquivos_csv = sorted(
        [f for f in os.listdir(PASTA_RELATORIOS) if f.endswith(".csv")],
        reverse=True
    )
    
    if not arquivos_csv:
        st.info("Nenhum relatório CSV gerado até o momento.")
    else:
        csv_selecionado = st.selectbox("Selecione um relatório para visualização", arquivos_csv)
        
        if csv_selecionado:
            caminho_csv = PASTA_RELATORIOS / csv_selecionado
            try:
                df_rel = pd.read_csv(caminho_csv, delimiter=";", encoding="utf-8-sig")
                st.dataframe(df_rel, use_container_width=True)
                
                if "Espaco_Livre" in df_rel.columns:
                    critical_disk_pcs = []
                    for idx, row in df_rel.iterrows():
                        espaco_str = str(row["Espaco_Livre"])
                        if "GB" in espaco_str:
                            try:
                                val = float(espaco_str.replace("GB", "").strip())
                                if val < 10.0:
                                    critical_disk_pcs.append({
                                        "Computador": row["Computador"],
                                        "Espaço Livre": espaco_str,
                                        "IP": row.get("IP", "N/A"),
                                        "Usuário Logado": row.get("Usuario_Logado", "N/A")
                                    })
                            except Exception:
                                pass
                    if critical_disk_pcs:
                        st.warning("🚨 **Alerta de Infraestrutura:** Foram localizados terminais clínicos com menos de 10 GB de espaço livre em disco!")
                        st.dataframe(pd.DataFrame(critical_disk_pcs), use_container_width=True)
                
                st.download_button(
                    label="📥 Fazer Download do CSV",
                    data=caminho_csv.read_bytes(),
                    file_name=csv_selecionado,
                    mime="text/csv"
                )
            except Exception as e:
                st.error(f"Erro ao ler relatório: {e}")
                
    st.markdown("---")
    st.markdown("### 📜 Logs de Auditoria do Console")
    
    arquivos_logs = sorted(
        [f for f in os.listdir(PASTA_LOGS) if f.endswith(".log")],
        reverse=True
    )
    
    if not arquivos_logs:
        st.info("Nenhum log de auditoria encontrado.")
    else:
        log_selecionado = st.selectbox("Selecione um arquivo de Log", arquivos_logs)
        
        if log_selecionado:
            caminho_log = PASTA_LOGS / log_selecionado
            try:
                conteudo_log = caminho_log.read_text(encoding="utf-8")
                st.text_area("Log de Execução", value=conteudo_log, height=300)
            except Exception as e:
                st.error(f"Erro ao ler log: {e}")

    st.markdown("---")
    st.markdown("### 🧹 Rotação e Limpeza de Histórico")
    st.write("Remova automaticamente relatórios antigos para economizar espaço em disco.")
    
    rot_col1, rot_col2 = st.columns([1, 2])
    with rot_col1:
        dias_manter = st.number_input("Manter arquivos dos últimos (dias):", min_value=1, max_value=365, value=30, key="dias_rotacao")
    with rot_col2:
        st.write("")
        st.write("")
        if st.button("🗑️ Executar Limpeza e Rotação de Logs", key="btn_clear_logs", use_container_width=True):
            agora = time.time()
            limite_segundos = dias_manter * 24 * 60 * 60
            removidos_csv = 0
            removidos_log = 0
            
            # Limpeza na PASTA_RELATORIOS
            for f in os.listdir(PASTA_RELATORIOS):
                if f.endswith(".csv"):
                    caminho = PASTA_RELATORIOS / f
                    if (agora - os.path.getmtime(caminho)) > limite_segundos:
                        try:
                            os.remove(caminho)
                            removidos_csv += 1
                        except Exception:
                            pass
                        
            # Limpeza na PASTA_LOGS
            for f in os.listdir(PASTA_LOGS):
                if f.endswith(".log") and f != "auditoria_painel.log":
                    caminho = PASTA_LOGS / f
                    if (agora - os.path.getmtime(caminho)) > limite_segundos:
                        try:
                            os.remove(caminho)
                            removidos_log += 1
                        except Exception:
                            pass
                        
            st.success(f"🧹 Rotação concluída! Removidos {removidos_csv} relatórios CSV e {removidos_log} arquivos de log (idade superior a {dias_manter} dias).")
            time.sleep(1.5)
            st.rerun()
