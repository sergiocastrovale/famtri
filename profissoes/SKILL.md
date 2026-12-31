---
name: profissoes
description: Research and document the occupation/profession of every person already in tree.json (what they did for a living, when, where, and according to which record). Use for "profissões", "ofícios", "occupations", "profession", "what did they do", "onde trabalhava", "empregado", "lavrador", "vendeiro", "jornal", "censo", "recenseamento", or when enriching existing people with occupational evidence.
---

# Profissões / Ofícios

Skill para investigar e documentar a **profissão de cada pessoa que já existe em `tree.json`**, sem
inventar e sem duplicar o trabalho da skill `family-tree`. O resultado entra no próprio `tree.json`
(evidência no documento + resumo no cartão da pessoa) e num registo de trabalho `PROFISSOES.md`.

Os comandos supõem as duas pastas de skills lado a lado na raiz do projeto; se estiverem noutro sítio
(`.claude/skills/`, `.opencode/skills/`), ajustar o caminho.

## Regras obrigatórias
1. **Cada profissão tem fonte.** Uma profissão só é registada se estiver escrita num documento
   (imagem/crop + transcrição) ou numa fonte impressa identificada. Memória de família só entra
   marcada como `family`.
2. **Nunca deduzir profissão pelo apelido, pela terra ou pela idade.** «Filho de lavradores» não
   faz do filho lavrador; «natural de X» não faz de ninguém agricultor; «dona de casa» é o
   que está escrito, não uma inferência.
3. **Distinguir o que o documento diz do que se conclui.** Ex.: «empregado industrial» é `ok`;
   «provavelmente operário têxtil porque trabalhava na Rua das Hortas» é `prov` e leva
   `Dedução:` no texto.
4. **Não confundir cargos/relações com profissão.** `padrinho`, `testemunha`, `declarante`,
   `outorgante`, `herdeiro`, `proprietário` (quando é só qualificação jurídica de um bem) não são
   profissões. `proprietário`/`lavrador` só contam quando descrevem o modo de vida na certidão,
   escritura, censo ou jornal.
5. **Pessoas vivas:** pesquisar só adultos e só com autorização do dono da árvore; nunca crianças. Nunca guardar
   moradas, telefones, documentos de identificação, saúde ou dinheiro. O que a família conta fica marcado `family`.
6. **Privacidade e localidade:** ficheiros locais; nunca enviar `tree.json` nem imagens para
   serviços públicos/terceiros.
7. **Não normalizar a transcrição.** Manter «empregado industrial», «jornaleiro», «vendeiro»,
   «dona de casa», «mulher de casa», «lavrador», «operario», etc. como estão no assento. A
   modernização só pode aparecer no resumo em linguagem clara.
8. **Uma profissão pode mudar ao longo da vida.** Guardar sempre a data (ou intervalo) e o local
   de cada evidência; não colapsar «jornaleiro em 1912» e «proprietário em 1961» numa só etiqueta.

9. **O mínimo, sempre.** Mesmo sem uma ronda dedicada, cada ofício que apareça num registo lido entra na `note` da
   pessoa, com o ano («Escriturário em 1874.»). A tabela `PROFISSOES.md` só é precisa numa ronda dedicada.

## Fluxo de trabalho

### 1. Inventário automático
Correr o auditor incluído (lê `tree.json`, não altera nada):

```bash
python3 -I profissoes/scripts/occupation_audit.py tree.json
python3 -I profissoes/scripts/occupation_audit.py tree.json --missing
python3 -I profissoes/scripts/occupation_audit.py tree.json --person <id-da-pessoa>
python3 -I profissoes/scripts/occupation_audit.py tree.json --json profissoes.json
```

O auditor procura termos de profissão em:
- `people[id].note`, `people[id].src`;
- `docs[docKey].lines`, `.margin`, `.plain`, mas **só** para documentos citados por essa pessoa
  em `people[id].docs`.

Ele mostra o que já está documentado, o que falta e sugere que tipo de registo procurar.
**Não aceitar o resultado do auditor como prova**: é só um mapa de pontos de partida.

### 2. Triagem por pessoa
Para cada pessoa existente, anotar em `PROFISSOES.md`:

| id | nome | anos | locais | profissão já documentada | fonte | falta confirmar? |
|----|------|------|--------|--------------------------|--------|------------------|

Prioridade:
1. **Antepassados com registos civis/paroquiais online** (nascimentos, casamentos, óbitos,
   batismos de filhos) — é onde a profissão aparece quase sempre.
2. **Pessoas com escrituras notariais** (outorgantes, compradores, vendedores, credores,
   devedores, inquilinos, lavradores, proprietários, comerciantes).
