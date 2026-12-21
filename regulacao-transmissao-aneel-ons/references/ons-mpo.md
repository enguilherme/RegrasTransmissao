# ONS — Manual de Procedimentos da Operação (MPO)

Fonte única: https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/mpo
Estrutura levantada em **20/12/2026**.

O MPO é o detalhamento operativo dos **submódulos 5.11 a 5.15** dos Procedimentos de Rede (a página Vigentes remete a ele). A manutenção do próprio MPO é regida pelo **SM 1.1** e pela Referência Técnica 7.1. Ele tem milhares de documentos, revisados com frequência (revisões de três dígitos, vigências semanais), por isso **não há lista de documentos nesta skill**: encontre o documento na hora, sempre na página-fonte.

## Abas da página
- **MPO** — árvore de documentos vigentes (abaixo), com filtro "Centros e Agentes" e campo Buscar.
- **Mensagens Operativas** (`/mpo/mensagens-operativas`) — MOPs, que alteram ou cancelam itens de documentos do MPO entre revisões.
- **Documentos Programados** (`/mpo/documentos-programados`) — revisões já aprovadas com vigência futura.
- **Últimas Atualizações** (`/mpo/documentos-programados-ultimas-atualizacoes`).
- **Atualização de cadastro** — guia de cadastro do agente.

## Árvore (níveis 1 e 2)

**2. Cadastros de Informações Operacionais — SM 5.11**
2.1 Dados de Equipamentos · 2.2 Limites de Equipamentos · 2.3 Hidráulicas · 2.4 Gerais · 2.5 Redes do SIN · 2.6 Faixas para Controle de Tensão

**3. Instruções de Operação — SM 5.12**
3.1 Controle da Transmissão (3.1.1 Operação Normal → 3.1.1.1 Interligação entre Regiões, 3.1.1.2 Sudeste, 3.1.1.3 Nordeste, 3.1.1.4 Norte, 3.1.1.5 Sul, 3.1.1.6 Centro-Oeste; 3.1.2 Esquemas Especiais; 3.1.3 Preparação para Manobras) · 3.2 Controle da Geração · 3.3 Operação em Contingência · 3.4 Recomposição da Rede · 3.5 Gerenciamento da Carga · 3.6 Operação de Reservatórios · 3.7 Operação de Instalações · 3.9 Execução do PDO

**4. Rotinas Operacionais — SM 5.13**
4.1 Rotinas Gerais · 4.2 Rotinas Pré-Operação · 4.3 Rotinas Pós-Operação · 4.4 SSC e Telecom

**5. Ajustamentos Operativos — SM 5.14**
5.1 Sudeste · 5.2 Nordeste · 5.3 Norte · 5.4 Sul · 5.5 Centro-Oeste

**6. Regulamentos Internacionais — SM 5.15**
6.1 Argentina · 6.2 Uruguai · 6.3 Venezuela · 6.4 Paraguai

**7. Referências Técnicas**
7.1 Padronização e Manutenção do MPO · 7.2 Controle da Transmissão · 7.3 Controle da Geração · 7.4 Operação em Contingência · 7.5 Recomposição · 7.6 Gerenciamento da Carga · 7.7 Operação de Instalações · 7.8 Operação de Reservatórios · 7.9 Diagramas Operacionais · 7.10 Ajustamentos Operativos · 7.11 Cadastros de Informações Operacionais · 7.12 Supervisão e Controle · 7.13 Redes Funcionais do ONS

## Como cada documento aparece

Exemplo real (3.1.1.5 Sul):
```
IO-ON.S.5SU - Operação Normal da Área 525 kV da Região Sul
Alterado pelas MOPs: MOP/ONS 177-S/2026
MOPs Canceladas: MOP/ONS 390-S/2026
Revisão: 250 | Vigência: 02/12/2026          569 KB | PDF
```
- O código começa pela família (ex.: IO = Instrução de Operação; IO-ON = operação normal). A nomenclatura completa está na Referência Técnica 7.1 — leia-a se precisar decodificar um código.
- **"Alterado pelas MOPs"** significa que o texto vigente é o PDF **mais** as MOPs listadas. Uma resposta que ignore uma MOP ativa pode estar errada: abra a MOP na aba Mensagens Operativas.
- **"MOPs Canceladas"** são mensagens que deixaram de valer (normalmente incorporadas à revisão).

## Endereço dos PDFs

Padrão observado (funciona com WebFetch):
```
https://www.ons.org.br/MPO/Documento%20Normativo/<pasta nível 1>/<nível 2>/.../<CÓDIGO>_Rev.<NNN>.pdf
```
Ex.: `https://www.ons.org.br/MPO/Documento%20Normativo/3.%20Instru%C3%A7%C3%B5es%20de%20Opera%C3%A7%C3%A3o%20-%20SM%205.12/3.1.%20Controle%20da%20Transmiss%C3%A3o/3.1.1.%20Opera%C3%A7%C3%A3o%20Normal/3.1.1.5.%20Sul/IO-ON.S.5SU_Rev.250.pdf`

Como o número da revisão muda o tempo todo, **não monte o URL de cabeça**: descubra a revisão atual na árvore e só então baixe.

## Como achar um documento

1. A página só mostra conteúdo com JavaScript: WebFetch nela devolve um modelo vazio. Use um navegador (o da pessoa se houver; senão o navegador na nuvem).
2. Expanda a árvore pelo tema (ex.: limites de uma LT → 2.2; controle de tensão de uma área → 3.1.1.<região>; recomposição → 3.4; manobras → 3.1.3 ou 3.7; rotina de pós-operação/apuração → 4.3).
3. Filtrar por "Centros e Agentes" ajuda quando a pergunta é de um agente específico.
4. Leia código, título, revisão, vigência e MOPs; depois baixe o PDF com WebFetch, pedindo os itens específicos.
5. Se a pergunta for sobre algo que muda em data próxima, confira também Documentos Programados.
