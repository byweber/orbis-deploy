# Manual do Usuário — Orbis Deploy
> **Plataforma de Automação de Infraestrutura e Gestão de Terminais**  
> **Organização:** Hospital Municipal São José  
> **Ambiente:** Crítico 24x7 (600+ Estações Windows)

---

## 1. Introdução à Plataforma

O **Orbis Deploy** é uma plataforma de automação baseada em Python, executada a partir de um servidor Linux central, desenvolvida para gerenciar remotamente estações de trabalho Windows sem a necessidade de agentes instalados nas pontas (*agentless*).

A plataforma foi arquitetada sob três pilares fundamentais:

* **Deploy:** Distribuição de novos atalhos e arquivos corporativos.
* **Limpeza:** Sanitização de instaladores antigos, diretórios obsoletos (como MV2000) e pastas temporárias de perfis de usuários.
* **Inventário:** Coleta ágil de dados de conformidade (versão do OS, espaço em disco e usuário logado).

---

## 2. Estrutura de Pastas e Componentes

Ao acessar o diretório da plataforma no servidor Linux (`/home/lucas/orbis-deploy`), você encontrará a seguinte organização:

* 📂 `atalhos/` — Insira aqui os atalhos (`.lnk` ou `.url`) que deseja distribuir para os desktops das estações.
* 📂 `logs/` — Logs históricos de auditoria em tempo de execução.
* 📂 `relatorios/` — Planilhas CSV estruturadas contendo resumos e listagens detalhadas de cada execução.
* 📄 `computadores.txt` — Arquivo de texto contendo a lista de hostnames ou IPs das estações que serão alvo das automações.
* 📄 `limpeza.txt` — Lista unificada de arquivos, atalhos e diretórios/pastas que devem ser deletados dos terminais.
* 📄 `limpar_temp.py` — Script executor da limpeza concorrente de arquivos temporários nos perfis de usuários.
* 📄 `app.py` — Painel Web em Streamlit para gerenciamento de todas as rotinas pelo navegador.
* 📄 `config.py` — Configurações globais (número de threads concorrentes, timeouts e domínio do hospital).

---

## 3. Preparação para Execução

Antes de rodar qualquer rotina, certifique-se de realizar os passos de preparação a seguir:

### A. Alimentar a Lista de Estações

Abra o arquivo `computadores.txt` e adicione um hostname ou IP por linha.

* Linhas em branco ou iniciadas com `#` serão ignoradas.
* Exemplo de `computadores.txt`:

  ```text
  # Estações do Bloco A
  HSJ1004DW
  HSJ1025DW
  # Estações do Bloco B
  HSJ5196DW
  ```

### B. Configurar Credenciais

Para interagir com as estações Windows, o script precisa de credenciais de **Administrador do Domínio** ou de **Administrador Local** das máquinas.
Você pode fornecê-las de duas formas:

1. **Modo Interativo (Segurança Padrão):**
    Ao executar qualquer script, a tela solicitará que você digite o **Usuário** e a **Senha**. O campo de senha ficará oculto enquanto você digita por questões de segurança.
2. **Modo Automatizado (.env):**
    Caso a execução seja agendada via Cron, crie um arquivo `.env` na raiz do projeto contendo:

    ```env
    ORBIS_USER=seu_usuario_ad
    ORBIS_PASSWORD=sua_senha_ad
    ```

    > [!IMPORTANT]
    > Certifique-se de restringir a leitura deste arquivo no Linux executando o comando `chmod 600 .env` para garantir a segurança operacional.

---

## 4. Executando via Painel Web (GUI)

Esta é a forma recomendada de operar a ferramenta, oferecendo controle visual, uploads simplificados e monitoramento de progresso.

1. **Iniciar o Painel**: No terminal do servidor Linux, execute:

   ```bash
   .venv/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0
   ```

2. **Acessar o Painel**: Abra o navegador da sua máquina e acesse:

   ```
   http://<IP_DO_SERVIDOR_LINUX>:8501
   ```

3. **Autenticação Inicial (Login AD)**:
   * Ao carregar a página, uma tela de login institucional solicitará seu **Usuário do Domínio**, **Senha** e **Domínio AD**.
   * O portal validará suas credenciais em tempo real contra o domínio Active Directory através de uma estação ativa selecionada (você pode deixar a opção padrão de selecionar a primeira ativa automaticamente ou digitar um host específico).
   * **Controle de Autorização**: Para maior segurança, o sistema valida a permissão do perfil: apenas contas de administradores de TI (cujo nome de usuário do domínio inicia com a letra **'a'** ou **'A'**, ex: `a92277`) são autorizadas a acessar o console. Usuários comuns (com login iniciado com **'u'** ou **'U'**, ex: `u92277`) terão o acesso negado mesmo que insiram a senha correta do AD.
   * Após a validação com sucesso, o console é liberado e suas credenciais são repassadas automaticamente para a barra lateral para evitar re-digitação.
   * Para desconectar, clique no botão **"🚪 Encerrar Sessão"** localizado no rodapé da barra lateral esquerda.

