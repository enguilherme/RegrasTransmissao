# ANEEL — Procedimentos dos Programas de Eficiência Energética e de Pesquisa e Desenvolvimento (PROPEE e PROPDI)

Fonte única: https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/procedimentos-ee-ped
Instantâneo levantado em **21/12/2026** (a página mostrava "Modificado em 25/05/2026").

A página não lista módulos nem revisões. Ela traz apenas "as normas que aprovam os procedimentos", com dois links:

| Procedimento | Norma indicada na página | Link da página | Situação do link em 21/12/2026 |
|---|---|---|---|
| **PROPEE** — Procedimentos do Programa de Eficiência Energética | REN ANEEL nº 920, de 23/02/2021 | [Diário Oficial (in.gov.br)](https://www.in.gov.br/en/web/dou/-/resolucao-normativa-aneel-n-920-de-23-de-fevereiro-de-2021-*-306209537) | quebrado: redireciona para a página inicial da Imprensa Nacional |
| **PROPDI** — Procedimentos do Programa de Pesquisa, Desenvolvimento e Inovação | REN ANEEL nº 1.045/2022 | [leis.org](https://leis.org/aneel/lei/resolucao-normativa/2022/1045/resolucao-normativa-n-1045-2022-estabelece-os-procedimentos-do-programa-de-pesquisa-desenvolvimento-e-inovacao-propdi-do-setor-eletrico/?termo=1045%2F2022) | **fonte adotada para o PROPDI** (decisão do mantenedor em 21/12/2026); compilação de terceiros, com proteção Cloudflare que recusa acesso automatizado |

## Fonte do PROPDI

O texto do PROPDI que a skill usa é o da página do leis.org indicada pela própria ANEEL:
https://leis.org/aneel/lei/resolucao-normativa/2022/1045/resolucao-normativa-n-1045-2022-estabelece-os-procedimentos-do-programa-de-pesquisa-desenvolvimento-e-inovacao-propdi-do-setor-eletrico/?termo=1045%2F2022

Ela é tratada como parte do acervo, com três cuidados:
- **Cite a norma, com a fonte lida**: `ANEEL — PROPDI (REN nº 1.045/2022), <módulo/item ou art.>, texto lido em leis.org em dd/mm/aaaa`.
- **Alterações posteriores**: o leis.org é uma compilação; confira na página se ela aponta resolução que alterou a REN 1.045/2022 ou o PROPDI e diga se a versão lida é a original ou a compilada. Na dúvida, aponte-a em "Atenção".
- **Divergência com documento oficial**: se a pessoa trouxer o PDF oficial da ANEEL e ele divergir do leis.org, prevalece o oficial.

Páginas temáticas da ANEEL ligadas aos programas (sem os procedimentos no conteúdo estático, em 21/12/2026):
- Programa de Eficiência Energética (PEE): https://www.gov.br/aneel/pt-br/assuntos/programa-de-eficiencia-energetica
- Programa de Pesquisa, Desenvolvimento e Inovação: https://www.gov.br/aneel/pt-br/assuntos/programa-de-pesquisa-desenvolvimento-e-inovacao (a página cita manuais, plano estratégico e relatórios)

## O que a skill pode afirmar

- Que o PROPEE foi aprovado pela REN nº 920/2021 e o PROPDI pela REN nº 1.045/2022, segundo a página da ANEEL.
- Nada sobre a estrutura em módulos, os percentuais, as regras de projeto, de prestação de contas ou de avaliação **sem ler o texto** (PROPDI: na página do leis.org acima; PROPEE: no PDF): este índice ainda não traz o conteúdo dos procedimentos, e alterações posteriores às duas RENs não aparecem na página da ANEEL.
- O tratamento tarifário de P&D e EE está no **Proret, Submódulo 5.6** (`aneel-proret.md`).

## Acesso ao texto

PROPDI:
1. WebFetch na página do leis.org acima. Em 21/12/2026 o site respondia com o desafio anti-robô da Cloudflare ("Just a moment…") a acessos automatizados a partir da nuvem; não tente contornar.
2. Navegador da pessoa (Claude in Chrome ou navegador integrado), na mesma página.
3. Se nada funcionar, peça à pessoa que salve a página (PDF ou HTML) e anexe, ou que anexe o PDF oficial da REN nº 1.045/2022.

PROPEE:
1. Peça à pessoa o PDF do PROPEE (com o módulo de interesse) ou o texto da REN nº 920/2021 — como foi feito com a RSTE.
2. Navegador da pessoa: páginas temáticas acima, ou a busca de legislação da ANEEL pela REN.
3. Antes de citar, confira no próprio documento se há resolução posterior que o alterou e diga qual versão foi lida.
