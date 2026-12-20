# Arijadna

**Arijadna: agent za kvalitet studentskog koda**

Arijadna analizira Python repozitorijum studenta i pravi Markdown izvještaj u kojem uz svaki nalaz stoji dokaz: fajl, linija ili izlaz alata. Činjenice o kodu daju provjereni open source alati (ruff, radon, bandit) i naši analizatori nad Python `ast` modulom. Lokalni model preko Ollame samo tumači te činjenice i piše izvještaj, u jednom pozivu.

Arijadna **ne daje ocjenu**. O ocjeni odlučuje nastavnik.

> Ime dolazi iz grčkog mita: Arijadna je Tezeju dala konac da sam nađe izlaz iz lavirinta, a nije se borila umjesto njega. Tako i agent studentu pokazuje gdje su problemi i daje nagovještaje, ali ne piše kod umjesto njega.

Projekat predmeta Napredno programiranje (master studije, AI).

---

## Sadržaj

- [Tim](#tim)
- [Pokretanje](#pokretanje)
- [Kako sistem radi](#kako-sistem-radi)
- [Struktura repozitorijuma](#struktura-repozitorijuma)
- [Ugovor između modula: `Finding`](#ugovor-između-modula-finding)
- [Rubrika](#rubrika)
- [Kako dodati novi analizator](#kako-dodati-novi-analizator)
- [Pravila rada](#pravila-rada)
- [Korišćeni alati, izvori i licence](#korišćeni-alati-izvori-i-licence)

---

## Tim

| Član | Vodi | Folder |
| --- | --- | --- |
| Mihailo | Jezgro, CLI, rubrika, Factory, CI, README | `src/arijadna/core/`, `cli.py` |
| Arslan | Adapteri za alate: ruff, radon, bandit | `src/arijadna/analyzers/tools/` |
| Lucija | AST analizatori: testovi, OOP/SOLID, paterni | `src/arijadna/analyzers/ast/` |
| Kristina | Ollama poziv, upit, izvještaj, dva načina rada, tabela poređenja | `src/arijadna/reporting/`, `llm/` |

## Pokretanje

Potrebno: **Python 3.11 ili noviji**, [uv](https://docs.astral.sh/uv/) i [Ollama](https://ollama.com) sa preuzetim modelom.

```bash
# 1. Kloniranje i instalacija
git clone <URL repozitorijuma>
cd arijadna
uv sync

# 2. Model (jednom, oko 4.7 GB)
ollama pull qwen2.5-coder:7b

# 3. Analiza repozitorijuma
uv run python -m arijadna putanja/do/repozitorijuma --mode student
uv run python -m arijadna putanja/do/repozitorijuma --mode teacher

# Pomoć
uv run python -m arijadna --help
```

Načini rada:

- `student`: nagovještaji i objašnjenja, **bez gotovog koda** (blokovi koda se uklanjaju iz odgovora modela).
- `teacher`: sažetak sa punom tabelom dokaza (alat, pravilo, fajl:linija).

Testovi i provjere našeg koda:

```bash
uv run pytest                  # testovi sa pokrivenošću
uv run ruff check src tests    # stil
uv run bandit -r src           # bezbjednost našeg koda
```

## Kako sistem radi

1. CLI prima putanju do foldera i način rada.
2. Učitava se rubrika (`rubric.toml`): koji analizatori pripadaju kojem kriterijumu.
3. Factory pravi analizatore navedene u rubrici.
4. Svaki analizator vraća listu objekata `Finding`. Ako analizator padne, vraća prazan rezultat sa napomenom, a analiza se nastavlja.
5. Nalazi dobijaju stabilne ID-jeve (`F001`, `F002`...) i šalju se modelu u **jednom pozivu**.
6. Model u odgovoru navodi samo ID-jeve nalaza. Kod provjerava da svaki ID postoji i izbacuje one koji ne postoje.
7. Šablon (a ne model) ispisuje fajl, liniju, alat i pravilo uz svaku tvrdnju. Zato model ne može izmisliti dokaz.

```mermaid
flowchart LR
    CLI[CLI] --> R[Rubrika]
    R --> F[Factory]
    F --> A1[ruff / radon / bandit<br/>Adapter]
    F --> A2[AST analizatori]
    A1 --> N[Lista Finding]
    A2 --> N
    N --> L[Ollama<br/>jedan poziv]
    L --> V[Provjera ID-jeva]
    V --> S{Način rada<br/>Strategy}
    S --> ST[Izvještaj za studenta]
    S --> TE[Izvještaj za nastavnika]
```

Dizajn paterni u projektu:

| Patern | Gdje | Zašto |
| --- | --- | --- |
| Adapter | Omotači oko ruff, radon i bandit | Svaki alat ima svoj format, a ostatak sistema vidi samo `Finding` |
| Factory | Pravljenje analizatora iz rubrike | Novi analizator ne traži izmjenu jezgra |
| Strategy | Način rada (student, nastavnik) | Isti nalazi, dva različita izvještaja |

## Struktura repozitorijuma

```
arijadna/
├── src/arijadna/
│   ├── __main__.py          # omogućava python -m arijadna
│   ├── cli.py               # Typer aplikacija
│   ├── core/
│   │   ├── finding.py       # Finding, Severity, Metric
│   │   ├── rubric.py        # učitavanje i validacija rubrike
│   │   ├── factory.py       # registar i Factory analizatora
│   │   └── engine.py        # pokreće analizu od foldera do nalaza
│   ├── analyzers/
│   │   ├── base.py          # bazna klasa Analyzer
│   │   ├── tools/           # Arslan: ruff, radon, bandit
│   │   └── ast/             # Lucija: testovi, OOP/SOLID, paterni
│   ├── llm/                 # Kristina: Ollama klijent, upit, šema odgovora
│   └── reporting/           # Kristina: Strategy i Jinja2 šabloni
├── tests/
│   ├── fixtures/            # mali repozitorijumi i snimljeni izlazi alata
│   └── ...
├── docs/
│   ├── architecture.md
│   └── ai-log/              # AI log svakog člana: mihailo.md, arslan.md...
├── rubric.example.toml
├── pyproject.toml
└── .github/workflows/ci.yml
```

## Ugovor između modula: `Finding`

Ovo je zajednički interfejs koji vraća svaki analizator. **Polja se ne mijenjaju bez dogovora cijelog tima**, jer od njih zavise svi moduli.

```python
from dataclasses import dataclass
from enum import Enum


class Severity(Enum):
    ERROR = "error"
    WARNING = "warning"
    NOTE = "note"


@dataclass(frozen=True)
class Finding:
    id: str                      # stabilan ID za model, npr. "F012"
    tool: str                    # "ruff", "bandit", "arijadna.tests"...
    rule_id: str                 # "S105", "PT011", "EMPTY_TEST"...
    severity: Severity
    criterion: str               # ključ kriterijuma iz rubrike
    message: str                 # opis problema
    file: str                    # putanja relativno na korijen repozitorijuma
    line: int
    end_line: int | None = None
    rule_url: str | None = None  # link na dokumentaciju pravila
    source_reference: str | None = None  # citat definicije koju smo preuzeli
```

Pravila za sve analizatore:

- Studentski kod se **nikad ne uvozi i ne izvršava**, samo se čita i parsira.
- Fajl koji ne može da se parsira je nalaz, a ne pad analize.
- Metrike (složenost, broj metoda po klasi i slično) idu u poseban tip `Metric`, ne u `Finding`.

## Rubrika

Rubrika određuje koji analizatori pripadaju kojem kriterijumu i sa kojim pragovima. **Rubrika nema bodove ni ukupni skor**, jer Arijadna ne ocjenjuje.

```toml
# rubric.example.toml

[criteria.struktura]
naziv = "Struktura i čitljivost"
analyzers = ["ruff", "radon"]

[criteria.testovi]
naziv = "Testovi"
analyzers = ["test_discovery", "test_smells"]

[criteria.sigurnost]
naziv = "Sigurnost"
analyzers = ["bandit"]

[criteria.oop]
naziv = "OOP, SOLID i dizajn paterni"
analyzers = ["oop_metrics", "patterns"]

[analyzers.radon]
max_complexity = 10

[analyzers.ruff]
# grupe koje pokrivaju drugi alati, da ne bi bilo duplikata
ignore = ["S", "C90", "D"]
```

## Kako dodati novi analizator

Novi analizator se dodaje **bez izmjene postojećeg koda**:

1. Napravi novi fajl u `src/arijadna/analyzers/tools/` ili `src/arijadna/analyzers/ast/`.
2. Napiši klasu koja nasljeđuje `Analyzer`, vraća listu `Finding` i registruje se dekoratorom:

   ```python
   from arijadna.analyzers.base import Analyzer
   from arijadna.core.factory import register_analyzer


   @register_analyzer("vulture")
   class VultureAnalyzer(Analyzer):
       def analyze(self, repo_path: str) -> list[Finding]:
           ...
   ```

3. Dodaj ime analizatora u odgovarajući kriterijum u rubrici.
4. Dodaj test u `tests/` sa malim primjerom koda na kojem analizator nešto nađe.

## Pravila rada

**Git i pull requestovi**

- Niko ne radi direktno na `main` grani. Svaki zadatak ide na svoju granu (npr. `arslan/radon-adapter`) i spaja se preko pull requesta.
- Pull request pregleda bar jedan drugi član. **Autor mu ukratko objasni šta kod radi. Ako ne može, kod se ne spaja.**
- CI mora proći prije spajanja: testovi, ruff i bandit.

**Korišćenje AI alata**

Svaki član obavezno vodi svoj AI log u `docs/ai-log/<ime>.md`: za šta je koristio AI i šta je u dobijenom kodu ispravljao.

## Korišćeni alati, izvori i licence

**Pravilo licenci:** alate pod MIT, BSD i Apache-2.0 licencom slobodno uvozimo. Alate pod GPL ili AGPL licencom (npr. pylint) samo pokrećemo kao zaseban proces ili iz njih preuzimamo ideje uz citat, a njihov kod ne kopiramo. Javni repozitorijum bez LICENSE fajla nije slobodan za kopiranje.

| Alat | Za šta | Licenca | Kako ga koristimo |
| --- | --- | --- | --- |
| [ruff](https://github.com/astral-sh/ruff) | Stil i greške | MIT | Zaseban proces, `--output-format json`, zakucana verzija |
| [radon](https://github.com/rubik/radon) | Složenost i metrike | MIT | Uvoz kao biblioteka |
| [bandit](https://github.com/PyCQA/bandit) | Sigurnost | Apache-2.0 | Zaseban proces, `-f json` |
| [Typer](https://pypi.org/project/typer/) | Komandna linija | MIT | Biblioteka |
| [pydantic](https://pypi.org/project/pydantic/) | Validacija rubrike i odgovora modela | MIT | Biblioteka |
| [ollama](https://github.com/ollama/ollama-python) | Poziv lokalnog modela | MIT | Biblioteka |
| [pytest](https://pypi.org/project/pytest/) | Testovi | MIT | Razvoj |
| Python [`ast`](https://docs.python.org/3/library/ast.html) | AST analizatori | PSF | Standardna biblioteka |

**Ideje i definicije preuzete uz citat** (kod nije kopiran):

- Test smell-ovi: [PyNose](https://github.com/JetBrains-Research/PyNose) i rad Wang et al., ASE 2021 ([arXiv 2108.04639](https://arxiv.org/abs/2108.04639v1)); [pytest-smell](https://github.com/maxpacs98/disertation).
- OOP metrike: definicije iz [CK](https://github.com/mauricioaniche/ck) i [PyExamine](https://github.com/KarthikShivasankar/python_smells_detector).
- Nagovještaji bez gotovih rješenja: CodeHelp, Liffiton et al. ([arXiv 2308.06921](https://arxiv.org/abs/2308.06921)).

Ovu listu dopunjava svako ko uvede novi alat ili preuzme novu ideju.