3. **Cartas, jornais, obituários, passaportes, listas de emigrantes, censos/recenseamentos,
   registos militares e processos judiciais** — bons para séculos XIX–XX.
4. **Pessoas recentes/vivas**: só o que a família souber; perguntar ao utilizador, não procurar.

### 3. Onde procurar (fontes primeiro)
Ver `profissoes/references/sources.md` e a skill `family-tree` (`references/research.md`).
Resumo:
- **AMAP / Archeevo** (`archeevo_search.py`): o `ScopeContent` dos registos civis de Guimarães
  traz muitas vezes `Profissão:` do pai, da mãe e do registado; os batismos paroquiais dizem
  «empregado industrial», «operária», «dona de casa», «lavrador», etc.; os verbetes notariais
  dizem «proprietário», «negociante», «lavrador», «operário».
- **Digitarq** (`digitarq_book.py` / `digitarq_search_index.py`): registos civis (1911–1924) e
  paroquiais digitalizados. A profissão está logo a seguir ao nome, na linha dos pais ou na
  identificação dos cônjuges/testemunhas.
- **ADB / Archeevo** (`archeevo_search.py --base adb`): paróquias de Braga/Famalicão, passaportes
  (profissão e destino), processos judiciais, notariais.
- **Tombo.pt** (`https://tombo.pt/f/<codigo>`): **começar aqui**; diz que livros existem, em que arquivo e com que id.
- **Âmbito:** a linha direta. Os irmãos dos antepassados também estão no `tree.json`; investigar o ofício deles só se
  for pedido (se um registo já lido o disser, anotar).
- **Hemeroteca / Arquivo.pt / Google News RSS**: anúncios, obituários, notícias profissionais;
  usar só para pessoas já falecidas e com fonte capturada.

### 4. Pesquisa no catálogo (sem imagem)
```bash
# AMAP (Guimarães) — exemplo com nomes fictícios
python3 -I family-tree/scripts/archeevo_search.py "José Teixeira Valente" --base amap --pages 3
# ADB (Braga / Famalicão)
python3 -I family-tree/scripts/archeevo_search.py "Gomes Lousã" --base adb --pages 2
```
Pesquisar **variantes**: com/sem acentos, `Valente`/`Valentes`, `Freytas`/`Freitas`,
`Silva`/`da Silva`, `Santos`/`dos Santos`, e combinações com termos de ofício:
`empregado industrial`, `empregado comercial`, `operário`, `jornaleiro`, `lavrador`,
`vendeiro`, `negociante`, `proprietário`, `dona de casa`, `doméstica`, `tecelão`, `pedreiro`,
`carpinteiro`, `sapateiro`, `ferreiro`, `costureira`, `caixeiro`, `motorista`, `funcionário`.
Guardar os IDs e referências dos hits; **abrir sempre a imagem** antes de publicar.

### 5. Pesquisa em livro digitalizado
1. Localizar o livro certo no tombo.pt ou no catálogo (datas e tipo de acto).
2. Descarregar só os intervalos necessários:
   ```bash
   python3 -I family-tree/scripts/digitarq_book.py <doc-id> books/<livro> --start 1 --end 60 --delay 0.6
   ```
3. Se houver índice, usá-lo; se não, usar folhas de contacto e ler entrada a entrada.
   Em livros grandes, dividir por intervalos de imagens entre subagentes com o brief exacto
   (nomes-alvo, variantes, janela de datas, formato do relatório) e **verificar cada hit**.
4. Na imagem, copiar a linha exacta onde está o ofício, com data, local e referência de livro/folha/
   número. Se uma letra for duvidosa, escrever `[?]`.

### 6. Registar no `tree.json`
Para cada evidência nova:
1. Guardar a **página inteira** em `docs/<livro>/` e em `images/<doc-key>.jpg` (regra 11 da skill `family-tree`); o visualizador faz zoom.
   Se o registo já é um documento da árvore, não criar outro: acrescentar o ofício ao que existe.
2. Acrescentar `docs[<doc-key>]` com `title`, `when`, `type` (`b|c|o|x`), `ref`, `url`,
   `lines` (transcrição, com `[[Nome|papel]]`), `plain` (resumo em linguagem clara, incluindo o
   ofício e a data) — e `margin` se existir.
3. Acrescentar em `people[<id>].docs` a linha
   `["<YYYY-MM-DD>", "<título>", "<texto curto com o ofício>", "<doc-key>"]`.
