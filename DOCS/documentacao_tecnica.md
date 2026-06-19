# Manual Técnico e Operacional: Orbis Deploy
**Hospital Municipal São José**  
**Arquiteto de Automação de Infraestrutura**

O **Orbis Deploy** é uma plataforma de automação desenvolvida em Python executada a partir de servidores Linux para o gerenciamento, deploy, limpeza e inventariamento remoto de mais de 600 estações Windows em ambiente hospitalar crítico 24x7.

---

## 1. Arquitetura e Estrutura de Pastas

O projeto adota uma estrutura modular e de fácil auditoria, atendendo estritamente ao layout obrigatório:

```text
orbis-deploy/
│
├── config.py             # Configurações globais, alvos de limpeza e limites
├── computadores.txt      # Lista de hostnames ou IPs das estações de destino
├── .env                  # Arquivo opcional para credenciais automatizadas
│
├── atalhos/              # Repositório de atalhos (.lnk, .url) para deploy
├── relatorios/           # Relatórios CSV gerados em cada execução
├── logs/                 # Logs de auditoria gerados por execução
│
├── deploy_atalhos.py     # Script para implantação de atalhos no Desktop Público
├── limpeza.py            # Script para remoção de arquivos e pastas obsoletas
├── limpar_temp.py        # Script para limpeza concorrente de arquivos temporários de usuários
├── inventario.py         # Script para coleta de hardware, SO, IP e sessões
├── app.py                # Painel de controle Web (Streamlit) para interface gráfica e auditoria
│
└── lib/                  # Módulos auxiliares
    ├── credenciais.py    # Aquisição segura de credenciais (getpass / env)
    ├── rede.py           # Módulo de teste de conectividade rápida (ping)
    ├── smb.py            # Biblioteca SMB robusta (smbclient prioritário + pysmb fallback)
    ├── relatorio.py      # Mecanismo de exportação de relatórios CSV
    └── auditoria.py      # Logger de auditoria e consolidador de relatórios
```

---

## 2. Configurações Globais e Listas Dinâmicas (`config.py`)

As definições operacionais estão concentradas no arquivo `config.py` e em um arquivo de texto unificado na raiz:
* `MAX_THREADS = 30`: Controla o nível de concorrência para processamento das 600+ estações simultaneamente (balanceado para evitar gargalos de rede/I/O).
* `TIMEOUT_PING = 1`: Tempo máximo de espera para o teste rápido de conectividade ICMP.
* `limpeza.txt`: Lista unificada de arquivos, atalhos e diretórios/pastas a serem removidos das estações.

---

## 3. Segurança de Credenciais e Proteção Contra Bloqueio (AD Lockout)

Conforme diretrizes hospitalares de segurança, **nunca há hardcode de credenciais** no código ou exposição em logs.
As credenciais de domínio podem ser fornecidas de duas maneiras:

1. **Modo Interativo (Segurança Padrão):**
   Ao iniciar qualquer script, o operador será solicitado a digitar o usuário do domínio e a senha de forma segura via terminal (utilizando `getpass` oculto).
   
2. **Modo Automação (CI/CD ou Agendamento Cron):**
   Crie um arquivo `.env` na raiz do projeto contendo as variáveis:
   ```env
   ORBIS_USER=usuario_administrador
   ORBIS_PASSWORD=sua_senha_segura
   ```
   *Nota: Garanta que o arquivo `.env` possua permissões restritivas de leitura (`chmod 600 .env`) no Linux.*

3. **Auto-Timeout por Inatividade (Auto-Logout):**
   Com o intuito de prevenir o acesso não autorizado caso a console seja deixada aberta pelo operador, o painel encerra a sessão e limpa todas as credenciais da RAM (`st.session_state.ad_pass_enc = ""`) automaticamente após **15 minutos (900 segundos)** de inatividade, redirecionando o operador para o login gate.

### Pre-flight Check (Validação Prévia)
Para impedir que credenciais inválidas ou senhas digitadas incorretamente bloqueiem instantaneamente a conta administrativa de serviço no Active Directory (devido a regras de Lockout sob alto volume concorrente), o sistema realiza um **teste de autenticação preventivo**.
Antes de disparar as threads em lote, o script busca uma estação ativa e realiza uma tentativa única de logon rápido. Se o AD recusar a credencial por falha de autenticação, o script é **abortado imediatamente**, prevenindo o bloqueio da conta administrativa.

