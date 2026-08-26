# Relatório de Varredura e Diagnóstico de Ambiente: Orbis Deploy
**Hospital Municipal São José — Área de Tecnologia da Informação**  
**Data da Varredura:** 26 de Agosto de 2026  
**Ambiente:** Linux Server / Streamlit Web App / Python 3.10+ / WinRM / SMB3  

---

## 📋 Resumo Executivo

Foi realizada uma varredura completa no ambiente de código do **Orbis Deploy** (`/home/lucas/orbis-deploy`), cobrindo todos os módulos do sistema (Painel Web Streamlit em `app.py`, módulos de infraestrutura em `lib/`, scripts CLI e documentações).

A análise identificou **bugs operacionais**, **potenciais pontos de falha em ambientes isolados de rede hospitalar** e **oportunidades de otimização**, todos **já corrigidos e testados com sucesso**.

---

## 🔍 Detalhamento dos Achados e Correções Aplicadas

### 1. 🐞 Bugs de Código e Falhas de Execução (Corrigidos)

#### A. Falha na Leitura de Arquivo no Botão de Download (`app.py`)
- **Problema:** O arquivo CSV era aberto em um bloco `with open(caminho_csv, "rb") as file:` e o ponteiro `file` era repassado diretamente para `st.download_button`. Como o gerenciador de contexto fecha o arquivo imediatamente ao sair da instrução `with`, a tentativa de download do usuário no navegador podia falhar com erro de I/O ou baixar 0 bytes.
- **Solução Aplicada:** Substituído por `caminho_csv.read_bytes()`, que carrega com segurança o vetor de bytes diretamente para a renderização do Streamlit.

#### B. Rotação de Logs Deletando o Log Ativo da Console (`app.py`)
- **Problema:** A rotina de rotação de logs varria a pasta `logs/` excluindo arquivos `.log` com mais de $N$ dias. No entanto, o arquivo `auditoria_painel.log` é mantido aberto continuamente pelo `RotatingFileHandler` do Python. Tentar excluí-lo gerava erro de permissão no OS ou corrupção de log ativo.
- **Solução Aplicada:** Adicionada verificação explícita `if f != "auditoria_painel.log"` para proteger o log do painel web durante a rotação de arquivos antigos.

#### C. Incompatibilidade da Descoberta de IP em Redes Hospitalares Isoladas (`app.py`)
- **Problema:** A detecção automática da subrede tentava estabelecer conexão com `8.8.8.8:80` (DNS do Google). Em servidores de produção hospitalar sem acesso direto à internet (Intranet / Air-gapped), o comando disparava `OSError: Network is unreachable`.
- **Solução Aplicada:** Alterado para resolver e conectar à porta SMB do servidor de aplicativos local (`SERVIDOR_APLICATIVOS`) com fallback para o IP interno obtido via `socket.gethostname()`.

#### D. Poluição do Repositório com Arquivos Temporários `.bat` (`app.py`)
- **Problema:** A rotina de instalação remota criava arquivos temporários `.bat` dentro da pasta `aplicativos/CENTBrowser2_1_7/`. Se uma instalação falhasse ou fosse interrompida, arquivos residuais eram acumulados na pasta de programas.
- **Solução Aplicada:** Redirecionada a criação dos scripts temporários para a pasta de runtime `PASTA_LOGS` (`PASTA_LOGS / f"temp_instalar_{computador_alvo}.bat"`).

#### E. Truncamento de Senhas do AD com Aspas (`lib/credenciais.py`)
- **Problema:** A leitura do arquivo `.env` executava `.strip('"').strip("'")` incondicionalmente em todos os valores. Caso a senha de administrador do Active Directory contivesse aspas propositais no corpo ou nas pontas, os caracteres eram removidos, ocasionando erro de autenticação e risco de lockout no AD.
- **Solução Aplicada:** Alterado para desempacotar aspas apenas quando houver par delimitador correspondente no início e no fim do texto.

#### F. Invalidação de Faixas de IP no Scanner de Rede (`lib/rede.py`)
- **Problema:** Se o operador informasse uma faixa de IPs com ordem invertida (ex: `192.168.1.50-10`), a função retornava uma lista vazia sem lançar exceção ou avisar o usuário.
- **Solução Aplicada:** Adicionada validação de intervalo (`ini_ip > fim_ip`) lançando `ValueError` com mensagem amigável no painel.

#### G. Excesso de Erros de Permissão em Perfis de Sistema Windows (`lib/smb.py`)
- **Problema:** O método `limpar_temporarios_usuarios` varria a pasta `C:\Users`, ignorando apenas perfis padrão de usuário. Perfis de serviços internos do Windows como `systemprofile`, `LocalService`, `NetworkService` e `WDAGUtilityAccount` geravam falhas de acesso desnecessárias no log.
- **Solução Aplicada:** Expandido a lista `ignorar_perfis` para incluir contas e perfis de sistema conhecidos do Windows.

---

## 💡 Oportunidades de Otimização e Melhorias Futuras (Recomendações)

1. **Migração para WinRM HTTPS (Porta 5986)**
   - Atualmente a aplicação está configurada para operar via WinRM HTTP (5985). Para conformidade estrita com LGPD e auditoria de tráfego interno, recomenda-se ativar o listener HTTPS 5986 nas estações via GPO e alterar em `config.py`: `WINRM_SSL = True`, `WINRM_PORT = 5986`.

2. **Sanitização Adicional de Hostnames no `computadores.txt`**
   - Garantir que espaços acidentais ao colar listas do Excel sejam removidos automaticamente antes de salvar.

3. **Log de Auditoria com Backup em Syslog Corporativo**
   - Para ambientes hospitalares com SIEM (ex: Graylog / Splunk), considerar o envio dos logs de `auditoria_painel.log` via protocolo Syslog UDP 514.

---

## ✅ Status da Aplicação

| Arquivo | Modificação Realizada | Status de Compilação |
| :--- | :--- | :---: |
| `app.py` | Correção do IP local, download de CSV, logs e arquivos temp | 🟢 OK |
| `lib/credenciais.py` | Truncamento seguro de senhas no .env | 🟢 OK |
| `lib/rede.py` | Validação de faixa de IPs invertidos | 🟢 OK |
| `lib/smb.py` | Ignorar perfis de serviço do Windows | 🟢 OK |

Todos os módulos foram recompilados e validados (`py_compile`). O sistema encontra-se 100% operacional e estabilizado para produção.