4. Actualizar `people[<id>].note` com uma frase do tipo
   «<strong>Profissão:</strong> empregado industrial (1908, <freguesia>, <concelho>) — ver documento.»
   Não apagar a nota existente.
5. Actualizar `src` só se a nova fonte for a principal.
6. Se o ofício for uma história interessante (mudança de vida, emigração, negócio, carta), criar logo a
   história, pela regra 15 da skill `family-tree`: só sobre pessoas da árvore, com `person`, `doc` e o nome
   da pessoa marcado `[[assim]]` no `text`.
7. Se a profissão for só inferida, usar `status: "prov"` e escrever `Dedução: ...` no `note` ou
   `plain`; nunca `ok`.

Exemplo de entrada (fictício):
```json
{
  "title": "Batismo de Maria (1908) — profissão do pai",
  "when": "22 de fevereiro de 1908",
  "type": "b",
  "ref": "Arquivo de Exemplo · Paróquia da Lousã · Batismos 1908, fl. 57, n.º 16 (fictício)",
  "url": "",
  "lines": [
    "… filha legitima de [[José Valente|pai]], empregado industrial, …"
  ],
  "plain": "O assento diz que José Valente era <strong>empregado industrial</strong> em 1908."
}
```

### 7. Registo de trabalho
Manter `PROFISSOES.md` na raiz com:
- tabela por pessoa (id, nome, profissão, data, local, fonte, doc-key, grau);
- lista de «sem profissão conhecida» e o próximo registo a procurar;
- lista de hits ambíguos que precisam de confirmação da família.
O auditor pode gerar a base da tabela:
```bash
python3 -I profissoes/scripts/occupation_audit.py tree.json --json profissoes.json
```
(reescrever o relatório legível a partir do JSON ou directamente no `PROFISSOES.md`).

### 8. Construir e verificar
```bash
cd site && npm run build
```
Verificar que:
- nenhum docKey ou id ficou inválido;
- as imagens novas existem em `images/` e abrem no visualizador;
- o cartão da pessoa mostra a profissão na nota e nos documentos;
- não há overflow horizontal nem erros de consola;
- o relatório final lista: o que foi confirmado, o que é provável, o que continua em aberto e
  que perguntas fazer à família.

## Vocabulário útil (para pesquisa e leitura)
- **Séculos XIX–XX (Minho/Douro):** lavrador/a, jornaleiro/a, agricultor/a, caseiro/a,
  proprietário/a, vendeiro/a, negociante, comerciante, caixeiro/a, almocreve, empregado/a
  industrial, empregado/a comercial, operário/a, fábrica, tecelão/tecelã, fiadeiro/a,
  costureiro/a, alfaiate, sapateiro/a, carpinteiro/a, marceneiro/a, pedreiro/a, canteiro/a,
  ferreiro/a, serralheiro/a, latoeiro/a, funileiro/a, moleiro/a, padeiro/a, carniceiro/a,
  barbeiro/a, pescador/a, marinheiro, estudante, professor/a, médico/a, advogado/a, padre,
  abade, cónego, escrivão, notário, farmacêutico/a, enfermeiro/a, carteiro/a, funcionário/a
  público/a, guarda, soldado, militar, motorista, mecânico/a, electricista, pintor/a,
  lavadeira, cozinheiro/a, criado/a, criada de servir, dona de casa, mulher de casa,
  doméstica, «trabalhador/a», «filho/a de família» (não é profissão).
- **Séculos XVI–XVIII:** lavrador, caseiro, foreiro, rendeiro, mercador, tendeiro, boticário,
  ferrador, sapateiro, alfaiate, pedreiro, carpinteiro, serralheiro, ferreiro, moleiro,
  pescador, marinheiro, clérigo, padre, licenciado, bacharel, escrivão, meirinho, juiz,
  vereador, procurador, almoxarife, «homem de negócio».
- **Armadilhas:** `proprietário` num documento antigo pode ser só quem possui uma leira;
  `lavrador` pode significar «morador no campo»; `empregado` sem adjectivo é vago; `donde é
  natural` não é profissão; `padrinho`/`testemunha` são papéis no acto.

## Critérios de qualidade
- Cada linha de `PROFISSOES.md` tem fonte verificável (doc-key ou referência de arquivo).
- Nenhuma profissão atribuída a uma pessoa sem documento que a nomeie.
- Onde há dúvida, escrever «provável» e explicar a inferência; onde não há nada, escrever
  «sem profissão conhecida» e indicar o próximo livro/arquivo a consultar.
- O trabalho é incremental: começar pelas pessoas com mais documentos e ir descendo a árvore,
  sem estragar os documentos e histórias já existentes.
