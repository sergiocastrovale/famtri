# Fontes para profissões — onde procurar

Referência genérica da skill `profissoes`. As pistas específicas de cada projeto vivem no
`PROFISSOES.md` desse projeto (nunca neste ficheiro, que é partilhável).

## Scripts existentes (não duplicar)
- `../../family-tree/scripts/archeevo_search.py` — catálogo Archeevo (`--base amap`, `--base adb`, …).
- `../../family-tree/scripts/archeevo_book.py` — descarregar livro Archeevo por ID.
- `../../family-tree/scripts/digitarq_search_index.py` — descarregar índice/folhas de contacto do Digitarq.
- `../../family-tree/scripts/digitarq_book.py` — descarregar páginas de um livro Digitarq.
- `../../family-tree/scripts/build.py` — reconstruir o site (`npm run build` em `site/`).
- `../../family-tree/scripts/audit.py` — auditoria de rastreabilidade antes de cada build.

## Onde a profissão aparece, por tipo de fonte

| Fonte | O que costuma dizer | Onde procurar |
|---|---|---|
| Registo civil de nascimento (1911–1924) | Profissão do pai e da mãe; naturalidade; às vezes profissão do declarante | Arquivos municipais (Archeevo) e distritais (Digitarq) |
| Registo civil de casamento | Profissão dos noivos e dos pais | Idem (livros até ~1924 online; depois, certidão) |
| Registo civil de óbito | Profissão do falecido, cônjuge, pais | Arquivos municipais (alguns indexam óbito até ~1970), Digitarq |
| Batismo paroquial | «empregado industrial», «operária», «dona de casa», «lavrador», «jornaleiro» dos pais; padrinhos também | Arquivos diocesanos/distritais/municipais (livros até 1911) |
| Casamento paroquial | Profissão dos nubentes e por vezes dos pais | Livros paroquiais até 1911 |
| Escritura notarial / habilitação | «proprietário», «lavrador», «negociante», «operário», «empregado»; nomes de herdeiros | Cartórios notariais nos arquivos distritais/municipais |
| Carta / correspondência | Remetente, cargo, empresa, «vendeiro», «comprador de vinho» | Fundos de correspondência dos arquivos; imprensa |
| Passaporte / emigração | Profissão, idade, filiação, destino | Séries de passaportes dos arquivos distritais; listas de passageiros |
| Jornal / obituário | Profissão, cargo, homenagem, associação | Hemerotecas digitais, Arquivo.pt, Google News RSS, bibliotecas públicas |
| Censos / recenseamentos | Profissão, idade, morada | Arquivos municipais / distritais (poucos online) |
| Processos judiciais | Profissão dos réus, autores, testemunhas | Séries judiciais (`JUD`) dos arquivos |

## Vocabulário de pesquisa no catálogo
`empregado industrial`, `empregado comercial`, `operário`, `operaria`, `jornaleiro`, `lavrador`,
`lavradora`, `vendeiro`, `negociante`, `comerciante`, `proprietário`, `dona de casa`, `doméstica`,
`mulher de casa`, `tecelão`, `tecelã`, `pedreiro`, `carpinteiro`, `sapateiro`, `ferreiro`, `moleiro`,
`costureira`, `caixeiro`, `barbeiro`, `padeiro`, `carniceiro`, `pastor`, `caseiro`, `criado`, `criada`,
`estudante`, `professor`, `médico`, `padre`, `funcionário`, `carteiro`, `guarda`, `militar`, `soldado`,
`motorista`, `mecânico`.

## Cuidados de leitura
- A palavra pode estar abreviada: `emp.º ind.ˡ`, `empregado ind.`, `lav.º`, `prop.º`, `neg.ˡ`, `dom.ˡca`.
- Em batismos, a profissão vem logo depois do nome do pai/mãe: «… filho legítimo de A, empregado
  industrial, natural de …, e de sua mulher B, dona de casa …».
- Em casamentos, vem depois do nome dos noivos/pais: «… ele de idade de …, natural de …, filho de …; ela …».
- Em catálogos Archeevo, o campo `Profissão:` do `ScopeContent` é transcrição do assento; usar a
  imagem para confirmar.
- Não confundir «natural de» (naturalidade) com «profissão»; nem «proprietário» de uma leira com
  modo de vida; `padrinho`/`testemunha`/`declarante` são papéis no acto, não profissões.