---

## 4. Comunicação e Resiliência

### Rede e Ping
Antes de qualquer tentativa de conexão SMB ou WinRM, o script executa um ping rápido contra a máquina alvo. Se a máquina não responder no tempo limite configurado (`TIMEOUT_PING`), ela é imediatamente classificada como `OFFLINE` no resumo de auditoria, evitando o travamento de threads e timeouts excessivos de conexão.

### Comunicação SMB
A comunicação com o compartilhamento administrativo `C$` das estações Windows utiliza **SMB3** de forma prioritária.
O pipeline possui fallback automático:
1. **smbclient (CLI):** Utilizado para transferências rápidas e eficientes de arquivos e comandos simples via subprocesso Linux.
2. **pysmb (API Python):** Caso o `smbclient` falhe na comunicação ou negociação de portas, o sistema aciona a API interna do `pysmb` na porta TCP 445 de forma transparente para realizar a operação.

---

## 5. Manual de Operação e Scripts

Sempre execute os scripts de dentro do ambiente virtual configurado:

### A. Deploy de Atalhos
Distribui todos os arquivos `.url` e `.lnk` localizados no diretório `atalhos/` para a pasta `C:\Users\Public\Desktop` de todas as estações ativas.
```bash
.venv/bin/python deploy_atalhos.py
```

### B. Limpeza de Estações
Localiza e deleta arquivos e diretórios/pastas obsoletas configurados de forma unificada no arquivo `limpeza.txt`. O script detecta em tempo real o tipo de cada objeto (se é arquivo ou pasta) e executa a remoção adequada de cada item.
```bash
.venv/bin/python limpeza.py
```

### C. Limpeza de Pastas Temporárias de Usuários
Efetua a varredura nas pastas de perfil de usuários (`C:\Users`) e deleta arquivos e diretórios da pasta `AppData\Local\Temp` para liberar espaço em disco.
```bash
.venv/bin/python limpar_temp.py
```

### D. Coleta de Inventário
Conecta-se à estação via PowerShell Remoting (WinRM/pypsrp) e extrai informações detalhadas em formato JSON nativo: Hostname, IP ativo, Sistema Operacional, Espaço Livre em C: e Usuário logado fisicamente no console.
```bash
.venv/bin/python inventario.py
```

---

## 5. Painel de Controle Web GUI (`app.py`)

A plataforma conta com um Painel Web amigável construído em **Streamlit**, permitindo gerenciar todo o fluxo operacional a partir do navegador.

