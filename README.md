# Orbis Deploy - Plataforma de Automação de Infraestrutura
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
├── inventario.py         # Script para coleta de hardware, SO, IP e sessões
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

As definições operacionais estão concentradas no arquivo `config.py` e em dois arquivos de texto dedicados na raiz:
* `MAX_THREADS = 50`: Controla o nível de concorrência para processamento das 600+ estações simultaneamente.
* `TIMEOUT_PING = 1`: Tempo máximo de espera para o teste rápido de conectividade ICMP.
* `arquivos_limpeza.txt`: Lista de atalhos e arquivos a serem excluídos do Desktop Público ou subpastas das estações.
* `pastas_limpeza.txt`: Lista de diretórios a serem removidos recursivamente das estações (ex: `weasis-portable`, `BMA`, `Recursos`, etc.).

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
Localiza e deleta arquivos obsoletos e diretórios específicos configurados em `arquivos_limpeza.txt` e `pastas_limpeza.txt`. Adicionalmente, o script realiza a esvaziação automática de arquivos temporários contidos no perfil de todos os usuários da estação (`AppData\Local\Temp`), pulando de forma segura arquivos que estejam em uso pelo sistema operacional ou pelo usuário.
```bash
.venv/bin/python limpeza.py
```

### C. Coleta de Inventário
Conecta-se à estação via PowerShell Remoting (WinRM/pypsrp) e extrai informações detalhadas em formato JSON nativo: Hostname, IP ativo, Sistema Operacional, Espaço Livre em C: e Usuário logado fisicamente no console.
```bash
.venv/bin/python inventario.py
```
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

---

## 7. Filosofia de Ambiente Crítico Hospitalar

1. **Segurança acima de Velocidade:** O ping e os limites de conexão evitam sobrecargas na rede interna do hospital.
2. **Auditoria acima de Conveniência:** Cada arquivo deletado ou alterado é logado com a mensagem exata do erro retornado pelo Windows ou pelo smbclient. Não há falhas silenciosas.
3. **Confiabilidade:** O paralelismo permite cobrir todas as 600+ estações em poucos minutos, garantindo que as atualizações críticas de sistemas médicos (ex. SoulMV PEP) cheguem aos terminais sem interrupções operacionais.
