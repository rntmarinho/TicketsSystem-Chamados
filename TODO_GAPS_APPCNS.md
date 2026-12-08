# To-do — gaps entre APPCNS (João) e TicketsSystem

> Levantado em 28/09/2026 comparando o código-fonte dos dois sistemas por inteiro.
> Objetivo: portar pro TicketsSystem o que faz sentido, aos poucos. Marcar `[x]` quando implementado + linkar o commit/PR.
> Itens fora daqui (Chat/Presença/Ligações, Jitsi, DDA, Conciliação Bancária) foram checados e **não são gap** — ver seção final.

## 1. Financeiro / OC (maior bloco)

- [ ] Espelho de aprovação de OC por alçada multinível (equivalente a `AprovacaoSenior`): fornecedor, valor, CCU/rateio, níveis exigidos x aprovados, aprovadores pendentes, próximo aprovador resolvido pro usuário do sistema
  - [x] Pré-requisito — cadastro mestre de aprovadores por nível/CCU (`finance_aprovadores_nivel`, espelho de `E068CNA` sozinha — já tem CODEMP+ROTNAP+CODNAP+CODUSU+CODCCU, não precisou join com NAP/UNA) — commit [`d454906`](https://github.com/rntmarinho/TicketsSystem/commit/d454906). Workflows n8n de sync criados e ativos 28/09/2026: `Consominas - Financeiro - Sync Usuarios Senior` (`0p6MNVPkJEPyER9S`, 06:00, E099USU) e `Consominas - Financeiro - Sync Aprovadores Nivel OC (Senior)` (`INt5v19mgK4b7545`, 06:05, `E068CNA WHERE ROTNAP=12 AND SITCNA='A'`) — dado real já populado (145 usuários, 332 vínculos CCU×nível, 47 sem e-mail no Senior). Falta só a resolução de "próximo aprovador" por OC específica cruzando isso com o rateio da OC (ver [[senior-e614usu-historico-aprovacao-oc]])
- [x] Histórico auditável de mudança de situação da OC (quem aprovou, quando) — timeline tipo `AprovacaoSeniorEvento`. `GET /financeiro/conferencia-oc/<numero_oc>/historico`, busca ao vivo no Senior (`E614USU`), commit [`26b8e7b`](https://github.com/rntmarinho/TicketsSystem/commit/26b8e7b), deploy 28/09/2026 — testado com dado real (OC 15282, 3 eventos de rateio). Bônus: corrigido nesse deploy o wiring das credenciais `SENIOR_WS_SAPIENS_*` no `docker-compose.yml` de produção, que nunca tinha sido passado ao container — a Conferência de OC (feature preexistente) estava quebrada em produção até agora
- [x] Conferência de OC: coluna **Condição de pagamento** (`E420OCP.CODCPG`, descrição em `E075CPG`) e **filtro por coluna** na lista — texto (casa por trecho, sem acento), lista com os valores que existem na aba, ou valor mínimo; combináveis, com "Limpar filtros" e contador "X de Y". A busca do topo passou a varrer todas as colunas. Pedido do Financeiro, 01/10/2026. ⚠️ `CODCPG` **não foi validado contra o tenant** (sem Senior no ambiente local): entra como campo *opcional* — se o `SELECT` com ele falhar, a consulta se repete sem a coluna, a tela continua de pé e o aviso sai no log; nome ajustável por `SENIOR_OCP_COL_CONDICAO_PAGAMENTO` / `SENIOR_CONDICAO_PAGAMENTO_TABELA`. **Confirmar na primeira execução com o Senior ligado.** Testado com o Senior simulado (14 checagens, incluindo o tenant sem a coluna)
- [x] Correção de contraste das telas `.gestao-container` (Financeiro/Gestão/RH/Almoxarifado): o `index.css` herdou do template do Vite um bloco `prefers-color-scheme: dark` que, com o Windows no modo escuro, deixava o cabeçalho da tabela invisível (texto claro sobre card branco) e a linha par quase preta sobre texto escuro. A paleta clara passou a ser fixada no escopo das telas, como o módulo TMS já fazia. A zebra também virou cinza de verdade — era `var(--bg)`, que no modo claro é branco, então a listra nunca apareceu
- [ ] Tela "Minhas Aprovações" — OCs roteadas pro usuário logado pela alçada dele
- [x] Programação de Pagamento — espelho completo de `E501TCP` (não só lookup pontual): model `FinanceTituloPagar`, `GET /finance/titulos-pagar/` (lista + totais) e `POST /sync` (token, full+incremental). Porta fiel de `mapeamentoTitulos.ts` do APPCNS. Testado com dado real (título 007909). Commit [`19b8be7`](https://github.com/rntmarinho/TicketsSystem/commit/19b8be7), 30/09/2026. **Falta**: tela de listagem (só backend por enquanto) e o motor de vínculo OC↔Título (`vinculoOcTitulo.ts` no APPCNS, não portado — cada título ainda não aponta pra OC de origem automaticamente)
- [ ] Custo por Plano de Contas com drill-down até o título/OC individual (`CustoContaFinanceira`/`CustoFinanceiroDetalhe`)
- [ ] Histórico de CCU por colaborador (ledger mês a mês — evita distorção de margem quando pessoa muda de contrato)
- [x] De-para Usuários Senior: mapear código numérico do Senior → conta no sistema (`finance_senior_usuarios`, espelho de E099USU) — commit [`d454906`](https://github.com/rntmarinho/TicketsSystem/commit/d454906). Workflow n8n de sync ativo (ver item acima), 145 usuários sincronizados 28/09/2026
- [ ] Botão "Atualizar agora" pra sincronizar sob demanda (sem esperar o cron do n8n)

## 2. Pagamentos Itaú — CNAB240/SISPAG

- [x] Modelo de dados: conta bancária da empresa, lote de remessa, item de remessa (com "seu número" único), arquivo de retorno — `pagitau_contas_bancarias`/`pagitau_remessas`/`pagitau_remessa_itens`/`pagitau_retornos`
- [x] Geração de arquivo de remessa (.rem) — Segmento A (crédito/TED) e Segmento J (boleto + J-52 obrigatório)
- [x] Leitura de arquivo de retorno (.ret) — casar por "seu número", atualizar status
- [x] Decodificação/validação de código de barras e linha digitável de boleto (com dígitos verificadores)
- [x] Backend das rotas (contas CRUD, gerar/listar/baixar remessa, processar retorno) — mesmos papéis do APPCNS (leitura ADMIN/DIRETOR/GESTOR_PROJETO/APROVADOR, escrita só ADMIN/DIRETOR)

  Porta fiel do módulo CNAB240 do APPCNS (`backend/pagamentos_itau/`), auto-teste em `cnab240/test_cnab240.py` (roda `python -m pagamentos_itau.cnab240.test_cnab240`), testado de ponta a ponta contra o Postgres real de produção (gerou arquivo, todas as linhas com 240 posições, limpou os dados de teste depois). Commit [`3997e67`](https://github.com/rntmarinho/TicketsSystem/commit/3997e67), 30/09/2026.

- [x] **Tela** `/financeiro/pagamentos-itau`: lista remessas (status/valores/download/upload de retorno), modal "Nova Remessa" (preenche a partir de título em aberto ou manual, Segmento A/J), cadastro de conta bancária. Leitura ADMIN/DIRETOR/GESTOR_PROJETO/APROVADOR, escrita (gerar remessa/processar retorno/nova conta) só ADMIN/DIRETOR. Tela `/financeiro/programacao-pagamento` também criada (lista títulos aberto/pago + totais). Commit [`42d3d0f`](https://github.com/rntmarinho/TicketsSystem/commit/42d3d0f), 30/09/2026. **Build ok, sem erro de console, mas não clicado por um humano ainda** (sem login de produção nesta sessão)
- [x] Forma de pagamento PIX Transferência (45) exposta na tela + preenchimento automático da chave PIX do título (já vinha do Senior, só não era usado na UI) — commit [`e70a950`](https://github.com/rntmarinho/TicketsSystem/commit/e70a950), 30/09/2026. Confirmado com o código-fonte atualizado do APPCNS (`git pull`, não só a VPS — ela roda imagem pré-buildada, sem source): a forma "45" já existia em `constantes.ts`/`.py` dos dois sistemas mas nunca foi ligada na tela. PIX via chave (Segmento B) continua fora de escopo dos dois sistemas — o próprio `docs/integracao-itau.md` do APPCNS confirma que não foi implementado; forma 45 usa banco/agência/conta/DAC igual TED, a chave só aparece como informativo
- [x] Sincronizar dados bancários do favorecido direto do Senior (conta/agência/CPF-CNPJ/PIX) — workflow n8n `Consominas - Financeiro - Sync Titulos a Pagar (Senior)` (id `jZcmCTcbzdIcohEo`, diário 06:10, escopo **só títulos em aberto** `SITTIT='AB'` — decisão consciente: histórico de pagos são 17.521 registros, ~7x mais que os 2.412 abertos, e não servem pra gerar pagamento; ver memória se quiser sincronizar histórico depois). Populado manualmente 30/09/2026 (sem esperar o cron): **2.412 títulos**, 147 com conta bancária (6,1%), 81 com PIX (3,4%), 0 com código de barras — bate com o achado histórico do APPCNS. Workflow real (agendado) ainda não passou pelo cron de verdade, só a mesma lógica rodada manualmente uma vez

## 3. Calendário / Agenda (módulo inteiro ausente)

- [ ] Eventos de calendário vinculados a projeto/tarefa, com tipo (reunião/compromisso/entrega/prazo)
- [ ] Convidados externos via link público com token, sem precisar de login
- [ ] Convite por e-mail com anexo `.ics` (REQUEST/CANCEL) via SMTP
- [ ] Sincronização com Outlook/Microsoft 365 (OAuth Azure AD multi-tenant, delta sync)

## 4. RH

- [ ] PDI — Plano de Desenvolvimento Individual: itens por pessoa, prazo/status, regra de quem gerencia PDI de quem (liderados diretos, coordenador vê núcleo, gerente/diretor vê núcleo)
- [ ] Offboarding automatizado: endpoint de desligamento com anonimização de dados (relevante pra LGPD)

## 5. Verificar antes de priorizar (pode já existir/ser desnecessário)

- [ ] Scorecard/Indicadores: existe como model nos dois sistemas; no APPCNS está órfão (sem rota/tela). Confirmar se no TicketsSystem está de fato implementado ou é só schema herdado sem uso
- [ ] Validação de upload (bloqueio de extensão executável tipo .exe/.bat/.ps1 + sanitização de nome + UUID): confirmar se já se aplica a todos os pontos de upload do TicketsSystem (chamados, projetos, RH, patrimônio) e não só a alguns

## Não é gap — decisão de produto já tomada, não reimplementar sem pedir

- Chat interno / Presença / Chamadas (Jitsi): existiu no TicketsSystem (Fase 3) e foi **removido deliberadamente** em 09/09/2026 (migration `0011_remove_chat_module`)
- DDA (boletos) e Conciliação Bancária automática: no próprio APPCNS ainda são só schema, não implementados — não copiar código que não existe
- ~~GED externo pra dossiê de OC~~ — **resolvido diferente do previsto** (29-30/09/2026): em vez de duplicar o pipeline de PDF, o TicketSystem lê o dossiê que o APPCNS já gera (acesso cross-VPS restrito, ver [[ticketsystem-conferencia-oc-detalhe-dossie-appcns]]). Modal de detalhe da OC **completo**: fornecedor, criado por, título/NF, descrição real (`E501TCP.OBSTCP`), pagamento, mapa de cotação real (`E410COT`, liga por `NUMOCP`), histórico, PDF — commits `97bde31`/`ed85b03`/`fbeaad0`/`4027e31`, 29-30/09/2026. Nenhum campo do modal ficou sem fonte confirmada