4. **Abas Disponíveis**:
   * **Executar Tarefas**: Insira as credenciais na barra lateral esquerda, escolha a rotina e clique em "Iniciar Processamento" para execução em lote. 
     * **Estado de Conectividade (Ping em Lote)**: No topo da aba, utilize o painel expansível para varrer e diagnosticar a latência e status (Online/Offline) de todos os computadores em tempo real.
     * **Filtrar apenas Online**: Marque a caixa *Filtrar apenas Online (Ping Sweep)* para que a rotina em lote ignore computadores desligados de forma instantânea, reduzindo significativamente o tempo total de processamento.
     * **Diagnóstico Individual (Troubleshooting)**: Localizado no rodapé da aba, serve para rodar testes individuais de 4 etapas (Rede, Porta, AD e Escrita Física) em uma máquina com falha.
   * **Lista de Computadores / Regras de Limpeza**: Permite editar e salvar os arquivos de configuração diretamente na tela.
   * **Gerenciador de Atalhos**: Permite fazer o upload de atalhos e remover os antigos por drag-and-drop.
   * **Scanner de Rede**: Permite varrer subredes ou faixas de IP da rede hospitalar concorrentemente para localizar computadores ativos com a porta SMB (445) aberta. Os computadores detectados podem ter seus nomes de host resolvidos pelo DNS interno e ser adicionados/importados diretamente para o arquivo oficial `computadores.txt` com um clique.
   * **Ferramentas de Suporte**: Aba voltada para manutenção isolada e rápida de estações. Permite selecionar ou digitar um computador e enviar comandos via WinRM para: consultar tempo de atividade (Uptime) e usuário logado, reiniciar o serviço de Spooler de Impressão local, encerrar processos travados forçadamente (Taskkill), reiniciar o terminal remotamente, instalar/atualizar de forma silenciosa e remota o CentBrowser e o cliente SoulMV, ou forçar o encerramento do CentBrowser e esvaziar o cache de navegação local.
   * **Histórico de Relatórios**: Visualize e faça o download dos relatórios CSV anteriores e visualize logs de auditoria históricos. Ao visualizar relatórios de inventário, o painel analisa o armazenamento e exibe um alerta automático caso encontre estações com menos de 10 GB livres em disco.

---

## 5. Executando via Terminal (Console)

Caso prefira operar via terminal, utilize o ambiente virtual Python (`.venv`) para executar os comandos diretamente:

### Rotina A: Deploy de Atalhos

Utilizada para distribuir novos sistemas ou formulários (ex: atalhos para prontuários eletrônicos) nos desktops de todas as estações.

1. Coloque os arquivos `.lnk` ou `.url` dentro do diretório `atalhos/`.
2. Execute o comando:

   ```bash
   .venv/bin/python deploy_atalhos.py
   ```

3. O script testará a conectividade de cada máquina e distribuirá os atalhos na pasta `C:\Users\Public\Desktop` remoto.

### Rotina B: Limpeza e Sanitização (Arquivos/Diretórios)

Utilizada para apagar atalhos de sistemas antigos no desktop e remover diretórios obsoletos que ocupam espaço desnecessário no disco rígido.

1. Edite o arquivo unificado `limpeza.txt` conforme a necessidade.
2. Execute o comando:

   ```bash
   .venv/bin/python limpeza.py
   ```

3. O script detectará automaticamente o tipo de cada caminho e executará a remoção adequada dos arquivos e diretórios especificados.

### Rotina C: Limpeza de Pastas Temporárias de Usuários (Temp Profiles)

Utilizada para liberar espaço em disco eliminando os arquivos temporários armazenados na pasta `AppData\Local\Temp` de cada perfil de usuário Windows.

1. Execute o comando:

   ```bash
   .venv/bin/python limpar_temp.py
   ```

2. O script listará os perfis e limpará o conteúdo temporário de forma segura e paralela.

### Rotina D: Coleta de Inventário

Utilizada para auditorias de conformidade e levantamento de hardware/software de rede.

1. Execute o comando:

   ```bash
   .venv/bin/python inventario.py
   ```

