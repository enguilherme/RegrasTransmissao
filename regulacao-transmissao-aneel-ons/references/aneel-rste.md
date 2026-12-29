# ANEEL — Regras dos Serviços de Transmissão de Energia Elétrica (RSTE)

Fonte oficial: https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm?ref_type=heads
Página de vigência: https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/regras-de-transmissao (marca qual PDF de cada módulo é o vigente; o repositório não diz isso)
Instantâneo levantado em **20/12/2026** (a página de vigência mostrava "Modificado em 17/09/2026").

A estrutura das Regras foi aprovada pela **REN ANEEL nº 905/2020** e tem 6 módulos. Os PDFs ficam no repositório oficial da ANEEL (`procreg/regtransm`, uma pasta por módulo, com todas as revisões); a página de vigência marca como "Versão vigente" exatamente um PDF por módulo:

| Módulo | Nome | Revisão vigente | Instrumento | Vigente desde | PDF vigente | Todas as versões |
|---|---|---|---|---|---|---|
| 1 | Glossário | rev08 | REN nº 1.162/2026 | 24/06/2026 | [mod01_glossario_rev08.pdf](https://git.aneel.gov.br/publico/centralconteudo/-/raw/main/procreg/regtransm/modulo01/mod01_glossario_rev08.pdf) | [pasta](https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm/modulo01) |
| 2 | Classificação das Instalações | rev01 | REN nº 1.162/2026 | 24/06/2026 | [mod02_classificacao_instalacoes_rev01.pdf](https://git.aneel.gov.br/publico/centralconteudo/-/raw/main/procreg/regtransm/modulo02/mod02_classificacao_instalacoes_rev01.pdf) | [pasta](https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm/modulo02) |
| 3 | Instalações e Equipamentos | rev05 | REN nº 1.162/2026 | 24/06/2026 | [mod03_instalacoes_equipamentos_rev05.pdf](https://git.aneel.gov.br/publico/centralconteudo/-/raw/main/procreg/regtransm/modulo03/mod03_instalacoes_equipamentos_rev05.pdf) | [pasta](https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm/modulo03) |
| 4 | Prestação dos Serviços | rev02 | REN nº 1.137/2025 | 30/10/2025 | [mod04_prestacao_servicos_rev02.pdf](https://git.aneel.gov.br/publico/centralconteudo/-/raw/main/procreg/regtransm/modulo04/mod04_prestacao_servicos_rev02.pdf) | [pasta](https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm/modulo04) |
| 5 | Acesso ao Sistema | rev05 | REN nº 1.162/2026 | 24/06/2026 | [mod05_acesso_sistema_rev05.pdf](https://git.aneel.gov.br/publico/centralconteudo/-/raw/main/procreg/regtransm/modulo05/mod05_acesso_sistema_rev05.pdf) | [pasta](https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm/modulo05) |
| 6 | Coordenação e Controle da Operação | rev01 | REN nº 1.137/2025 | 30/10/2025 | [mod06_coordenacao_controle_operacao_rev01.pdf](https://git.aneel.gov.br/publico/centralconteudo/-/raw/main/procreg/regtransm/modulo06/mod06_coordenacao_controle_operacao_rev01.pdf) | [pasta](https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm/modulo06) |

Instrumento e data de vigência conferidos nos PDFs em **21/12/2026** (quadro de revisões de cada módulo).

## Seções de cada módulo (conferidas nos PDFs em 29/12/2026)

Itens, prazos e tabelas de cada seção: **`rste-itens.md`**. Este é um guia de navegação, não substitui o texto: confirme sempre o item no PDF vigente antes de citar, porque as revisões mudam numeração e conteúdo.

- **Módulo 1 – Glossário**: Seção 1.0 Introdução; Seção 1.1 Glossário de termos técnicos das Regras de Transmissão (função de transmissão, pagamento base, desligamento programado, outros desligamentos, intervenção de urgência, período noturno, padrão de frequência, reforço, melhoria etc.).
- **Módulo 2 – Classificação das Instalações**: Seção 2.0 Introdução; Seção 2.1 Classificação das instalações (Rede Básica, DIT, ICG, interligações internacionais e demais instalações de transmissão). O item 3.1 da Seção 2.0 da rev01 grafa as seções como "3.0" e "3.1"; o cabeçalho das páginas usa 2.0 e 2.1.
- **Módulo 3 – Instalações e Equipamentos de Transmissão**: Seção 3.0 Introdução; Seção 3.1 Novos equipamentos e instalações de transmissão (planejamento — PAR/PMI —, reforços e melhorias, conexão de acessantes, compartilhamento de instalações, ressarcimentos); Seção 3.2 Critérios de entrada em operação (operação em teste, com pendências, liberação de receita, operação comercial).
- **Módulo 4 – Prestação dos Serviços**: Seção 4.0 Introdução; Seção 4.1 Capacidade operativa (capacidade de LT e transformadores, fatores limitantes, condições de emergência, anexos); Seção 4.2 Requisitos mínimos de manutenção (plano de manutenção, manutenção baseada na condição ou na confiabilidade, periodicidades por equipamento); **Seção 4.3 Qualidade** (PVA, PVI, PVRO, PVC, limites, isenções, critérios especiais, liquidação e Anexo I com Ko, Kp e padrão de frequência — resumo em `rste-parcela-variavel.md`); Seção 4.4 Planos de contingência (incluída na rev02).
- **Módulo 5 – Acesso ao Sistema**: Seção 5.0 Introdução; Seção 5.1 Acesso de centrais geradoras e SAE autônomos; Seção 5.2 Acesso de consumidores; Seção 5.3 Acesso de importador e/ou exportador de energia; Seção 5.4 Acesso de distribuidoras. Cada seção trata de condições gerais de acesso, conexão às instalações de transmissão, contratação de uso (CUST, CCT, MUST), instalações de uso exclusivo e desconexão/desativação.
- **Módulo 6 – Coordenação e Controle da Operação**: trata das **obrigações do ONS**, não dos procedimentos operativos da transmissora. Seção 6.0 Introdução; Seção 6.1 Operação do SIN (viabilidade técnica de acesso, estudos de reforços, comunicação com a comunidade em desligamentos forçados com interrupção de cargas); Seção 6.2 Administração de contratos e contabilização financeira (MUST, CUST/CCT, AVD/AVC, EUST/TUST); Seção 6.3 Requisitos e critérios (equipamentos de medição, regime de operação); Seção 6.4 Indicadores e dados requeridos (BDIT e dados para o monitoramento da regulação da transmissão).

Intervenções, programação de desligamentos, perturbações, supervisão e operação teleassistida são tratados nos **Procedimentos de Rede do ONS**; na RSTE, o efeito financeiro deles está no Módulo 4, Seção 4.3.

## Acesso ao texto

O repositório `git.aneel.gov.br` pode recusar WebFetch e navegadores na nuvem (proteção Cloudflare). Nessa ordem:
1. WebFetch no link "PDF vigente".
2. Navegador da pessoa (Claude in Chrome ou navegador integrado), se houver — normalmente passa.
3. Se nada funcionar, peça à pessoa que anexe o PDF do módulo (diga qual e dê o link acima). Não responda o conteúdo normativo de memória como se fosse o texto vigente.

Para saber se a ANEEL publicou nova revisão depois deste instantâneo, reabra a página de vigência (ou a pasta do módulo no repositório oficial) e compare o "rev" de cada módulo.
