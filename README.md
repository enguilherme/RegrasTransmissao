# regulacao-transmissao-aneel-ons

Skill do Claude que responde perguntas sobre a regulação da transmissão de energia elétrica no Brasil, usando **somente a versão vigente** de quatro acervos oficiais:

| Acervo | Fonte oficial |
|---|---|
| ANEEL — Regras dos Serviços de Transmissão (RSTE, REN 905/2020) | https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/regras-de-transmissao |
| ONS — Procedimentos de Rede vigentes | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/vigentes |
| ONS — Manual de Procedimentos da Operação (MPO) | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/mpo |
| ONS — Referências (casos de referência) | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/referencias |

> **Aviso importante.** Esta skill é uma ferramenta de apoio à consulta. Ela **não substitui a leitura das normas oficiais** nem constitui parecer jurídico ou regulatório. Antes de usar uma resposta para contestar apuração, programar intervenção, responder ao ONS ou à ANEEL, confira o texto no documento oficial vigente. Este projeto não tem vínculo com a ANEEL nem com o ONS.

## O que a skill faz

Quando você faz uma pergunta regulatória ou operativa, a skill segue um fluxo fixo:

1. **Classifica a pergunta** e escolhe os documentos pelo mapa de temas (por exemplo, Parcela Variável → RSTE Módulo 4 + Submódulo 6.7 + Submódulo 8.3).
2. **Confirma a vigência**: para os Procedimentos de Rede, o script `resolver_vigente.py` escolhe a revisão já vigente de cada tipo de documento (RS, OP, PR, CR, RQ, IN…), marca as revisões programadas e superadas e avisa quando o índice tem mais de 60 dias.
3. **Lê o texto vigente** no PDF oficial, em vez de responder de memória.
4. **Resolve conflitos pela hierarquia**: RSTE (ANEEL) > Procedimentos de Rede > MPO > Referências.
5. **Responde com citação verificável**: resposta direta, depois o fundamento com acervo, documento, tipo, revisão, data de vigência e item, com um trecho curto entre aspas e o link do PDF lido.

Ela se recusa a usar fontes fora desses quatro acervos. Se a resposta depender de outro documento (contrato de concessão, despacho, nota técnica, versão histórica), ela avisa e diz qual documento seria necessário.

## Conteúdo

```
regulacao-transmissao-aneel-ons/
├── SKILL.md                         # instruções da skill (fluxo, formato, limites)
├── references/
│   ├── aneel-rste.md                # índice dos 6 módulos da RSTE e revisões vigentes
│   ├── ons-procedimentos-de-rede.md # lista de submódulos e tipos (gerada a partir do TSV)
│   ├── pr_vigentes.tsv              # fonte única: submódulo, tipo, revisão, vigência e link
│   ├── ons-mpo.md                   # como navegar o MPO e as MOPs
│   ├── ons-referencias.md           # pacotes de referência dos SM 2.3 e 2.11
│   └── mapa-temas.md                # tema → documentos
├── scripts/
│   ├── resolver_vigente.py          # escolhe a revisão vigente por data
│   └── gerar_indice_md.py           # regera a lista do .md a partir do TSV
└── evals/                           # casos de teste da skill (não precisam ir no .zip)
tests/
└── test_indices.py                  # testes do script e da consistência dos índices
```

Os arquivos de referência contêm **apenas índices, metadados e links** para os documentos oficiais. O texto das normas não é redistribuído aqui: a skill lê os PDFs diretamente nos sites da ANEEL e do ONS.

## Como instalar

### No Claude (app ou web)

1. Baixe o arquivo `.zip` (ou `.skill`) da página de **Releases** deste repositório, ou compacte a pasta `regulacao-transmissao-aneel-ons/` em um `.zip` (a pasta `evals/` pode ficar de fora: `zip -r regulacao-transmissao-aneel-ons.zip regulacao-transmissao-aneel-ons -x '*/evals/*'`).
2. Nas configurações do Claude, abra a área de **Skills** e envie o arquivo.
3. Ative a skill. Ela entra em ação sozinha quando a pergunta tratar de transmissão, ANEEL ou ONS.

O recurso de skills precisa estar disponível no seu plano. Em contas de organização, o administrador pode precisar liberá-lo.

### No Claude Code

Copie a pasta da skill para um destes lugares:

```bash
# para todos os seus projetos
cp -r regulacao-transmissao-aneel-ons ~/.claude/skills/

# só para um projeto
cp -r regulacao-transmissao-aneel-ons /caminho/do/projeto/.claude/skills/
```

Abra uma nova sessão do Claude Code e faça a pergunta normalmente.

### Requisitos

- Acesso à internet com busca e leitura de páginas (WebFetch) habilitadas, porque a skill lê os PDFs vigentes na hora.
- Python 3 para o script `resolver_vigente.py` (só biblioteca padrão).
- As páginas do ONS montam o conteúdo com JavaScript e o repositório da ANEEL costuma bloquear acesso automatizado. Quando isso acontecer, a skill pede que você anexe o PDF do módulo.

## Exemplos de perguntas