### A. Executando o Painel
Para rodar a interface de forma contínua no servidor:
```bash
.venv/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

### B. Recursos Disponíveis
* **Portal de Autenticação AD (Login Gate)**: Tela de login inicial restritiva e institucional. Valida as credenciais do operador contra o domínio Active Directory por meio de testes SMB contra um terminal ativo selecionado da lista ou digitado manualmente, bloqueando o acesso total à aplicação para usuários não autenticados. Possui um controle de autorização integrado baseado em perfil: apenas usuários administradores (cujo login inicia com a letra 'a' ou 'A') são autorizados a entrar, enquanto usuários comuns (iniciados com 'u' ou 'U') são rejeitados. Para maior segurança, as credenciais de sessão são criptografadas simetricamente em memória volátil (`st.session_state`) usando uma chave simétrica temporária gerada aleatoriamente a cada nova sessão de execução do navegador (`os.urandom`), impedindo vazamento de senhas em texto puro na RAM do servidor.
* **Painel Executivo**: Dispare qualquer uma das 4 rotinas com monitoramento em tempo real (barra de progresso, métricas rápidas de sucesso/erro e tabela de estações).
* **Painel de Conectividade em Lote**: Realize uma varredura de conectividade em tempo real para todos os hosts cadastrados com exibição de métricas (Online, Offline e % Disponibilidade) e tabela detalhada.
* **Filtragem Inteligente (Ping Sweep Pré-Processamento)**: Ao habilitar a opção correspondente, o motor do deploy realiza um ping sweep concorrente prévio. Estações identificadas como offline são registradas diretamente nos logs e relatórios como `OFFLINE` de forma instantânea, economizando 100% dos timeouts de fila e concentrando o processamento real apenas nos computadores online.
* **Gestão de Alvos**: Altere `computadores.txt` e `limpeza.txt` diretamente em caixas de edição na tela.
* **Upload de Atalhos**: Arraste e solte novos arquivos `.lnk` ou `.url` diretamente na pasta `atalhos/`.
* **Scanner de Rede (Descoberta Ativa)**: Varra subredes inteiras (formato CIDR ou faixa com hífen) à procura de terminais Windows com porta SMB (445) aberta. O sistema autodetecta a subrede local do servidor para conveniência e permite resolver nomes de hosts via DNS e importá-los diretamente para a lista oficial de computadores com apenas um clique.
* **Diagnóstico Individual (Troubleshooting)**: Execute testes de 4 etapas em tempo real para qualquer estação específica da rede (Ping ICMP -> Conectividade SMB 445 -> Autenticação Active Directory no compartilhamento C$ -> Escrita/Remoção de arquivo temporário de teste no Desktop Público), exibindo logs detalhados e alertas de diagnóstico para rápida resolução de problemas.
* **Ferramentas de Suporte Remoto**: Execute ações administrativas pontuais em estações de forma isolada via WinRM (Reiniciar serviço de Spooler de Impressão, Encerrar processos congelados como o SoulMV.exe por taskkill remoto, Enviar sinalizador de Reboot/Reinicialização forçada, Consultar Uptime detalhado, Logon ativo e Espaço livre de armazenamento em disco com alertas visuais integrados, e Instalação/Atualização silenciosa e remota do CentBrowser & cliente SoulMV).
* **Tradutor de Erros Operacionais**: Integração com dicionário de erros (`lib/tradutor.py`) para converter exceções de rede, portas, SMB e WinRM em diagnósticos amigáveis e explicativos em português para o operador técnico.
* **Alertas Proativos de Infraestrutura**: Ao carregar um relatório de inventário consolidado, o sistema audita automaticamente a coluna de armazenamento e exibe um painel de alerta contendo as estações críticas que possuem menos de 10 GB de espaço em disco no volume principal `C:`.
* **Histórico e Downloads**: Visualize planilhas CSV e logs de execução em tabelas interativas na tela e faça download dos relatórios.

*Fallback:* Se a porta WinRM (5985/5986) estiver bloqueada na estação, o sistema utiliza a rede local e resolução DNS do Python para mapear o Hostname e o IP da máquina, registrando os demais campos como `N/A (Erro WinRM)` sem travar a execução.

---

## 6. Auditoria e Rastreabilidade

Cada execução gera logs e relatórios automáticos que garantem a auditoria completa de cada ação.

### Log de Execução (`logs/`)
Salvo em `logs/[nome_do_processo]_[timestamp].log` com o formato exato requerido:
```text
[Data/Hora]
[Computador]
[Ação]
[Resultado]
[Mensagem]
```
Exemplo de entrada:
```text
2026-06-12 09:15:22
HSJ1369DW
REMOVER_ARQUIVO
OK
Users/Public/Desktop/SoulMV.lnk removido com sucesso
```

### Relatórios CSV (`relatorios/`)
Dois relatórios são exportados no final de cada processo (utilizando `;` como delimitador para compatibilidade nativa com planilhas Excel em português):

1. **Relatório Resumo:**  
   `[nome_do_processo]_resumo_[timestamp].csv`
   * Colunas: `Computador`, `Status`, `Itens_Removidos`, `Itens_Nao_Encontrados`

2. **Relatório Detalhado:**  
   `[nome_do_processo]_detalhado_[timestamp].csv`
   * Colunas: `Computador`, `Objeto`, `Tipo`, `Resultado`

3. **Inventário Consolidado (Exclusivo do Inventário):**  
   `inventario_geral_[timestamp].csv`
   * Colunas: `Computador`, `Status`, `IP`, `Sistema_Operacional`, `Espaco_Livre`, `Usuario_Logado`, `Data_Coleta`

4. **Log de Auditoria da Console Web (`logs/auditoria_painel.log`):**  
   Registra todas as ações interativas efetuadas pelos técnicos na interface gráfica, incluindo logs de login, logout, encerramento de sessão por inatividade (Auto-timeout) e execuções de ferramentas de suporte e deploys em lote.

   *Exemplo de entrada:*
   ```text
   [2026-06-19 08:30:15] Operador: a1234 | Ação: Autenticação | Detalhe: Logon efetuado com sucesso na console web.
   [2026-06-19 08:45:00] Operador: a1234 | Ação: Suporte - Reiniciar Spooler de Impressão | Detalhe: Computador Alvo: HSJ1024
   [2026-06-19 09:00:10] Operador: a1234 | Ação: Timeout | Detalhe: Sessão encerrada por inatividade.
   ```

---

## 7. Filosofia de Ambiente Crítico Hospitalar

1. **Segurança acima de Velocidade:** O ping e os limites de conexão evitam sobrecargas na rede interna do hospital.
2. **Auditoria acima de Conveniência:** Cada arquivo deletado ou alterado é logado com a mensagem exata do erro retornado pelo Windows ou pelo smbclient. Não há falhas silenciosas.
3. **Confiabilidade:** O paralelismo permite cobrir todas as 600+ estações em poucos minutos, garantindo que as atualizações críticas de sistemas médicos (ex. SoulMV PEP) cheguem aos terminais sem interrupções operacionais.

---

## 8. Histórico de Correções Técnicas e Estabilização

### A. Resolução de Vazamento de Descritores de Arquivos (Too Many Open Files - Junho/2026)
*   **Problema:** Sob execução altamente concorrente (50 threads) e processamento de centenas de estações (555+ computadores) com múltiplos itens configurados para limpeza unificada no `limpeza.txt`, o script apresentou falha com `OSError: [Errno 24] Too many open files`. A tabela de File Descriptors (FDs) do processo Python atingiu o limite padrão (`1024`), bloqueando a abertura do `/dev/null` nos subprocessos e no arquivo de log.
*   **Causa Raiz:** A função `verificar_se_diretorio` em `lib/smb.py` abria conexões `pysmb` com sucesso mas carecia da cláusula `finally: if conn: conn.close()`. Sockets TCP permaneciam abertos na tabela de conexões do processo principal até a coleta tardia do Garbage Collector. Adicionalmente, a gravação concorrente de logs nas threads sem lock gerava disputa de descritores.
*   **Ações de Correção:**
    1.  **Fechamento Síncrono de Sockets:** Introdução do bloco `finally` em `verificar_se_diretorio` e try/except detalhado em `conectar_pysmb` para forçar o fechamento de sockets do `pysmb` em caso de erros e timeouts. Isso faz com que o kernel do Linux recupere e libere o FD correspondente instantaneamente.
    2.  **Sincronização do Logger (Thread-Safe):** Adicionado `threading.Lock` na classe `Auditoria` (`lib/auditoria.py`), serializando as chamadas de abertura/escrita do log físico do script e evitando o acúmulo de concorrência de I/O sobre o mesmo arquivo.

---

## 9. Roadmap de Desenvolvimento Futuro

### A. Integração com Bot de Telegram (Controle Móvel Remoto)
*   **Objetivo**: Permitir que operadores e administradores de TI autorizados consultem o status da rede e disparem tarefas em lote por comandos de chat no Telegram.
*   **Arquitetura Planejada**:
    *   **Long Polling Loop**: Execução de uma thread daemon em background que consome a API oficial do Telegram (`getUpdates`) sem expor portas de entrada ou exigir HTTPS/CORS público na infraestrutura do hospital.
    *   **Controle de Acesso por ID (Allowlist)**: Restrição rígida a chat IDs configurados. Tentativas de acessos externos desconhecidos serão descartadas e reportadas.
    *   **Autenticação do Chat**: Permite autenticação por comando `/login [usuario] [senha] [dominio]`. O bot executa a validação contra o AD em tempo real e em seguida invoca `deleteMessage` para remover as credenciais do histórico de mensagens para fins de segurança.
    *   **Comandos Propostos**:
        *   `/status` - Executa varredura (Ping Sweep) rápida e retorna métricas consolidadas de disponibilidade.
        *   `/deploy_atalhos` - Executa a rotina de atalhos em lote nas máquinas online.
        *   `/limpeza` - Dispara a limpeza de arquivos obsoletos do sistema.
        *   `/limpar_temp` - Inicia a remoção de caches e pastas temporárias de usuários.
        *   `/inventario` - Coleta e anexa no chat o CSV consolidado com o inventário físico da rede.
        *   `/ajuda` - Lista todos os comandos disponíveis e sintaxe recomendada.
*   **Entrega de Relatórios**: Ao término de cada rotina disparada, o bot compila os resultados e anexa o relatório CSV final diretamente no chat privado do operador.