2. O sistema conectará nas estações via WinRM e coletará: Hostname, IP ativo, Sistema Operacional, Espaço Livre em Disco e Usuário logado no console.
3. Se a porta WinRM estiver bloqueada em alguma estação, o script fará um *fallback* de rede básica para identificar se o host está ativo e qual é o seu IP correspondente.

---

## 5. Leitura de Logs e Relatórios

Toda ação executada pelo Orbis Deploy gera logs estruturados que garantem a rastreabilidade em caso de auditoria:

### Logs de Auditoria (`logs/`)

Salvos no formato padrão hospitalar de 5 linhas obrigatórias por ação:

```text
2026-06-12 12:15:30
HSJ1025DW
LIMPAR_TEMPORARIOS
OK
Limpos 412 arquivos temporários de perfis de usuários (erros/bloqueados: 23)
```

### Relatórios CSV (`relatorios/`)

Gerados após a conclusão de cada rotina utilizando o caractere `;` como delimitador.

* **Resumo:** `[processo]_resumo_[timestamp].csv` — Indica se a máquina foi concluída com status de `OK`, `OFFLINE` ou `ERRO`.
* **Detalhado:** `[processo]_detalhado_[timestamp].csv` — Informa detalhadamente o resultado de cada arquivo verificado/excluído (ex: `REMOVIDA`, `NAO_ENCONTRADA`, `FALHA`).
* **Consolidado de Inventário:** `inventario_geral_[timestamp].csv` — Consolida a tabela de inventário de todas as estações.

> [!TIP]
> **Como abrir no Excel sem desconfigurar colunas:**
>
> 1. Abra o Microsoft Excel.
> 2. Vá em **Dados** ➔ **De Texto/CSV**.
> 3. Selecione o relatório gerado.
> 4. Defina a origem do arquivo como **UTF-8** (para manter a acentuação correta) e o delimitador como **Ponto e Vírgula ( ; )**.
> 5. Clique em **Carregar**.

---

## 6. Mecanismos Automáticos de Segurança

Você não precisa configurar nada para estes recursos; eles funcionam de forma nativa e automática nos bastidores:

* **Pre-flight Check (Proteção contra Lockout no AD):** O script nunca dispara threads em lote se as credenciais fornecidas estiverem incorretas. Ele realiza um login teste em uma máquina online primeiro. Se falhar por erro de senha inválida, a execução é abortada no ato antes que a sua conta de rede seja bloqueada no domínio.
* **Cache Estático de DNS:** O script resolve o IP da máquina na primeira interação e armazena em memória. Nas consultas seguintes dentro do loop, ele conecta diretamente pelo IP resolvido. Isso reduz a carga no resolvedor de nomes DNS da rede do hospital em até 95%, evitando quedas de rede local durante a automação.
* **Resiliência de Rede:** Máquinas desligadas ou desconectadas são filtradas pelo Ping inicial e marcadas como `OFFLINE` em menos de 1 segundo, sem segurar threads ou travar a fila.

---

## 7. Resolução de Problemas Comuns (Troubleshooting)

| Sintoma | Causa Comum | Ação Corretiva |
| :--- | :--- | :--- |
| **`[ERRO OPERACIONAL CRÍTICO] As credenciais informadas foram RECUSADAS pelo domínio!`** | A senha foi digitada incorretamente ou a conta de serviço AD expirou. | Redigite a senha com atenção ou solicite a verificação do status da conta no painel do Active Directory. |
| **`[AVISO] Não foi possível validar as credenciais em nenhuma estação ativa.`** | Todas as máquinas testadas pelo Pre-flight Check estavam offline ou inalcançáveis no momento devido a problemas de rede local. | Verifique se as máquinas na lista estão ligadas. Se você tem certeza de que estão, e a credencial está correta, você pode digitar `s` para forçar o script a prosseguir. |
| **Computadores no relatório com status `OFFLINE`** | A máquina alvo está desligada, fora da rede ou o Firewall local do Windows está bloqueando pacotes ICMP (Ping). | Ligue o computador fisicamente ou certifique-se de que a estação está respondendo a pings na rede corporativa. |
| **Mensagem de erro `FALHA: [Errno -3] Temporary failure in name resolution`** | O servidor DNS do hospital falhou ao resolver o hostname da estação e o script não conseguiu obter o IP. | Verifique se o hostname está correto no arquivo `computadores.txt` ou se há instabilidade no servidor DNS local. |
| **Mensagem de erro `FALHA: Access Denied` ou `Unable to open remote file object`** | A conta informada não possui permissões administrativas locais de leitura/escrita no compartilhamento `C$` daquela estação. | Garanta que o usuário informado pertença ao grupo local de *Administradores* da máquina afetada. |