- Qual o prazo para a transmissora contestar a apuração de indisponibilidade do ONS?
- Como é calculada a Parcela Variável por Indisponibilidade de uma função de transmissão?
- Um desligamento programado que excedeu o horário previsto vira desligamento forçado para fins de PV?
- O que o Submódulo 9.2 define como TDFFLT e como ele é calculado?
- Quais são as responsabilidades da transmissora na solicitação de intervenção ao ONS?
- Qual a revisão vigente do Submódulo 8.3 e o que mudou em relação à anterior?
- Onde estão os requisitos mínimos de proteção para linhas de transmissão?
- Esta instrução de operação do MPO tem alguma MOP ativa que a altere?

## Limites

- **Só a versão vigente.** A skill não responde sobre regras históricas. Para isso, consulte a página "Histórico" do ONS ou a pasta "Todas as versões" da ANEEL.
- **Índices com data.** Os índices são um retrato de **20/12/2026**. Depois de 60 dias, o script avisa e a skill volta às páginas oficiais para conferir a vigência antes de citar. Documentos do MPO são sempre conferidos na hora.
- **Só os quatro acervos.** Contratos de concessão, despachos, notas técnicas e outras resoluções ficam fora. Valores como a RAP de uma concessão não estão nos acervos.
- **Não lê o que não consegue abrir.** Se não conseguir abrir um PDF da ANEEL, a skill não cita o item e pede o arquivo.
- **Ambiguidades.** Quando o texto é ambíguo (por exemplo, "90 dias" sem dizer se úteis ou corridos), a skill aponta a dúvida em vez de presumir.
- **Não é parecer jurídico.** Em disputa formal (contestação de PV, impugnação, recurso à ANEEL), valide com o jurídico ou o regulatório da sua empresa.

## Como atualizar os índices

1. Abra a página de Procedimentos de Rede vigentes num navegador, expanda módulos e submódulos e registre, para cada documento: submódulo, tipo, revisão, vigência e link do botão "Baixar".
2. Atualize `references/pr_vigentes.tsv`, que é a única fonte de revisão, vigência e link, e a data na primeira linha dele (`# instantaneo: AAAA-MM-DD`). Se abrir o TSV numa planilha, preserve essa linha.
3. Rode `python3 regulacao-transmissao-aneel-ons/scripts/gerar_indice_md.py` para regerar a lista de `ons-procedimentos-de-rede.md`. Se surgir um módulo novo, acrescente o nome dele em `MODULOS` no script.
4. Atualize os outros arquivos de referência que mudaram e a linha "Instantâneo levantado em" no topo de cada um.
5. Rode os testes (abaixo) e registre a mudança no `CHANGELOG.md`.

## Testes

**Testes automáticos** (só Python, sem rede), a partir da raiz do repositório:

```bash
python3 -m unittest discover -s tests -v
```

Conferem o script (revisão vigente, programada e superada; busca; datas inválidas; aviso de índice velho) e a consistência dos índices (campos do TSV, lista do `.md` em dia com o TSV, submódulos citados no mapa de temas, exemplo do `SKILL.md`).

**Evals da skill** (`regulacao-transmissao-aneel-ons/evals/`): 12 perguntas reais, uma pasta por caso, com o resultado esperado (`case.yaml`) e critérios verificáveis (`graders/`). Cobrem as perguntas de exemplo acima e casos de borda: troca de revisão do glossário (SM 1.2), sigla RAP com dois sentidos, valor de RAP fora dos acervos e pergunta sobre regra histórica. Os critérios checam o processo e a citação (documento, tipo, revisão vigente, trecho literal, separação entre texto e interpretação), não o conteúdo das normas, que deve vir do PDF lido.

Com o Claude Code, rode a partir da pasta da skill:

```bash
cd regulacao-transmissao-aneel-ons
claude plugin eval . --allow-tools Bash,WebFetch
```

São execuções reais do modelo (cobradas) e precisam de acesso a `ons.org.br`. Alguns casos dependem da data: `glossario-transicao-revisao` e `revisao-vigente-8-3` supõem o índice de 20/12/2026; atualize-os junto com o índice.

Contribuições são bem-vindas por issue ou pull request, sempre com o link do documento oficial que justifica a mudança.

## Como publicar uma versão

O release é publicado automaticamente pela GitHub Action `.github/workflows/release.yml` quando uma tag `v*` chega ao GitHub.

1. Registre a versão no `CHANGELOG.md`, com o título no formato `## [1.2.0] - AAAA-MM-DD`, e mescle no `main`.
2. Crie e envie a tag a partir do `main`:

   ```bash
   git fetch origin main
   git tag v1.2.0 origin/main
   git push origin v1.2.0
   ```

   Pelo site também funciona: em **Releases**, **Draft a new release**, digite a tag nova com destino `main` e publique; a Action anexa o `.zip` e as notas.
3. A Action confere que a tag está no `main` e no `CHANGELOG.md`, roda os testes, gera `regulacao-transmissao-aneel-ons.zip` (sem `evals/`) e publica o release com a seção da versão no CHANGELOG. Uma tag com hífen (ex.: `v1.2.0-rc1`) sai como pré-lançamento.

Se algum passo falhar, o release não é publicado: veja o erro na aba **Actions**, corrija, apague a tag (`git push origin :v1.2.0`) e crie de novo.

## Licença

O código e os textos próprios deste repositório estão sob a licença MIT (veja `LICENSE`). A licença **não** se aplica às normas e documentos da ANEEL e do ONS, que pertencem aos seus titulares e devem ser consultados nas fontes oficiais.
